"""Deterministic production pass for the versioned corrected question bank.

This module is an internal artifact producer.  It consumes the committed
``question_corrections_v1`` bank, applies only the existing fail-closed repair
and normalization helpers, and emits a candidate bank plus a one-row-per-
candidate review queue when requested.

The important boundary is deliberate:

* source evidence is copied byte-for-byte as parsed JSON and never replaced;
* answer correctness is never inferred or claimed;
* alternatives are considered only when a source-evidence payload explicitly
  contains one, and are always review-only;
* trust, serving, provenance, and human-review state are never promoted or
  invented;
* this module has no database or network dependency.

The default committed bank contains 10,000 records.  ``process_candidates`` is
also kept usable with small in-memory fixtures so the policy can be tested
without touching the committed artifacts.
"""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Iterable, Mapping

from app.services.question_candidate_quality import validate_candidate
from app.services.question_content_repair import (
    QUARANTINED,
    UNVERIFIED,
    repair_candidate,
)
from app.services.question_release import normalize_question
from app.services.question_visual_binding import bind_question_visualization


SERVICE_VERSION = "question-content-production.v1"
CANDIDATE_BANK_VERSION = "question-candidate-bank.v1"
REVIEW_QUEUE_VERSION = "question-content-review-queue.v1"

SOURCE_BANK_DIR = Path("app/data/candidates/question_corrections_v1")
DEFAULT_OUTPUT_DIR = Path("app/data/candidates/question_content_production_v1")
EXPECTED_FULL_BANK_COUNT = 10_000
# Public compatibility name used by focused production checks.
EXPECTED_BANK_COUNT = EXPECTED_FULL_BANK_COUNT

_POLICY = {
    "database_accessed": False,
    "llm_used": False,
    "answers_invented": False,
    "provenance_invented": False,
    "human_review_invented": False,
    "trust_status": UNVERIFIED,
    "serving_status": QUARANTINED,
    "candidate_status": QUARANTINED,
    "promotion_allowed": False,
    "release_eligible": False,
}

_BLOCKING_QUALITY_SEVERITY = "error"


def _backend_root(root: str | Path | None) -> Path:
    return Path(root).resolve() if root is not None else Path(__file__).resolve().parents[2]


