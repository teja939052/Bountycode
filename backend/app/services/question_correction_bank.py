"""Materialize a versioned, quarantined bank of deterministic corrections.

This is an artifact writer, not a release path.  It consumes the canonical
question production pipeline and the existing fail-closed content repair
service, while keeping the source recovery bank untouched.  The output is
intended for human review and later independent verification only.
"""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Mapping

from app.services.question_content_repair import QUARANTINED, UNVERIFIED, repair_candidate
from app.services.question_production_pipeline import (
    DEFAULT_BANK_DIR,
    load_selected_candidates,
    process_candidates,
)


SERVICE_VERSION = "question-correction-bank.v1"
OUTPUT_DIR = Path("app/data/candidates/question_corrections_v1")
_POLICY = {
    "candidate_status": QUARANTINED,
    "trust_status": UNVERIFIED,
    "serving_status": QUARANTINED,
    "promotion_allowed": False,
    "release_eligible": False,
    "database_accessed": False,
    "source_bank_overwritten": False,
    "llm_used": False,
}


def _backend_root(root: str | Path | None) -> Path:
    return Path(root).resolve() if root is not None else Path(__file__).resolve().parents[2]


def _canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
        + "\n"
    ).encode("utf-8")


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _atomic_json_write(path: Path, value: Any) -> tuple[str, int]:
    """Write a JSON artifact with fsync + same-directory atomic replacement."""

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
    return _sha256(data), len(data)


def _safe_output_dir(backend: Path, output_dir: str | Path | None) -> Path:
    source = (backend / DEFAULT_BANK_DIR).resolve()
    target = (backend / (output_dir or OUTPUT_DIR)).resolve()
    if target == source or source in target.parents:
        raise ValueError("correction output must not be the source bank or a child of it")
    if not target.is_relative_to(backend):
        raise ValueError("correction output must remain under the backend root")
    return target


def _bank_paths(source_manifest: Mapping[str, Any]) -> dict[str, str]:
    summary = source_manifest.get("summary")
    files = summary.get("domain_bank_files", {}) if isinstance(summary, Mapping) else {}
    return {
        str(domain): str(metadata.get("path"))
        for domain, metadata in files.items()
        if isinstance(metadata, Mapping) and isinstance(metadata.get("path"), str)
    }


def _record(
    candidate: Mapping[str, Any],
    repair: Mapping[str, Any],
    review: Mapping[str, Any],
    *,
    bank_path: str,
) -> dict[str, Any]:
    payload = repair.get("payload")
    if not isinstance(payload, Mapping):
        raise ValueError(f"repair returned no payload for {candidate.get('candidate_id')}")
    if payload.get("trust_status") != UNVERIFIED:
        raise ValueError("repair output violated UNVERIFIED policy")
    if payload.get("serving_status") != QUARANTINED:
        raise ValueError("repair output violated QUARANTINED serving policy")
    if payload.get("candidate_status") != QUARANTINED:
        raise ValueError("repair output violated QUARANTINED candidate policy")

    source_evidence = deepcopy(candidate.get("source_evidence", {}))
    if not isinstance(source_evidence, Mapping):
        raise ValueError(f"source evidence is not an object for {candidate.get('candidate_id')}")
    candidate_id = str(candidate.get("candidate_id") or "")
    if not candidate_id:
        raise ValueError("candidate identity is missing")

    correction = {
        "service_version": repair.get("service_version"),
        "original_digest": repair.get("original_digest"),
        "repaired_digest": repair.get("repaired_digest"),
        "changed": bool(repair.get("content_changed")),
        "change_count": len(repair.get("changes", [])),
        "changes": deepcopy(repair.get("changes", [])),
        "quarantine_reasons": deepcopy(repair.get("quarantine", {}).get("reasons", [])),
        "trust_status": UNVERIFIED,
        "serving_status": QUARANTINED,
        "promotion_allowed": False,
        "release_eligible": False,
    }
    base = {
        "candidate_id": candidate_id,
        "fingerprint": candidate.get("fingerprint"),
        "domain": candidate.get("domain"),
        "source_bank_path": bank_path,
        "source_candidate_identity": {
            "candidate_id": candidate_id,
            "fingerprint": candidate.get("fingerprint"),
            "domain": candidate.get("domain"),
            "canonical_skill_id": candidate.get("canonical_skill_id"),
            "concept_id": candidate.get("concept_id"),
            "lesson_slug": candidate.get("lesson_slug"),
            "company_ids": deepcopy(candidate.get("company_ids", [])),
        },
        "source_payload_sha256": repair.get("original_digest"),
        "source_evidence": source_evidence,
        "payload": deepcopy(dict(payload)),
        "correction": correction,
        "trust_status": UNVERIFIED,
        "serving_status": QUARANTINED,
        "candidate_status": QUARANTINED,
        "promotion_allowed": False,
        "release_eligible": False,
        "production_review": {
            "review_reasons": deepcopy(review.get("review_reasons", [])),
            "repair_actions": deepcopy(review.get("repair_actions", [])),
            "quality": deepcopy(review.get("quality", {})),
            "execution": deepcopy(review.get("execution", {})),
            "visual": deepcopy(review.get("visual", {})),
        },
    }
    base["record_sha256"] = _sha256(_canonical_bytes(base))
    return base


def _domain_packet(domain: str, records: list[dict[str, Any]], source_manifest_sha256: str) -> dict[str, Any]:
    return {
        "bank_version": SERVICE_VERSION,
        "domain": domain,
        "source_manifest_sha256": source_manifest_sha256,
        "count": len(records),
        "policy": deepcopy(_POLICY),
        "questions": records,
    }


