"""Bounded, hash-bound human review hand-off for materialized questions.

This service deliberately sits beside the publication queue.  It reads the
committed versioned correction bank, gives a reviewer only a selected preview,
and records review evidence in a JSON artifact.  It does not write question
content, change trust state, call the database, or promote a question.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Mapping

from app.services.question_mapping_registry import derive_canonical_mappings
from app.services.question_materialized_bank import load_materialized_candidates


SERVICE_VERSION = "question-review-workbench.v1"
ARTIFACT_VERSION = "question-review-decisions.v1"
DEFAULT_DECISIONS_PATH = Path(
    "docs/research/question_content_production_v1/review_decisions.json"
)

_SYSTEM_REVIEWER_IDS = frozenset(
    {
        "",
        "anonymous",
        "auto",
        "automated",
        "bot",
        "none",
        "null",
        "pipeline",
        "system",
        "unknown",
    }
)
_SYSTEM_REVIEWER_PREFIXES = ("auto:", "automated:", "bot:", "pipeline:", "system:")


class ReviewWorkbenchError(ValueError):
    """Base error for a rejected review-workbench operation."""


class CandidateNotFoundError(ReviewWorkbenchError):
    """The requested candidate is not in the integrity-checked bank."""


class PayloadHashMismatchError(ReviewWorkbenchError):
    """The reviewer submitted a digest for a different payload version."""


class ReviewDecisionConflictError(ReviewWorkbenchError):
    """A reviewer attempted to change an existing append-only decision."""


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _backend_root(root: str | Path | None) -> Path:
    return Path(root).resolve() if root is not None else Path(__file__).resolve().parents[2]


def compute_payload_sha256(payload: Mapping[str, Any]) -> str:
    """Hash a payload with the same canonical encoding used by release gates."""

    if not isinstance(payload, Mapping):
        raise TypeError("payload must be a mapping")
    encoded = json.dumps(
        dict(payload),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _candidate_payload(candidate: Mapping[str, Any]) -> Mapping[str, Any]:
    payload = candidate.get("payload")
    if not isinstance(payload, Mapping):
        raise ReviewWorkbenchError("candidate payload is missing or invalid")
    return payload


def _load_candidate_and_bank(
    candidate_id: str,
    root: str | Path | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    requested_id = _text(candidate_id)
    if not requested_id:
        raise CandidateNotFoundError("candidate_id is required")

    bank, candidates = load_materialized_candidates(root)
    matches = [
        candidate
        for candidate in candidates
        if _text(candidate.get("candidate_id")) == requested_id
    ]
    if len(matches) != 1:
        raise CandidateNotFoundError(f"candidate not found: {requested_id}")
    return deepcopy(matches[0]), deepcopy(bank)


def load_candidate_by_id(
    candidate_id: str,
    root: str | Path | None = None,
) -> dict[str, Any]:
    """Load the exact current versioned candidate, never from the database."""

    candidate, _ = _load_candidate_and_bank(candidate_id, root)
    return candidate


def _first_list(container: Mapping[str, Any], names: tuple[str, ...]) -> list[Any]:
    for name in names:
        value = container.get(name)
        if isinstance(value, list):
            return value
    return []


def _safe_scalar_list(value: Any) -> list[Any]:
    """Return displayable scalar values without passing nested test objects through."""

    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, (str, int, float, bool)) or item is None]


def _safe_text_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _safe_mappings(candidate: Mapping[str, Any]) -> dict[str, Any]:
    derived = derive_canonical_mappings(candidate)
    identity = _mapping(candidate.get("source_candidate_identity"))
    companies = identity.get("company_ids")
    if not isinstance(companies, list):
        companies = _mapping(candidate.get("payload")).get("companies")
    safe_companies = sorted(
        {_text(company) for company in (companies if isinstance(companies, list) else []) if _text(company)}
    )
    return {
        "canonical_skill_id": derived.get("canonical_skill_id"),
        "canonical_domain": derived.get("canonical_domain"),
        "concept_id": derived.get("concept_id"),
        "pattern": derived.get("pattern"),
        "lesson_slug": derived.get("lesson_slug"),
        "lesson_registry_match": derived.get("lesson_registry_match") is True,
        "assessment_family": derived.get("assessment_family"),
        "assessment_reference": derived.get("assessment_reference"),
        "assessment_reference_valid": derived.get("assessment_reference_valid") is True,
        "company_ids": safe_companies,
        "issues": list(derived.get("issues", [])),
        "status": "complete" if derived.get("mapping_complete") is True else "needs_review",
    }


def _visual_source(candidate: Mapping[str, Any], payload: Mapping[str, Any]) -> Mapping[str, Any]:
    production_review = _mapping(candidate.get("production_review"))
    visual = production_review.get("visual")
    if isinstance(visual, Mapping):
        return visual
    visual = candidate.get("visual")
    if isinstance(visual, Mapping):
        return visual
    visual = payload.get("visual")
    return visual if isinstance(visual, Mapping) else {}


def _safe_visual_summary(candidate: Mapping[str, Any], payload: Mapping[str, Any]) -> dict[str, Any]:
    visual = _visual_source(candidate, payload)
    safe_fields = (
        "status",
        "available",
        "applicable",
        "adapter",
        "engine",
        "canonical_topic",
        "pattern",
        "trace_kind",
        "visualization_kind",
        "mode",
        "step_count",
        "title",
        "experience_id",
    )
    summary = {key: visual[key] for key in safe_fields if key in visual}
    summary["interactive"] = bool(
        isinstance(visual.get("interaction"), Mapping)
        or isinstance(visual.get("request"), Mapping)
    )
    return summary


def _test_case_counts(payload: Mapping[str, Any]) -> dict[str, int]:
    visible = _first_list(payload, ("testcases", "test_cases", "visible_testcases", "visible_test_cases"))
    hidden = _first_list(
        payload,
        ("hidden_testcases", "hidden_test_cases", "private_tests", "private_test_cases"),
    )
    return {
        "visible": len(visible),
        "hidden": len(hidden),
        "total": len(visible) + len(hidden),
    }


def build_reviewer_preview(
    candidate: Mapping[str, Any],
    *,
    bank_version: str | None = None,
) -> dict[str, Any]:
    """Build a selected preview; never return the candidate payload itself."""

    if not isinstance(candidate, Mapping):
        raise TypeError("candidate must be a mapping")
    payload = _candidate_payload(candidate)
    candidate_id = _text(candidate.get("candidate_id"))
    if not candidate_id:
        raise ReviewWorkbenchError("candidate_id is missing")

    statement = _text(payload.get("question") or payload.get("statement") or payload.get("prompt"))
    explanation = _text(payload.get("explanation") or payload.get("worked_solution"))
    options = _safe_scalar_list(payload.get("options"))
    hints = _safe_text_list(payload.get("hints"))
    return {
        "service_version": SERVICE_VERSION,
        "candidate_id": candidate_id,
        "question_id": _text(payload.get("id")) or None,
        "bank_version": _text(bank_version) or None,
        "payload_sha256": compute_payload_sha256(payload),
        "statement": statement,
        "options": options,
        "hints": hints,
        "explanation": explanation,
        "mappings": _safe_mappings(candidate),
        "visual_summary": _safe_visual_summary(candidate, payload),
        "test_case_counts": _test_case_counts(payload),
        "review_state": {
            "trust_status": _text(candidate.get("trust_status")) or "UNVERIFIED",
            "serving_status": _text(candidate.get("serving_status")) or "QUARANTINED",
            "publication_status": "REVIEW_ONLY",
        },
        "policy": {
            "payload_included": False,
            "answers_included": False,
            "expected_outputs_included": False,
            "private_tests_included": False,
            "database_accessed": False,
            "trust_state_mutated": False,
            "promotion_performed": False,
        },
    }


def get_review_preview(
    candidate_id: str,
    root: str | Path | None = None,
) -> dict[str, Any]:
    """Load one versioned candidate and return its reviewer-safe preview."""

    candidate, bank = _load_candidate_and_bank(candidate_id, root)
    return build_reviewer_preview(candidate, bank_version=_text(bank.get("bank_version")))


def _candidate_status(candidate: Mapping[str, Any]) -> str:
    production_review = _mapping(candidate.get("production_review"))
    return (
        _text(candidate.get("candidate_status"))
        or _text(candidate.get("review_status"))
        or _text(production_review.get("record_state"))
        or _text(candidate.get("trust_status"))
        or _text(candidate.get("serving_status"))
        or "UNKNOWN"
    ).upper()


def load_workbench(
    root: str | Path | None = None,
    *,
    limit: int = 50,
    offset: int = 0,
    domain: str | None = None,
    status: str | None = None,
) -> dict[str, Any]:
    """Return one bounded page of reviewer-safe candidate previews.

    ``status`` filters the candidate's existing review/trust status.  This is
    an operational filter only; it does not infer readiness or alter state.
    """

    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
        raise ReviewWorkbenchError("limit must be an integer between 1 and 200")
    if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
        raise ReviewWorkbenchError("offset must be a non-negative integer")

    bank, candidates = load_materialized_candidates(root)
    requested_domain = _text(domain).casefold()
    requested_status = _text(status).casefold()
    filtered = []
    for candidate in candidates:
        candidate_domain = _text(candidate.get("domain")).casefold()
        candidate_status = _candidate_status(candidate)
        if requested_domain and candidate_domain != requested_domain:
            continue
        if requested_status and candidate_status.casefold() != requested_status:
            continue
        filtered.append(candidate)
    filtered.sort(key=lambda row: _text(row.get("candidate_id")))

    page = filtered[offset : offset + limit]
    records = [
        build_reviewer_preview(candidate, bank_version=_text(bank.get("bank_version")))
        for candidate in page
    ]
    return {
        "service_version": SERVICE_VERSION,
        "bank_version": _text(bank.get("bank_version")) or None,
        "records": records,
        "pagination": {
            "total": len(filtered),
            "offset": offset,
            "limit": limit,
            "returned": len(records),
            "has_more": offset + len(records) < len(filtered),
        },
        "filters": {
            "domain": _text(domain) or None,
            "status": _text(status).upper() or None,
        },
        "policy": {
            "payloads_included": False,
            "answers_included": False,
            "expected_outputs_included": False,
            "private_tests_included": False,
            "database_accessed": False,
            "trust_state_mutated": False,
            "promotion_performed": False,
        },
    }


def get_review_candidate(
    candidate_id: str,
    root: str | Path | None = None,
) -> dict[str, Any]:
    """Stable route-facing alias for a single reviewer-safe candidate preview."""

    return get_review_preview(candidate_id, root)


def _validate_reviewer_id(reviewer_id: Any) -> str:
    reviewer = _text(reviewer_id)
    folded = reviewer.casefold()
    if folded in _SYSTEM_REVIEWER_IDS or folded.startswith(_SYSTEM_REVIEWER_PREFIXES):
        raise ReviewWorkbenchError("reviewer_id must identify a real non-system reviewer")
    if len(reviewer) < 2:
        raise ReviewWorkbenchError("reviewer_id must identify a real non-system reviewer")
    return reviewer


def _validate_review_input(
    *,
    candidate: Mapping[str, Any],
    candidate_id: str,
    payload_sha256: str,
    decision: str,
    reviewer_id: str,
    notes: str | None = None,
) -> dict[str, Any]:
    payload = _candidate_payload(candidate)
    actual_hash = compute_payload_sha256(payload)
    submitted_hash = _text(payload_sha256).lower()
    if submitted_hash != actual_hash:
        raise PayloadHashMismatchError(
            f"payload hash mismatch for {candidate_id}: expected {actual_hash}, got {submitted_hash or '<missing>'}"
        )

    normalized_decision = _text(decision).casefold()
    if normalized_decision not in {"approve", "reject"}:
        raise ReviewWorkbenchError("decision must be approve or reject")
    normalized_reviewer = _validate_reviewer_id(reviewer_id)
    normalized_notes = _text(notes) if notes is not None else ""
    if normalized_decision == "reject" and not normalized_notes:
        raise ReviewWorkbenchError("notes are required when rejecting a question")
    return {
        "candidate_id": _text(candidate_id),
        "payload_sha256": actual_hash,
        "decision": normalized_decision,
        "reviewer_id": normalized_reviewer,
        "notes": normalized_notes or None,
    }


def validate_review_decision(
    candidate_id: str,
    *,
    payload_sha256: str,
    decision: str,
    reviewer_id: str,
    notes: str | None = None,
    root: str | Path | None = None,
) -> dict[str, Any]:
    """Validate a decision against the exact current bank payload."""

    candidate, _ = _load_candidate_and_bank(candidate_id, root)
    return _validate_review_input(
        candidate=candidate,
        candidate_id=candidate_id,
        payload_sha256=payload_sha256,
        decision=decision,
        reviewer_id=reviewer_id,
        notes=notes,
    )


def _decisions_path(
    root: str | Path | None,
    decisions_path: str | Path | None,
) -> Path:
    if decisions_path is not None:
        path = Path(decisions_path)
        return path if path.is_absolute() else _backend_root(root) / path
    return _backend_root(root) / DEFAULT_DECISIONS_PATH


def _empty_artifact() -> dict[str, Any]:
    return {
        "artifact_version": ARTIFACT_VERSION,
        "service_version": SERVICE_VERSION,
        "policy": {
            "append_only": True,
            "database_accessed": False,
            "trust_state_mutated": False,
            "promotion_performed": False,
        },
        "decisions": [],
    }


def _read_decisions(path: Path) -> dict[str, Any]:
    if not path.exists():
        return _empty_artifact()
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, TypeError, ValueError) as exc:
        raise ReviewWorkbenchError(f"review decision artifact is invalid: {path}") from exc
    if not isinstance(value, Mapping) or value.get("artifact_version") != ARTIFACT_VERSION:
        raise ReviewWorkbenchError("review decision artifact version is invalid")
    decisions = value.get("decisions")
    if not isinstance(decisions, list):
        raise ReviewWorkbenchError("review decision artifact decisions must be a list")
    artifact = dict(value)
    artifact["decisions"] = []
    for row in decisions:
        if not isinstance(row, Mapping):
            raise ReviewWorkbenchError("review decision artifact contains an invalid decision")
        stored = dict(row)
        stored_candidate = _text(stored.get("candidate_id"))
        stored_hash = _text(stored.get("payload_sha256")).lower()
        stored_decision = _text(stored.get("decision")).casefold()
        if not stored_candidate or len(stored_hash) != 64:
            raise ReviewWorkbenchError("review decision artifact contains an invalid identity")
        try:
            int(stored_hash, 16)
        except ValueError as exc:
            raise ReviewWorkbenchError("review decision artifact contains an invalid payload hash") from exc
        if stored_decision not in {"approve", "reject"}:
            raise ReviewWorkbenchError("review decision artifact contains an invalid decision")
        _validate_reviewer_id(stored.get("reviewer_id"))
        if stored_decision == "reject" and not _text(stored.get("notes")):
            raise ReviewWorkbenchError("review decision artifact contains a reject without notes")
        artifact["decisions"].append(stored)
    return artifact


def _decision_id(values: Mapping[str, Any]) -> str:
    encoded = json.dumps(
        {
            key: values[key]
            for key in ("candidate_id", "payload_sha256", "decision", "reviewer_id", "notes")
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _atomic_write_json(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(value, handle, ensure_ascii=False, sort_keys=True, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def record_review_decision(
    candidate_id: str,
    *,
    payload_sha256: str,
    decision: str,
    reviewer_id: str,
    notes: str | None,
    root: str | Path | None = None,
) -> dict[str, Any]:
    """Append one hash-bound decision, or return an exact duplicate.

    The returned record is review evidence only.  In particular, this function
    never changes the candidate, its trust status, or its serving status.
    """

    candidate, bank = _load_candidate_and_bank(candidate_id, root)
    normalized = _validate_review_input(
        candidate=candidate,
        candidate_id=candidate_id,
        payload_sha256=payload_sha256,
        decision=decision,
        reviewer_id=reviewer_id,
        notes=notes,
    )
    path = _decisions_path(root, None)
    artifact = _read_decisions(path)
    key = (
        normalized["candidate_id"],
        normalized["payload_sha256"],
        normalized["reviewer_id"],
    )
    for existing in artifact["decisions"]:
        existing_key = (
            _text(existing.get("candidate_id")),
            _text(existing.get("payload_sha256")).lower(),
            _text(existing.get("reviewer_id")),
        )
        if existing_key != key:
            continue
        if (
            _text(existing.get("decision")).casefold() == normalized["decision"]
            and (_text(existing.get("notes")) or None) == normalized["notes"]
        ):
            return {
                "decision": deepcopy(existing),
                "duplicate": True,
                "appended": False,
                "artifact_path": path.as_posix(),
                "promotion_performed": False,
                "trust_state_mutated": False,
            }
        raise ReviewDecisionConflictError(
            "reviewer already decided this exact candidate payload differently"
        )

    row = {
        **normalized,
        "decision_id": _decision_id(normalized),
        "bank_version": _text(bank.get("bank_version")) or "unknown",
        "reviewed_at": datetime.now(timezone.utc).isoformat(),
        "promotion_performed": False,
        "trust_state_mutated": False,
    }
    artifact["decisions"].append(row)
    _atomic_write_json(path, artifact)
    return {
        "decision": deepcopy(row),
        "duplicate": False,
        "appended": True,
        "artifact_path": path.as_posix(),
        "promotion_performed": False,
        "trust_state_mutated": False,
    }


__all__ = [
    "ARTIFACT_VERSION",
    "DEFAULT_DECISIONS_PATH",
    "SERVICE_VERSION",
    "CandidateNotFoundError",
    "PayloadHashMismatchError",
    "ReviewDecisionConflictError",
    "ReviewWorkbenchError",
    "build_reviewer_preview",
    "compute_payload_sha256",
    "get_review_candidate",
    "get_review_preview",
    "load_workbench",
    "load_candidate_by_id",
    "record_review_decision",
    "validate_review_decision",
]