def _canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
            default=str,
        )
        + "\n"
    ).encode("utf-8")


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_value(value: Any) -> str:
    return _sha256_bytes(_canonical_bytes(value))


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _stable_unique(values: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value and value not in seen:
            seen.add(value)
            result.append(value)
    return result


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _manifest_files(manifest: Mapping[str, Any]) -> Mapping[str, Any]:
    files = manifest.get("candidate_files")
    if not isinstance(files, Mapping) or not files:
        raise ValueError("correction bank manifest has no candidate_files")
    return files


def load_correction_bank(
    root: str | Path | None = None,
    *,
    expected_count: int | None = EXPECTED_FULL_BANK_COUNT,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Load and integrity-check every record in ``question_corrections_v1``.

    The manifest is the allowlist of files.  Directory discovery is not used,
    so an unrelated JSON file cannot silently enter the production pass.
    ``expected_count=None`` is useful for small test fixtures; the committed
    full-bank entry point keeps the 10,000-record assertion enabled.
    """

    backend = _backend_root(root)
    directory = (backend / SOURCE_BANK_DIR).resolve()
    manifest_path = directory / "manifest.json"
    if not manifest_path.is_relative_to(backend):
        raise ValueError("correction bank escapes backend root")
    if not manifest_path.is_file():
        raise FileNotFoundError(manifest_path)

    manifest = _read_json(manifest_path)
    if not isinstance(manifest, Mapping):
        raise ValueError("correction bank manifest must be an object")
    files = _manifest_files(manifest)
    records: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for domain, metadata in sorted(files.items(), key=lambda item: str(item[0])):
        if not isinstance(metadata, Mapping):
            raise ValueError(f"invalid manifest metadata for {domain}")
        relative_path = metadata.get("path")
        if not isinstance(relative_path, str) or not relative_path:
            raise ValueError(f"missing candidate path for {domain}")
        path = (directory / relative_path).resolve()
        if not path.is_relative_to(directory):
            raise ValueError(f"candidate path escapes correction bank: {domain}")
        if not path.is_file():
            raise FileNotFoundError(path)
        expected_sha = metadata.get("sha256")
        actual_sha = _sha256_bytes(path.read_bytes())
        if expected_sha and actual_sha != expected_sha:
            raise ValueError(f"candidate file hash mismatch for {domain}")

        packet = _read_json(path)
        rows = packet.get("questions") if isinstance(packet, Mapping) else None
        expected_rows = metadata.get("count")
        if not isinstance(rows, list) or len(rows) != expected_rows:
            raise ValueError(f"candidate count mismatch for {domain}")
        if packet.get("domain") != domain:
            raise ValueError(f"candidate domain mismatch for {domain}")

        for index, row in enumerate(rows):
            if not isinstance(row, dict):
                raise ValueError(f"non-object candidate at {domain}[{index}]")
            candidate_id = _text(row.get("candidate_id"))
            if not candidate_id:
                raise ValueError(f"missing candidate identity at {domain}[{index}]")
            if candidate_id in seen_ids:
                raise ValueError(f"duplicate candidate identity: {candidate_id}")
            if row.get("domain") != domain:
                raise ValueError(f"candidate domain mismatch for {candidate_id}")
            seen_ids.add(candidate_id)
            records.append(row)

    manifest_summary = manifest.get("summary")
    manifest_processed = (
        manifest_summary.get("processed")
        if isinstance(manifest_summary, Mapping)
        else None
    )
    if manifest_processed is not None and manifest_processed != len(records):
        raise ValueError("correction bank manifest processed count mismatch")
    if expected_count is not None and len(records) != expected_count:
        raise ValueError(f"correction bank must contain {expected_count} records, got {len(records)}")

    return (
        {
            "bank_version": manifest.get("bank_version"),
            "path": manifest_path.relative_to(backend).as_posix(),
            "manifest_sha256": _sha256_bytes(manifest_path.read_bytes()),
            "manifest": deepcopy(dict(manifest)),
            "candidate_files": deepcopy(dict(files)),
            "record_count": len(records),
        },
        records,
    )


def _payload(candidate: Mapping[str, Any]) -> Mapping[str, Any] | None:
    payload = candidate.get("payload")
    return payload if isinstance(payload, Mapping) else None


def _source_alternatives(source_evidence: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """Return explicitly embedded alternative payloads, and nothing inferred.

    The committed bank's source evidence currently contains occurrence
    identities and hashes, not source payload snapshots.  In particular, an
    occurrence path is not treated as permission to read or invent an
    alternative.  This helper supports future evidence packets only when they
    explicitly carry an ``alternatives`` list with a mapping ``payload``.
    """

    raw = source_evidence.get("alternatives")
    if not isinstance(raw, list):
        return []
    result: list[Mapping[str, Any]] = []
    for item in raw:
        if not isinstance(item, Mapping) or not isinstance(item.get("payload"), Mapping):
            continue
        result.append(item)
    return result


def _alternative_review(
    candidate: Mapping[str, Any],
    source_evidence: Mapping[str, Any],
    current_quality: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Assess source-embedded alternatives without selecting or promoting one."""

    alternatives = _source_alternatives(source_evidence)
    if not alternatives:
        return {
            "state": "NONE_AVAILABLE",
            "count": 0,
            "selected": False,
            "reason": "no_source_evidence_alternative_payload",
            "records": [],
        }

    current_score = 0
    if isinstance(current_quality, Mapping):
        structure = current_quality.get("structural")
        if isinstance(structure, Mapping):
            quality_structure = structure.get("quality_structure")
            if isinstance(quality_structure, Mapping):
                current_score = int(quality_structure.get("score") or 0)

    reviewed: list[dict[str, Any]] = []
    for index, alternative in enumerate(alternatives):
        alt_candidate = dict(candidate)
        alt_candidate["payload"] = deepcopy(dict(alternative["payload"]))
        try:
            repaired = repair_candidate(alt_candidate)
            normalized = normalize_question(dict(repaired["payload"]))
            quality = validate_candidate({**alt_candidate, "payload": normalized})
            structure = quality.get("structural", {})
            quality_structure = structure.get("quality_structure") if isinstance(structure, Mapping) else None
            score = int(quality_structure.get("score") or 0) if isinstance(quality_structure, Mapping) else 0
            reviewed.append({
                "index": index,
                "source": deepcopy(dict(alternative)),
                "structurally_valid": not any(
                    issue.get("severity") == _BLOCKING_QUALITY_SEVERITY
                    for issue in quality.get("issues", [])
                    if isinstance(issue, Mapping)
                ),
                "structure_score": score,
                "better_than_current_shape": score > current_score,
                "correctness_verified": False,
                "promotion_allowed": False,
            })
        except (TypeError, ValueError) as exc:
            reviewed.append({
                "index": index,
                "source": deepcopy(dict(alternative)),
                "structurally_valid": False,
                "structure_score": 0,
                "better_than_current_shape": False,
                "correctness_verified": False,
                "promotion_allowed": False,
                "error": str(exc),
            })

    better = any(item.get("better_than_current_shape") for item in reviewed)
    return {
        "state": "AVAILABLE_FOR_REVIEW",
        "count": len(reviewed),
        "selected": False,
        "reason": "source_evidence_alternatives_require_human_selection_and_verification",
        "better_shape_alternative_present": better,
        "records": reviewed,
    }


def _quality_errors(quality: Mapping[str, Any]) -> list[str]:
    return [
        _text(issue.get("code"))
        for issue in quality.get("issues", [])
        if isinstance(issue, Mapping) and issue.get("severity") == _BLOCKING_QUALITY_SEVERITY and _text(issue.get("code"))
    ]


def _review_actions(reasons: Iterable[str], *, correction_changed: bool, visual_available: bool) -> list[str]:
    actions = [
        "independent_correctness_verification",
        "human_quality_review",
    ]
    reason_set = set(reasons)
    if correction_changed:
        actions.append("review_mechanical_corrections_against_source_evidence")
    if "normalization_failed" in reason_set:
        actions.append("repair_schema_using_existing_source_evidence")
    if any(reason.startswith("quality_issue:") for reason in reasons):
        actions.append("resolve_blocking_quality_issues")
    if not visual_available:
        actions.append("bind_visualization_from_visible_source_example_when_applicable")
    return _stable_unique(actions)


def _process_record(candidate: Mapping[str, Any], *, source_bank_path: str) -> tuple[dict[str, Any], dict[str, Any]]:
    candidate_id = _text(candidate.get("candidate_id")) or "unknown"
    fingerprint = _text(candidate.get("fingerprint"))
    evidence = candidate.get("source_evidence")
    source_evidence = deepcopy(dict(evidence)) if isinstance(evidence, Mapping) else None

    reasons: list[str] = []
    blocking = False
    if source_evidence is None:
        blocking = True
        reasons.append("source_evidence_missing")
        source_evidence_for_review: dict[str, Any] = {}
    else:
        reasons.append("source_evidence_preserved")
        source_evidence_for_review = source_evidence

    source_payload = _payload(candidate)
    repair: dict[str, Any] | None = None
    payload: dict[str, Any] = {}
    normalization_error: str | None = None
    repair_error: str | None = None
    if source_payload is None:
        blocking = True
        repair_error = "candidate payload is missing or not an object"
        reasons.append("source_payload_missing")
    else:
        try:
            repair = repair_candidate(candidate)
            repaired_payload = repair.get("payload")
            if not isinstance(repaired_payload, Mapping):
                raise ValueError("repair returned no payload")
            payload = deepcopy(dict(repaired_payload))
        except (TypeError, ValueError) as exc:
            blocking = True
            repair_error = str(exc)
            reasons.append("mechanical_correction_failed")

    if repair is not None:
        changed = bool(repair.get("content_changed"))
        reasons.append("mechanical_correction_applied" if changed else "mechanical_correction_not_needed")
        for reason in repair.get("quarantine", {}).get("reasons", []):
            reason_text = _text(reason)
            if reason_text:
                reasons.append(f"source_correction_quarantine:{reason_text}")
                blocking = True

        try:
            normalized = normalize_question(payload)
        except (TypeError, ValueError) as exc:
            normalization_error = str(exc)
            blocking = True
            reasons.append("normalization_failed")
            payload_state = "FAILED"
        else:
            payload = deepcopy(dict(normalized))
            payload_state = "PASSED"
            reasons.append("normalization_passed")
    else:
        changed = False
        payload_state = "NOT_RUN"

    # The policy is applied after normalization as a final safety assertion.
    # It is not a content correction and does not create release metadata.
    if payload:
        payload["trust_status"] = UNVERIFIED
        payload["serving_status"] = QUARANTINED
        payload["candidate_status"] = QUARANTINED
        payload["is_active"] = False

    quality: dict[str, Any]
    if payload:
        quality_candidate = dict(candidate)
        quality_candidate["payload"] = payload
        try:
            quality = validate_candidate(quality_candidate)
        except (TypeError, ValueError) as exc:
            quality = {
                "service_version": "question-candidate-quality.v1",
                "issues": [{"code": "quality_validator_failed", "severity": "error", "detail": str(exc)}],
                "structural": {"passed": False, "status": "INCOMPLETE"},
                "correctness": {"status": "NOT_EVALUATED", "human_review_required": True},
            }
        errors = _quality_errors(quality)
        if errors:
            blocking = True
            reasons.extend(f"quality_issue:{code}" for code in errors)
        else:
            reasons.append("quality_structure_passed")
    else:
        quality = {
            "service_version": "question-candidate-quality.v1",
            "issues": [{"code": "missing_payload", "severity": "error", "detail": "no payload to validate"}],
            "structural": {"passed": False, "status": "INCOMPLETE"},
            "correctness": {"status": "NOT_EVALUATED", "human_review_required": True},
        }
        blocking = True
        reasons.append("quality_issue:missing_payload")

    visual: dict[str, Any]
    if payload:
        visual_candidate = dict(candidate)
        visual_candidate["payload"] = payload
        try:
            visual = bind_question_visualization(visual_candidate)
        except (TypeError, ValueError) as exc:
            visual = {"available": False, "status": "unavailable", "reason": str(exc)}
    else:
        visual = {"available": False, "status": "unavailable", "reason": "no_payload"}
    if visual.get("available") is True:
        reasons.append("visual_binding_available")
    else:
        visual_reason = _text(visual.get("reason")) or "not_available"
        reasons.append(f"visual_binding_unavailable:{visual_reason}")

    alternative = _alternative_review(candidate, source_evidence_for_review, quality)
    reasons.append(
        "source_evidence_alternative_available_for_review"
        if alternative["state"] == "AVAILABLE_FOR_REVIEW"
        else "no_source_evidence_alternative_payload"
    )

    reasons.extend([
        "correctness_not_verified",
        "human_review_required",
        "trust_status_forced_unverified",
        "serving_status_forced_quarantined",
    ])
    reasons = _stable_unique(reasons)
    if repair_error:
        reasons.append(f"mechanical_correction_error:{repair_error}")
    if normalization_error:
        reasons.append(f"normalization_error:{normalization_error}")

    # ``state`` is the operational review state.  Trust/serving state below
    # remains the canonical safety state (UNVERIFIED/QUARANTINED) for every
    # row; a blocked review row is not itself a trust transition.
    state = "BLOCKED" if blocking else "REVIEW_REQUIRED"
    correction_reasons = (
        deepcopy(repair.get("quarantine", {}).get("reasons", []))
        if repair is not None
        else []
    )
    correction_changes = deepcopy(repair.get("changes", [])) if repair is not None else []
    if payload and source_payload is not None and payload != dict(source_payload):
        changed = True

    record: dict[str, Any] = {
        "candidate_id": candidate_id,
        "fingerprint": fingerprint,
        "domain": candidate.get("domain"),
        "source_bank_path": source_bank_path,
        "source_candidate_identity": deepcopy(candidate.get("source_candidate_identity", {})),
        "source_payload_sha256": candidate.get("source_payload_sha256"),
        "source_evidence": source_evidence_for_review,
        "source_evidence_state": "PRESERVED" if source_evidence is not None else "MISSING",
        "payload": payload,
        "correction": {
            "state": "APPLIED" if changed else "UNCHANGED",
            "service_version": repair.get("service_version") if repair else None,
            "original_digest": repair.get("original_digest") if repair else None,
            "repaired_digest": repair.get("repaired_digest") if repair else None,
            "changed": bool(changed),
            "mechanical_only": True,
            "recovery_policy": "existing_payload_fields_only; no_synthesis",
            "changes": correction_changes,
            "quarantine_reasons": correction_reasons,
        },
        "normalization": {
            "state": payload_state,
            "error": normalization_error,
            "service": "app.services.question_release.normalize_question",
        },
        "quality": quality,
        "visual_binding": visual,
        "alternative_recovery": alternative,
        "state": state,
        "record_state": state,
        "reasons": reasons,
        "reason_codes": [
            *(["SOURCE_EVIDENCE_PRESERVED"] if source_evidence is not None else ["SOURCE_EVIDENCE_MISSING"]),
            *(["MECHANICAL_CORRECTION_APPLIED"] if changed else ["MECHANICAL_CORRECTION_NOT_NEEDED"]),
            *(["NORMALIZATION_FAILED"] if normalization_error else ["NORMALIZATION_PASSED"]),
            *(["QUALITY_BLOCKED"] if blocking else ["QUALITY_STRUCTURE_PASSED"]),
            *(["VISUAL_BINDING_AVAILABLE"] if visual.get("available") is True else ["VISUAL_BINDING_UNAVAILABLE"]),
            "CORRECTNESS_NOT_EVALUATED",
            "HUMAN_REVIEW_REQUIRED",
        ],
        "human_review_required": True,
        "human_reviewed": False,
        "correctness": "NOT_VERIFIED",
        "trust_status": UNVERIFIED,
        "serving_status": QUARANTINED,
        "candidate_status": QUARANTINED,
        "promotion_allowed": False,
        "release_eligible": False,
    }
    record["record_sha256"] = _sha256_value(record)

    review_actions = _review_actions(
        reasons,
        correction_changed=bool(changed),
        visual_available=visual.get("available") is True,
    )
    queue_record = {
        "queue_id": f"question-content-production:{candidate_id}:{fingerprint[:16]}",
        "candidate_id": candidate_id,
        "fingerprint": fingerprint,
        "domain": candidate.get("domain"),
        "source_bank_path": source_bank_path,
        "source_evidence": deepcopy(source_evidence_for_review),
        "source_evidence_state": record["source_evidence_state"],
        "state": state,
        "record_state": state,
        "priority": "BLOCKING" if state == "BLOCKED" else "REVIEW",
        "reasons": deepcopy(reasons),
        "reason_codes": deepcopy(record["reason_codes"]),
        "required_actions": review_actions,
        "review_actions": review_actions,
        "trust_status": UNVERIFIED,
        "serving_status": QUARANTINED,
        "human_review_required": True,
        "human_reviewed": False,
        "correctness": "NOT_VERIFIED",
        "promotion_allowed": False,
        "release_eligible": False,
        "review_queue_version": REVIEW_QUEUE_VERSION,
    }
    return record, queue_record


def process_candidates(
    candidates: Iterable[Mapping[str, Any]],
    *,
    source_paths: Mapping[str, str] | None = None,
    bank_paths: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Process every supplied candidate in deterministic input order."""

    effective_paths = source_paths if source_paths is not None else bank_paths
    records: list[dict[str, Any]] = []
    queue: list[dict[str, Any]] = []
    for candidate in candidates:
        if not isinstance(candidate, Mapping):
            raise TypeError("each candidate must be a mapping")
        domain = _text(candidate.get("domain")) or "other"
        record, queue_record = _process_record(
            candidate,
            source_bank_path=(effective_paths or {}).get(domain, f"{domain}.json"),
        )
        records.append(record)
        queue.append(queue_record)

    domain_counts = Counter(_text(record.get("domain")) or "other" for record in records)
    state_counts = Counter(str(record["state"]) for record in records)
    correction_counts = Counter(str(record["correction"]["state"]) for record in records)
    normalization_counts = Counter(str(record["normalization"]["state"]) for record in records)
    visual_counts = Counter(
        "AVAILABLE" if record["visual_binding"].get("available") is True else "UNAVAILABLE"
        for record in records
    )
    evidence_counts = Counter(str(record["source_evidence_state"]) for record in records)
    reason_counts = Counter(
        reason
        for record in records
        for reason in record.get("reasons", [])
    )
    return {
        "service_version": SERVICE_VERSION,
        "candidate_bank_version": CANDIDATE_BANK_VERSION,
        "review_queue_version": REVIEW_QUEUE_VERSION,
        "deterministic": True,
        "policy": deepcopy(_POLICY),
        "processed": len(records),
        "records": records,
        "review_queue": queue,
        "summary": {
            "processed": len(records),
            "domain_counts": dict(sorted(domain_counts.items())),
            "state_counts": dict(sorted(state_counts.items())),
            "correction_state_counts": dict(sorted(correction_counts.items())),
            "normalization_state_counts": dict(sorted(normalization_counts.items())),
            "visual_state_counts": dict(sorted(visual_counts.items())),
            "source_evidence_state_counts": dict(sorted(evidence_counts.items())),
            "reason_counts": dict(sorted(reason_counts.items())),
            "source_evidence_preserved": evidence_counts.get("PRESERVED", 0),
            "human_review_required": len(records),
            "human_reviewed": 0,
            "correctness_verified": 0,
            "promotion_allowed": 0,
            "release_eligible": 0,
            "trust_status_counts": {UNVERIFIED: len(records)},
            "serving_status_counts": {QUARANTINED: len(records)},
            "correctness_evaluated": 0,
            "candidate_code_executed": False,
            "database_accessed": False,
            "llm_used": False,
        },
    }


def process_committed_bank(
    root: str | Path | None = None,
    *,
    expected_count: int = EXPECTED_FULL_BANK_COUNT,
) -> dict[str, Any]:
    """Run the full 10,000-record production pass over the committed bank."""

    source, candidates = load_correction_bank(root, expected_count=expected_count)
    source_paths = {
        str(domain): str(metadata.get("path"))
        for domain, metadata in source["candidate_files"].items()
        if isinstance(metadata, Mapping) and isinstance(metadata.get("path"), str)
    }
    result = process_candidates(candidates, source_paths=source_paths)
    result["source_bank"] = {
        "bank_version": source.get("bank_version"),
        "path": source.get("path"),
        "manifest_sha256": source.get("manifest_sha256"),
        "record_count": source.get("record_count"),
    }
    if result["processed"] != expected_count:
        raise ValueError(f"production pass processed {result['processed']} records, expected {expected_count}")
    return result


def process_candidate(
    candidate: Mapping[str, Any],
    *,
    source_bank_path: str = "question_corrections_v1",
) -> dict[str, Any]:
    """Process one candidate; retained as the focused single-record API."""

    record, _ = _process_record(candidate, source_bank_path=source_bank_path)
    return record


def process_full_bank(
    root: str | Path | None = None,
    *,
    expected_count: int = EXPECTED_FULL_BANK_COUNT,
) -> dict[str, Any]:
    """Alias for the mandatory complete-bank pass used by verification."""

    return process_committed_bank(root, expected_count=expected_count)


def _safe_output_dir(output_dir: str | Path, *, source_dir: Path) -> Path:
    target = Path(output_dir).resolve()
    source = source_dir.resolve()
    if target == source or source in target.parents:
        raise ValueError("production output must not be the source bank or a child of it")
    return target


def _atomic_json_write(path: Path, value: Any) -> tuple[str, int]:
    data = _canonical_bytes(value)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=f".{path.name}.",
            suffix=".tmp",
            dir=path.parent,
            delete=False,
        ) as handle:
            temporary = Path(handle.name)
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
    return _sha256_bytes(data), len(data)


def emit_artifacts(
    result: Mapping[str, Any],
    output_dir: str | Path,
    *,
    root: str | Path | None = None,
) -> dict[str, Any]:
    """Atomically emit the versioned candidate bank and review queue."""

    if result.get("service_version") != SERVICE_VERSION:
        raise ValueError("result was not produced by this service version")
    records = result.get("records")
    queue = result.get("review_queue")
    if not isinstance(records, list) or not isinstance(queue, list) or len(records) != len(queue):
        raise ValueError("result must contain one review queue row per candidate")
    backend = _backend_root(root)
    source_dir = (backend / SOURCE_BANK_DIR).resolve()
    target = _safe_output_dir(output_dir, source_dir=source_dir)
    policy = deepcopy(dict(_POLICY))

    bank_packet = {
        "bank_version": CANDIDATE_BANK_VERSION,
        "service_version": SERVICE_VERSION,
        "source_bank": deepcopy(result.get("source_bank", {})),
        "policy": policy,
        "count": len(records),
        "records": deepcopy(records),
    }
    queue_packet = {
        "review_queue_version": REVIEW_QUEUE_VERSION,
        "service_version": SERVICE_VERSION,
        "source_bank": deepcopy(result.get("source_bank", {})),
        "policy": policy,
        "count": len(queue),
        "records": deepcopy(queue),
    }
    bank_sha, bank_bytes = _atomic_json_write(target / "candidate_bank.json", bank_packet)
    queue_sha, queue_bytes = _atomic_json_write(target / "review_queue.json", queue_packet)
    manifest_without_hash = {
        "service_version": SERVICE_VERSION,
        "candidate_bank_version": CANDIDATE_BANK_VERSION,
        "review_queue_version": REVIEW_QUEUE_VERSION,
        "source_bank": deepcopy(result.get("source_bank", {})),
        "policy": policy,
        "summary": deepcopy(result.get("summary", {})),
        "artifacts": {
            "candidate_bank": {"path": "candidate_bank.json", "count": len(records), "sha256": bank_sha, "bytes": bank_bytes},
            "review_queue": {"path": "review_queue.json", "count": len(queue), "sha256": queue_sha, "bytes": queue_bytes},
        },
        "integrity": {
            "hash_algorithm": "sha256",
            "manifest_hash_scope": "canonical manifest with integrity.manifest_sha256 omitted",
        },
    }
    manifest_hash = _sha256_value(manifest_without_hash)
    manifest = deepcopy(manifest_without_hash)
    manifest["integrity"]["manifest_sha256"] = manifest_hash
    manifest_path = target / "manifest.json"
    manifest_file_sha, manifest_bytes = _atomic_json_write(manifest_path, manifest)
    sidecar = {
        "service_version": SERVICE_VERSION,
        "manifest_path": "manifest.json",
        "manifest_sha256": manifest_hash,
        "manifest_file_sha256": manifest_file_sha,
        "manifest_file_bytes": manifest_bytes,
        "candidate_bank_sha256": bank_sha,
        "review_queue_sha256": queue_sha,
    }
    _atomic_json_write(target / "manifest.integrity.json", sidecar)
    return {
        "output_dir": str(target),
        "manifest_path": str(manifest_path),
        "manifest_sha256": manifest_hash,
        "candidate_bank_sha256": bank_sha,
        "review_queue_sha256": queue_sha,
        "summary": deepcopy(result.get("summary", {})),
    }


__all__ = [
    "CANDIDATE_BANK_VERSION",
    "DEFAULT_OUTPUT_DIR",
    "EXPECTED_FULL_BANK_COUNT",
    "EXPECTED_BANK_COUNT",
    "REVIEW_QUEUE_VERSION",
    "SERVICE_VERSION",
    "SOURCE_BANK_DIR",
    "emit_artifacts",
    "load_correction_bank",
    "process_candidates",
    "process_candidate",
    "process_committed_bank",
    "process_full_bank",
]