def materialize_question_corrections(
    root: str | Path | None = None,
    *,
    output_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Process and atomically materialize all selected candidates.

    The function deliberately calls ``process_candidates`` from the canonical
    production pipeline.  It then calls the same repair service to materialize
    the corrected payload and asserts that the pipeline's repair digest agrees.
    This prevents the review queue and the emitted artifact from drifting.
    """

    backend = _backend_root(root)
    target = _safe_output_dir(backend, output_dir)
    source_manifest, candidates = load_selected_candidates(backend)
    source_paths = _bank_paths(source_manifest)
    production = process_candidates(candidates, bank_paths=source_paths)
    reviews = {str(row.get("candidate_id")): row for row in production.get("records", [])}
    if len(reviews) != len(candidates):
        raise ValueError("canonical production pipeline did not return one review per candidate")

    by_domain: dict[str, list[dict[str, Any]]] = {}
    correction_counts = Counter()
    reason_counts = Counter()
    preserved_evidence = 0
    digest_matches = 0
    for candidate in candidates:
        candidate_id = str(candidate.get("candidate_id") or "")
        review = reviews.get(candidate_id)
        if review is None:
            raise ValueError(f"missing canonical review for {candidate_id}")
        repair = repair_candidate(candidate)
        pipeline_correction = review.get("correction", {})
        if pipeline_correction.get("repaired_digest") != repair.get("repaired_digest"):
            raise ValueError(f"repair digest drift for {candidate_id}")
        digest_matches += 1
        if isinstance(candidate.get("source_evidence"), Mapping):
            preserved_evidence += 1
        record = _record(
            candidate,
            repair,
            review,
            bank_path=source_paths.get(str(candidate.get("domain")), f"{candidate.get('domain')}.json"),
        )
        domain = str(candidate.get("domain") or "other")
        by_domain.setdefault(domain, []).append(record)
        correction_counts["content_changed" if record["correction"]["changed"] else "content_unchanged"] += 1
        correction_counts["quarantined"] += 1
        correction_counts["promotion_allowed"] += int(record["promotion_allowed"])
        correction_counts["release_eligible"] += int(record["release_eligible"])
        for reason in record["correction"]["quarantine_reasons"]:
            reason_counts[str(reason)] += 1

    target.mkdir(parents=True, exist_ok=True)
    file_metadata: dict[str, dict[str, Any]] = {}
    for domain, records in sorted(by_domain.items()):
        packet = _domain_packet(domain, records, str(source_manifest["manifest_sha256"]))
        path = target / f"{domain}.json"
        sha256, byte_count = _atomic_json_write(path, packet)
        file_metadata[domain] = {
            "path": path.name,
            "count": len(records),
            "bytes": byte_count,
            "sha256": sha256,
        }

    aggregate_input = "".join(
        f"{domain}:{metadata['sha256']}\n"
        for domain, metadata in sorted(file_metadata.items())
    ).encode("utf-8")
    aggregate_sha256 = _sha256(aggregate_input)
    summary = {
        "processed": len(candidates),
        "domain_counts": {domain: len(records) for domain, records in sorted(by_domain.items())},
        "correction_counts": dict(sorted(correction_counts.items())),
        "correction_reason_counts": dict(sorted(reason_counts.items())),
        "source_evidence_preserved": preserved_evidence,
        "pipeline_repair_digest_matches": digest_matches,
        "trust_status_counts": {UNVERIFIED: len(candidates)},
        "serving_status_counts": {QUARANTINED: len(candidates)},
        "promotion_allowed": 0,
        "release_eligible": 0,
        "production_review_summary": deepcopy(production.get("summary", {})),
    }
    manifest_without_hash = {
        "bank_version": SERVICE_VERSION,
        "source_bank": {
            "path": source_manifest.get("path"),
            "manifest_sha256": source_manifest.get("manifest_sha256"),
            "selected_candidates": len(candidates),
        },
        "policy": deepcopy(_POLICY),
        "summary": summary,
        "candidate_files": file_metadata,
        "integrity": {
            "hash_algorithm": "sha256",
            "aggregate_content_sha256": aggregate_sha256,
            "manifest_hash_scope": "canonical manifest with integrity.manifest_sha256 omitted",
        },
    }
    manifest_sha256 = _sha256(_canonical_bytes(manifest_without_hash))
    manifest = deepcopy(manifest_without_hash)
    manifest["integrity"]["manifest_sha256"] = manifest_sha256
    manifest_path = target / "manifest.json"
    manifest_file_sha256, manifest_bytes = _atomic_json_write(manifest_path, manifest)
    manifest["integrity"]["manifest_file_sha256"] = manifest_file_sha256
    manifest["integrity"]["manifest_file_bytes"] = manifest_bytes
    # Keep the self-hash out of the manifest hash scope, but persist the final
    # file digest in a sidecar so consumers can verify the exact atomic file.
    _atomic_json_write(target / "manifest.integrity.json", {
        "bank_version": SERVICE_VERSION,
        "manifest_path": manifest_path.name,
        "manifest_sha256": manifest_sha256,
        "manifest_file_sha256": manifest_file_sha256,
        "manifest_file_bytes": manifest_bytes,
        "aggregate_content_sha256": aggregate_sha256,
        "source_manifest_sha256": source_manifest.get("manifest_sha256"),
    })
    return {
        "service_version": SERVICE_VERSION,
        "output_dir": target.relative_to(backend).as_posix(),
        "manifest_path": manifest_path.relative_to(backend).as_posix(),
        "manifest_sha256": manifest_sha256,
        "manifest_file_sha256": manifest_file_sha256,
        "aggregate_content_sha256": aggregate_sha256,
        "summary": summary,
        "candidate_files": file_metadata,
    }


__all__ = ["OUTPUT_DIR", "SERVICE_VERSION", "materialize_question_corrections"]
