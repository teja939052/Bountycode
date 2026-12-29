"""Join full-bank evidence into a safe publication-review queue.

This module is deliberately a hand-off, not a promotion mechanism.  It joins
the versioned content, visual and compiler artifacts by candidate identity and
emits only identity, provenance hashes and remediation state.  Question
payloads, answers, expected outputs and private tests never leave the bank
loader through this artifact.
"""

from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Mapping

from app.services.question_mapping_registry import derive_canonical_mappings
from app.services.question_release_readiness import load_materialized_candidates


SERVICE_VERSION = "question-publication-queue.v1"
ARTIFACT_VERSION = "question-publication-queue-artifact.v1"
EXPECTED_COUNT = 10_000

_DOMAIN_ORDER = {
    "coding": 0,
    "dsa": 1,
    "sql": 2,
    "cs_fundamentals": 3,
    "computational_thinking": 4,
    "aptitude": 5,
    "reasoning": 6,
    "verbal": 7,
    "behavioral": 8,
    "interview": 9,
}


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _digest(payload: Mapping[str, Any]) -> str:
    encoded = json.dumps(dict(payload), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _read_json(path: Path) -> Mapping[str, Any] | None:
    if not path.is_file():
        return None
    value = json.loads(path.read_text(encoding="utf-8"))
    return value if isinstance(value, Mapping) else None


def _records_by_candidate(packet: Mapping[str, Any] | None) -> dict[str, Mapping[str, Any]]:
    if not packet:
        return {}
    rows = packet.get("records")
    if not isinstance(rows, list):
        return {}
    result: dict[str, Mapping[str, Any]] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        candidate_id = _text(row.get("candidate_id"))
        if candidate_id:
            result[candidate_id] = row
    return result


def _content_reason_codes(row: Mapping[str, Any] | None) -> list[str]:
    if not row:
        return ["content_artifact_missing"]
    values = row.get("reason_codes")
    if isinstance(values, list):
        return [_text(value) for value in values if _text(value)]
    return []


def _compiler_required(candidate: Mapping[str, Any]) -> bool:
    payload = _mapping(candidate.get("payload"))
    question_type = _text(payload.get("type") or payload.get("question_type")).lower()
    domain = _text(candidate.get("domain")).lower()
    return question_type in {"coding", "sql"} or domain in {"coding", "sql"}


def _review_priority(blockers: list[str], evidence: Mapping[str, Any], domain: str) -> dict[str, Any]:
    """Return a stable review order without changing trust or publication state.

    Reviewers should see the closest-to-release records first, then the records
    with the fewest deterministic blockers. This is an operational ordering
    signal only; it never converts a candidate into a servable question.
    """
    evidence_score = sum(
        1
        for key, value in evidence.items()
        if key == "content" and value == "present"
        or key == "visual" and value in {"QUESTION_BOUND_VERIFIED", "QUESTION_BOUND_REVIEW"}
        or key == "compiler" and value == "passed"
    )
    blocker_count = len(set(blockers))
    band = "review_now" if blocker_count == 1 and blockers == ["human_quality_review_required"] else (
        "near_release" if blocker_count <= 2 else "repair_required"
    )
    return {
        "band": band,
        "evidence_score": evidence_score,
        "blocker_count": blocker_count,
        "sort_key": [
            0 if band == "review_now" else 1 if band == "near_release" else 2,
            blocker_count,
            -evidence_score,
            _DOMAIN_ORDER.get(domain, 99),
        ],
    }


def _safe_status(
    content: Mapping[str, Any] | None,
    visual: Mapping[str, Any] | None,
    compiler: Mapping[str, Any] | None,
    compiler_required: bool,
    canonical_mapping: Mapping[str, Any],
) -> tuple[str, list[str]]:
    blockers: list[str] = []
    content_state = _text(_mapping(content).get("record_state"))
    if not content:
        blockers.append("content_artifact_missing")
    elif content_state == "BLOCKED":
        blockers.append("content_blocked")
    elif _mapping(content).get("human_review_required") is True:
        blockers.append("human_quality_review_required")

    visual_status = _text(_mapping(visual).get("status"))
    if not visual:
        blockers.append("visual_artifact_missing")
    elif visual_status != "QUESTION_BOUND_VERIFIED":
        blockers.append(f"visual_{visual_status.lower() or 'unverified'}")

    if compiler_required:
        compiler_status = _text(_mapping(compiler).get("status")).lower()
        if not compiler:
            blockers.append("compiler_artifact_missing")
        elif compiler_status != "passed":
            blockers.append(f"compiler_{compiler_status or 'unverified'}")

    for issue in canonical_mapping.get("issues", []):
        blockers.append(f"mapping_{_text(issue) or 'incomplete'}")

    # All records remain non-servable until content review and release metadata
    # are independently completed, even when automated checks are green.
    if blockers:
        return "BLOCKED" if any(code not in {"human_quality_review_required"} for code in blockers) else "HUMAN_REVIEW_REQUIRED", blockers
    return "HUMAN_REVIEW_REQUIRED", ["human_quality_review_required", "release_metadata_required"]


def build_publication_queue(
    candidates: Iterable[Mapping[str, Any]],
    *,
    content_artifact: Mapping[str, Any] | None,
    visual_artifact: Mapping[str, Any] | None,
    compiler_artifact: Mapping[str, Any] | None,
    expected_count: int = EXPECTED_COUNT,
) -> dict[str, Any]:
    content_rows = _records_by_candidate(content_artifact)
    visual_rows = _records_by_candidate(visual_artifact)
    compiler_rows = _records_by_candidate(compiler_artifact)
    queue: list[dict[str, Any]] = []
    status_counts: Counter[str] = Counter()
    blocker_counts: Counter[str] = Counter()
    trust_counts: Counter[str] = Counter()
    serving_counts: Counter[str] = Counter()

    for candidate in candidates:
        candidate_id = _text(candidate.get("candidate_id"))
        payload = _mapping(candidate.get("payload"))
        content = content_rows.get(candidate_id)
        visual = visual_rows.get(candidate_id)
        compiler = compiler_rows.get(candidate_id)
        canonical_mapping = derive_canonical_mappings(candidate)
        status, blockers = _safe_status(
            content,
            visual,
            compiler,
            _compiler_required(candidate),
            canonical_mapping,
        )
        row = {
            "candidate_id": candidate_id,
            "question_id": _text(payload.get("id")),
            "domain": _text(candidate.get("domain")) or "other",
            "content_sha256": _digest(payload),
            "source_record_sha256": _text(candidate.get("record_sha256")),
            "source_payload_sha256": _text(candidate.get("source_payload_sha256")),
            "source_bank_path": _text(candidate.get("source_bank_path")),
            "trust_status": _text(candidate.get("trust_status")) or "UNVERIFIED",
            "serving_status": _text(candidate.get("serving_status")) or "QUARANTINED",
            "publication_status": status,
            "blocker_codes": sorted(set(blockers)),
            "evidence": {
                "content": "present" if content else "missing",
                "visual": _text(_mapping(visual).get("status")) or "missing",
                "compiler": _text(_mapping(compiler).get("status")) or ("not_applicable" if not _compiler_required(candidate) else "missing"),
            },
            "mapping": {
                "canonical_skill_id": canonical_mapping.get("canonical_skill_id"),
                "canonical_domain": canonical_mapping.get("canonical_domain"),
                "concept_id": canonical_mapping.get("concept_id"),
                "pattern": canonical_mapping.get("pattern"),
                "lesson_slug": canonical_mapping.get("lesson_slug"),
                "lesson_registry_match": canonical_mapping.get("lesson_registry_match") is True,
                "assessment_family": canonical_mapping.get("assessment_family"),
                "assessment_reference": canonical_mapping.get("assessment_reference"),
                "assessment_reference_valid": canonical_mapping.get("assessment_reference_valid") is True,
                "status": "complete" if canonical_mapping.get("mapping_complete") is True else "needs_review",
                "issues": list(canonical_mapping.get("issues", [])),
            },
        }
        row["review_priority"] = _review_priority(
            row["blocker_codes"], row["evidence"], row["domain"]
        )
        queue.append(row)
        status_counts[status] += 1
        blocker_counts.update(row["blocker_codes"])
        trust_counts[row["trust_status"]] += 1
        serving_counts[row["serving_status"]] += 1

    queue.sort(
        key=lambda row: (
            *row["review_priority"]["sort_key"],
            row["candidate_id"],
        )
    )
    if len(queue) != expected_count:
        raise ValueError(f"publication queue count mismatch: {len(queue)} != {expected_count}")
    priority_counts = Counter(row["review_priority"]["band"] for row in queue)
    return {
        "service_version": SERVICE_VERSION,
        "artifact_version": ARTIFACT_VERSION,
        "processed": len(queue),
        "expected": expected_count,
        "summary": {
            "processed": len(queue),
            "exact_count_match": len(queue) == expected_count,
            "publication_status_counts": dict(sorted(status_counts.items())),
            "blocker_counts": dict(sorted(blocker_counts.items())),
            "trust_status_counts": dict(sorted(trust_counts.items())),
            "serving_status_counts": dict(sorted(serving_counts.items())),
            "release_eligible": 0,
            "promotion_allowed": 0,
            "human_review_queue": len(queue),
            "ordered_for_review": True,
            "priority_band_counts": dict(sorted(priority_counts.items())),
        },
        "policy": {
            "payloads_emitted": False,
            "answers_emitted": False,
            "expected_outputs_emitted": False,
            "private_tests_emitted": False,
            "database_accessed": False,
            "llm_used": False,
            "trust_transition_performed": False,
            "promotion_allowed": False,
            "release_eligible": 0,
        },
        "records": queue,
    }


def build_materialized_publication_queue(root: str | Path | None = None, *, expected_count: int = EXPECTED_COUNT) -> dict[str, Any]:
    backend = Path(root).resolve() if root is not None else Path(__file__).resolve().parents[2]
    _, candidates = load_materialized_candidates(backend)
    content_path = backend / "docs/research/question_content_production_v1/review_queue.json"
    visual_path = backend / "docs/research/question_visual_correctness_v1.json"
    compiler_path = backend / "docs/research/question_compiler_certification_v1.json"
    artifact = build_publication_queue(
        candidates,
        content_artifact=_read_json(content_path),
        visual_artifact=_read_json(visual_path),
        compiler_artifact=_read_json(compiler_path),
        expected_count=expected_count,
    )
    artifact["inputs"] = {
        "candidate_bank": "app/data/candidates/question_corrections_v1",
        "content_artifact": content_path.relative_to(backend).as_posix() if content_path.is_file() else None,
        "visual_artifact": visual_path.relative_to(backend).as_posix() if visual_path.is_file() else None,
        "compiler_artifact": compiler_path.relative_to(backend).as_posix() if compiler_path.is_file() else None,
    }
    return artifact


__all__ = ["build_materialized_publication_queue", "build_publication_queue"]
