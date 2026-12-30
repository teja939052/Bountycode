"""Load and integrity-check the canonical quarantined materialized bank.

Standard-library only: evidence jobs do not initialize the app, DB models,
or curriculum/visual services. All existing consumers use this same loader.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

DEFAULT_BANK_DIR = Path("app/data/candidates/question_corrections_v1")
EXPECTED_MATERIALIZED_COUNT = 10_000

def _backend_root(root: str | Path | None) -> Path:
    return Path(root).resolve() if root is not None else Path(__file__).resolve().parents[2]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def load_materialized_candidates(
    root: str | Path | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Load and integrity-check the committed 10,000-question correction bank.

    The loader reads versioned files under ``app/data`` only.  It never loads
    question content from MongoDB and never alters the source records.
    """

    backend = _backend_root(root)
    directory = (backend / DEFAULT_BANK_DIR).resolve()
    manifest_path = (directory / "manifest.json").resolve()
    if not manifest_path.is_relative_to(backend) or not manifest_path.is_file():
        raise ValueError("materialized correction-bank manifest is missing")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    sidecar_path = directory / "manifest.integrity.json"
    sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
    actual_manifest = _sha256(manifest_path)
    integrity = manifest.get("integrity", {})
    unhashed = deepcopy(manifest)
    unhashed["integrity"].pop("manifest_sha256", None)
    canonical = (json.dumps(unhashed, ensure_ascii=False, sort_keys=True,
                            separators=(",", ":"), default=str) + "\n").encode("utf-8")
    if (sidecar.get("manifest_file_sha256") != actual_manifest
            or sidecar.get("manifest_file_bytes") != manifest_path.stat().st_size
            or integrity.get("manifest_sha256") != hashlib.sha256(canonical).hexdigest()
            or sidecar.get("manifest_sha256") != integrity.get("manifest_sha256")):
        raise ValueError("correction-bank manifest integrity mismatch")
    files = manifest.get("candidate_files")
    if not isinstance(files, Mapping) or not files:
        raise ValueError("correction-bank manifest has no candidate files")

    candidates: list[dict[str, Any]] = []
    seen: set[str] = set()
    file_evidence: dict[str, dict[str, Any]] = {}
    for domain, metadata in sorted(files.items()):
        metadata = _mapping(metadata)
        relative_path = metadata.get("path")
        if not isinstance(relative_path, str) or not relative_path:
            raise ValueError(f"invalid candidate file metadata for {domain}")
        path = (directory / relative_path).resolve()
        if not path.is_relative_to(directory) or not path.is_file():
            raise ValueError(f"candidate file is missing for {domain}")
        actual_hash = _sha256(path)
        declared_hash = _text(metadata.get("sha256"))
        if not declared_hash or actual_hash != declared_hash or metadata.get("bytes") != path.stat().st_size:
            raise ValueError(f"candidate file hash mismatch for {domain}")
        packet = json.loads(path.read_text(encoding="utf-8"))
        rows = packet.get("questions", packet.get("candidates")) if isinstance(packet, Mapping) else None
        if not isinstance(rows, list) or len(rows) != int(metadata.get("count", -1)):
            raise ValueError(f"candidate count mismatch for {domain}")
        file_evidence[str(domain)] = {
            "path": path.relative_to(backend).as_posix(),
            "sha256": actual_hash,
            "count": len(rows),
        }
        for candidate in rows:
            if not isinstance(candidate, dict):
                raise ValueError(f"non-object candidate in {domain}")
            candidate_id = _text(candidate.get("candidate_id"))
            if not candidate_id or candidate_id in seen:
                raise ValueError(f"duplicate candidate identity: {candidate_id or '<missing>'}")
            if candidate.get("domain") != domain:
                raise ValueError(f"candidate domain mismatch for {candidate_id}")
            seen.add(candidate_id)
            candidates.append(candidate)

    aggregate = hashlib.sha256("".join(
        f"{domain}:{meta['sha256']}\n" for domain, meta in sorted(file_evidence.items())
    ).encode("utf-8")).hexdigest()
    if aggregate != integrity.get("aggregate_content_sha256") or aggregate != sidecar.get("aggregate_content_sha256"):
        raise ValueError("correction-bank aggregate hash mismatch")
    declared_total = int(_mapping(manifest.get("summary")).get("processed", -1))
    if declared_total != len(candidates):
        raise ValueError(f"manifest processed count mismatch: {declared_total} != {len(candidates)}")
    return (
        {
            "bank_version": manifest.get("bank_version", "unknown"),
            "manifest_path": manifest_path.relative_to(backend).as_posix(),
            "manifest_sha256": _sha256(manifest_path),
            "declared_count": declared_total,
            "file_evidence": file_evidence,
            "policy": deepcopy(_mapping(manifest.get("policy"))),
        },
        candidates,
    )


