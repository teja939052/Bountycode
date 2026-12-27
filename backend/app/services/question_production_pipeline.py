"""Deterministic production pass for the recovered question candidates.

The recovery service creates normalized, quarantined payloads.  This module
processes every selected payload through the existing structural, contract,
visual and evidence gates and emits a compact review queue.  It deliberately
does not mutate question content, write PostgreSQL, or promote trust state.

The queue is an operational hand-off: reviewers get exact candidate identity,
source evidence, failed gates and the next repair action without exposing the
private answer/test payload through a public route.
"""

from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Mapping

from app.services.question_quality import assess_quality, validate_executability, validate_structure
from app.services.question_candidate_quality import validate_candidate
from app.services.question_content_repair import repair_candidate
from app.services.question_visual_binding import bind_question_visualization


PIPELINE_VERSION = "question-production.v1"
REVIEW_QUEUE_VERSION = "question-review-queue.v1"
DEFAULT_BANK_DIR = Path("app/data/candidates/question_recovery_v1")

_VISUAL_DOMAINS = frozenset({
    "coding", "dsa", "sql", "cs_fundamentals", "pseudocode",
    "computational_thinking", "reasoning", "aptitude",
})
_EXECUTABLE_TYPES = frozenset({"coding", "sql"})
_EXECUTION_INVALIDATING_FIELDS = frozenset({
    "question",
    "options",
    "correct_index",
    "expected",
    "test_cases",
    "hidden_test_cases",
    "constraints",
    "solution",
    "reference_solution",
    "starter_code",
    "input",
})


def _backend_root(root: str | Path | None) -> Path:
    return Path(root).resolve() if root is not None else Path(__file__).resolve().parents[2]


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _manifest_hash(manifest_path: Path) -> str:
    return hashlib.sha256(manifest_path.read_bytes()).hexdigest()


def load_selected_candidates(root: str | Path | None = None) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Load the committed split banks and enforce their atomic manifest."""

    backend = _backend_root(root)
    directory = (backend / DEFAULT_BANK_DIR).resolve()
    manifest_path = directory / "manifest.json"
    if not manifest_path.is_relative_to(backend):
        raise ValueError("candidate bank escapes backend root")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    files = manifest.get("candidate_files")
    if not isinstance(files, dict) or not files:
        raise ValueError("candidate manifest has no domain files")
    candidates: list[dict[str, Any]] = []
    seen: set[str] = set()
    for domain, metadata in sorted(files.items()):
        if not isinstance(metadata, Mapping) or not isinstance(metadata.get("path"), str):
            raise ValueError(f"invalid candidate file metadata for {domain}")
        path = (directory / metadata["path"]).resolve()
        if not path.is_relative_to(directory):
            raise ValueError("candidate bank path escapes bank directory")
        packet = json.loads(path.read_text(encoding="utf-8"))
        rows = (
            packet.get("questions", packet.get("candidates"))
            if isinstance(packet, Mapping)
            else None
        )
        if not isinstance(rows, list) or len(rows) != int(metadata.get("count", -1)):
            raise ValueError(f"candidate count mismatch for {domain}")
        for candidate in rows:
            if not isinstance(candidate, dict):
                raise ValueError(f"non-object candidate in {domain}")
            candidate_id = _text(candidate.get("candidate_id"))
            if not candidate_id or candidate_id in seen:
                raise ValueError(f"duplicate candidate identity: {candidate_id}")
            if candidate.get("domain") != domain:
                raise ValueError(f"candidate domain mismatch for {candidate_id}")
            seen.add(candidate_id)
            candidates.append(candidate)
    expected = int(manifest.get("summary", {}).get("emitted_candidates", len(candidates)))
    if len(candidates) != expected:
        raise ValueError(f"manifest emitted count mismatch: {len(candidates)} != {expected}")
    return {
        "manifest_version": manifest.get("service_version", "unknown"),
        "manifest_sha256": _manifest_hash(manifest_path),
        "path": manifest_path.relative_to(backend).as_posix(),
        "summary": manifest.get("summary", {}),
    }, candidates


def _payload(candidate: Mapping[str, Any]) -> dict[str, Any]:
    value = candidate.get("payload")
    return dict(value) if isinstance(value, Mapping) else {}


def _visual_evidence(candidate: Mapping[str, Any]) -> dict[str, Any]:
    mapping = candidate.get("mapping") if isinstance(candidate.get("mapping"), Mapping) else {}
    payload = _payload(candidate)
    domain = str(candidate.get("domain") or mapping.get("domain") or "")
    # Recovery keeps an explicit pattern beside the broader canonical skill.
    # Prefer that exact pattern so a question tagged ``interest`` is not
    # incorrectly judged as the unsupported umbrella ``aptitude.quantitative``.
    pattern_candidates = (
        candidate.get("visualization_pattern"),
        mapping.get("visualization_pattern"),
        candidate.get("pattern"),
        mapping.get("pattern"),
        payload.get("visualization_pattern"),
        _text(candidate.get("canonical_skill_id")),
        _text(mapping.get("canonical_skill_id")),
    )
    pattern = next((_text(value) for value in pattern_candidates if _text(value)), "")
    if domain not in _VISUAL_DOMAINS:
        return {"applicable": False, "available": False, "reason": "visual engine not required for this domain"}
    bound = bind_question_visualization(candidate)
    if bound.get("available"):
        return {"applicable": True, **bound}
    if not pattern:
        return {"applicable": True, "available": False, "reason": "missing explicit canonical pattern"}
    return {"applicable": True, **bound}


def _quality_evidence(payload: Mapping[str, Any]) -> dict[str, Any]:
    raw = dict(payload)
    structure = validate_structure(raw)
    execution = validate_executability(raw)
    dimensions = assess_quality(raw).to_dict()
    return {
        "structure": structure,
        "executability": execution,
        "dimensions": dimensions,
        "score": int(dimensions.get("assessment_usefulness") or 0),
    }


def _review_record(candidate: Mapping[str, Any], bank_path: str) -> dict[str, Any]:
    correction = repair_candidate(candidate)
    evaluated_candidate = dict(candidate)
    evaluated_candidate["payload"] = correction["payload"]
    payload = _payload(evaluated_candidate)
    quality = _quality_evidence(payload)
    deterministic_quality = validate_candidate(evaluated_candidate)
    visual = _visual_evidence(evaluated_candidate)
    execution = candidate.get("execution_validation")
    if not isinstance(execution, Mapping):
        execution = {"status": "pending", "reason": "no execution evidence attached"}
    else:
        execution = dict(execution)
    changed_fields = {
        _text(change.get("field"))
        for change in correction.get("changes", [])
        if isinstance(change, Mapping)
    }
    if correction.get("content_changed") and changed_fields.intersection(_EXECUTION_INVALIDATING_FIELDS):
        execution = {
            "status": "pending",
            "reason": "content_changed_requires_reexecution",
            "stale_evidence_status": str(execution.get("status", "unknown")),
            "invalidated_fields": sorted(changed_fields.intersection(_EXECUTION_INVALIDATING_FIELDS)),
        }
    compiler_applicable = (
        str(payload.get("type") or "").strip().lower() == "coding"
        or str(candidate.get("domain") or "").strip().lower() == "coding"
    )

    reasons: list[str] = []
    actions: list[str] = []
    if quality["structure"].get("required_missing"):
        reasons.append("required_content_missing")
        actions.append("repair_missing_content_fields")
    if not quality["executability"].get("executable"):
        reasons.append("not_executable")
        actions.append("repair_execution_contract_or_test_cases")
    if str(execution.get("status")) == "failed":
        reasons.append("reference_execution_failed")
        actions.append("independently_correct_reference_solution_and_expected_outputs")
    elif str(execution.get("status")) == "pending" and str(payload.get("type")) in _EXECUTABLE_TYPES:
        reasons.append("runtime_evidence_pending")
        actions.append("run_isolated_runtime_matrix")
    if visual.get("applicable") and not visual.get("available"):
        reasons.append("visual_engine_pending")
        actions.append("bind_concept_specific_deterministic_visual_engine")
    if not isinstance(payload.get("hints"), list) or len(payload.get("hints", [])) < 2:
        reasons.append("progressive_hints_incomplete")
        actions.append("author_progressive_hints_without_answer_disclosure")
    if not _text(payload.get("explanation")) and str(payload.get("type")) not in {"interview", "behavioral"}:
        reasons.append("explanation_missing")
        actions.append("author_independently_verified_explanation")
    if not candidate.get("canonical_skill_id") or not candidate.get("lesson_slug"):
        reasons.append("curriculum_mapping_incomplete")
        actions.append("map_to_canonical_skill_and_lesson")
    if correction.get("content_changed"):
        reasons.append("deterministic_correction_available")
        actions.append("human_review_corrected_payload_before_trust_transition")
    if correction.get("quarantine", {}).get("reasons"):
        reasons.append("correction_gate_pending")
        actions.append("resolve_correction_quarantine_reasons")
    for issue in deterministic_quality.get("issues", []):
        code = _text(issue.get("code"))
        if not code:
            continue
        reasons.append(f"quality_{code}")
        actions.append("resolve_quality_gate:" + code)
    reasons.append("source_and_answer_require_human_review")
    actions.append("human_review_before_trust_transition")
    return {
        "candidate_id": candidate.get("candidate_id"),
        "question_id": payload.get("id"),
        "fingerprint": candidate.get("fingerprint"),
        "bank_path": bank_path,
        "domain": candidate.get("domain"),
        "canonical_skill_id": candidate.get("canonical_skill_id"),
        "concept_id": candidate.get("concept_id"),
        "lesson_slug": candidate.get("lesson_slug"),
        "company_ids": candidate.get("company_ids", []),
        "company_tags_status": candidate.get("company_tags_status", "UNVERIFIED"),
        "candidate_status": candidate.get("candidate_status", "UNVERIFIED"),
        "trust_status": "UNVERIFIED",
        "serving_status": "QUARANTINED",
        "release_eligible": False,
        "quality": quality,
        "deterministic_quality": {
            "service_version": deterministic_quality.get("service_version"),
            "structural": deterministic_quality.get("structural"),
            "correctness": deterministic_quality.get("correctness"),
            "mapping": deterministic_quality.get("mapping"),
            "issues": deterministic_quality.get("issues", []),
            "review_queue_record": deterministic_quality.get("review_queue_record"),
        },
        "execution": dict(execution),
        "compiler_applicable": compiler_applicable,
        "visual": visual,
        "correction": {
            "service_version": correction.get("service_version"),
            "original_digest": correction.get("original_digest"),
            "repaired_digest": correction.get("repaired_digest"),
            "changed": bool(correction.get("content_changed")),
            "change_count": len(correction.get("changes", [])),
            "changes": correction.get("changes", []),
            "quarantine_reasons": correction.get("quarantine", {}).get("reasons", []),
            "promotion_allowed": False,
        },
        "source_evidence": candidate.get("source_evidence", {}),
        "review_reasons": sorted(set(reasons)),
        "repair_actions": sorted(set(actions)),
        "review_queue_version": REVIEW_QUEUE_VERSION,
    }


def process_candidates(
    candidates: Iterable[Mapping[str, Any]],
    *,
    bank_paths: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Process every supplied candidate without changing its source payload."""

    rows: list[dict[str, Any]] = []
    for candidate in candidates:
        domain = str(candidate.get("domain") or "other")
        rows.append(_review_record(candidate, (bank_paths or {}).get(domain, f"{domain}.json")))

    domains = Counter(str(row.get("domain") or "other") for row in rows)
    quality_failures = Counter()
    execution = Counter()
    compiler_execution = Counter()
    visual = Counter()
    execution_invalidated = Counter()
    review_ready = 0
    corrections = Counter()
    for row in rows:
        quality = row["quality"]
        if quality["structure"].get("all_required_present"):
            quality_failures["structure_pass"] += 1
        else:
            quality_failures["structure_fail"] += 1
        if quality["executability"].get("executable"):
            quality_failures["execution_shape_pass"] += 1
        else:
            quality_failures["execution_shape_fail"] += 1
        execution[str(row["execution"].get("status", "pending"))] += 1
        if row["execution"].get("reason") == "content_changed_requires_reexecution":
            execution_invalidated[str(row["execution"].get("stale_evidence_status", "unknown"))] += 1
        if row.get("compiler_applicable"):
            compiler_execution[str(row["execution"].get("status", "pending"))] += 1
        visual["available" if row["visual"].get("available") else "unavailable"] += 1
        if row.get("correction", {}).get("changed"):
            corrections["content_changed"] += 1
        else:
            corrections["content_unchanged"] += 1
        if row.get("correction", {}).get("quarantine_reasons"):
            corrections["correction_gate_pending"] += 1
        blocking_quality = any(
            issue.get("severity") == "error"
            for issue in row.get("deterministic_quality", {}).get("issues", [])
            if isinstance(issue, Mapping)
        )
        if not blocking_quality and not {"required_content_missing", "not_executable", "reference_execution_failed"}.intersection(row["review_reasons"]):
            review_ready += 1

    return {
        "pipeline_version": PIPELINE_VERSION,
        "review_queue_version": REVIEW_QUEUE_VERSION,
        "processed": len(rows),
        "summary": {
            "processed": len(rows),
            "domain_counts": dict(sorted(domains.items())),
            "quality_counts": dict(sorted(quality_failures.items())),
            "execution_counts": dict(sorted(execution.items())),
            "execution_invalidated_counts": dict(sorted(execution_invalidated.items())),
            "compiler_execution_counts": dict(sorted(compiler_execution.items())),
            "visual_counts": dict(sorted(visual.items())),
            "correction_counts": dict(sorted(corrections.items())),
            "review_ready": review_ready,
            "human_review_required": len(rows),
            "release_eligible": 0,
        },
        "records": rows,
    }


def process_committed_bank(root: str | Path | None = None) -> dict[str, Any]:
    """Run the production pass over the complete committed 10,000-question bank."""

    manifest, candidates = load_selected_candidates(root)
    bank_paths = {
        domain: str(metadata.get("path"))
        for domain, metadata in (manifest.get("summary", {}).get("domain_bank_files", {}) or {}).items()
        if isinstance(metadata, Mapping)
    }
    result = process_candidates(candidates, bank_paths=bank_paths)
    result["content_version"] = f"question-recovery-v1:{manifest['manifest_sha256'][:16]}"
    result["content_manifest"] = manifest
    return result


__all__ = ["load_selected_candidates", "process_candidates", "process_committed_bank"]
