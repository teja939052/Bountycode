"""Local mechanical package validation cache, never a release/grade authority.

Only the offline structural and semantic package checks are cacheable. Their
inputs are the exact package bytes, filename, canonical skill set, interpreter,
validation dependency versions and repository dependency fingerprints. Global
identity collisions are rechecked outside this cache on every scan.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path

PACKAGE_PREFIX = "backend/app/content/lesson_packages/"
CACHE_DIR = "backend/.sprint-validation-cache"
CACHE_SCHEMA = 2
MAX_ENTRY_BYTES = 16_384


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def validation_context(dependencies: dict, skills: set[str]) -> tuple[str | None, list[str]]:
    """Conservatively invalidate on any relevant group change.

    Candidate bank availability is *not* a dependency of the pure package
    shape/semantic validator. It remains a live independent release blocker.
    Individual package bytes are keyed separately; sibling collisions are
    checked globally. Never cache a released item, family, approval or grade.
    """
    groups = {}
    unresolved = []
    for name, group in sorted(dependencies.items()):
        if name == "candidate_bank_sources":
            continue
        files = {p: h for p, h in group["files"].items() if not p.startswith(PACKAGE_PREFIX)}
        groups[name] = files
        unresolved.extend(f"{name}:{p}" for p in group["unresolved_patterns"])
    if unresolved or not groups or not skills:
        return None, sorted(unresolved or ["validation_dependency_context_unavailable"])
    return digest({"schema": CACHE_SCHEMA, "files_by_group": groups,
                   "skills": sorted(skills), "python": sys.version,
                   "pydantic": version("pydantic"), "pydantic_core": version("pydantic-core")}), []


def _valid_row(row: object, name: str, source_hash: str) -> bool:
    """Only non-secret mechanical results, with strictly typed counters."""
    if not isinstance(row, dict) or set(row) - {
            "file", "sha256", "structural_errors", "semantic_error_count",
            "semantic_warning_count", "lesson_id", "schema_version", "hint_fingerprints"}:
        return False
    if row.get("file") != name or row.get("sha256") != source_hash:
        return False
    if "lesson_id" in row and (not isinstance(row["lesson_id"], str) or not row["lesson_id"]):
        return False
    if "lesson_id" in row:
        if type(row.get("schema_version")) is not int or row["schema_version"] not in (1, 2):
            return False
        fingerprints = row.get("hint_fingerprints")
        if not isinstance(fingerprints, list) or not all(
            isinstance(pair, list) and len(pair) == 2 and all(
                isinstance(h, str) and len(h) == 64 and all(c in "0123456789abcdef" for c in h)
                for h in pair) for pair in fingerprints
        ):
            return False
    elif "hint_fingerprints" in row or "schema_version" in row:
        return False
    errors = row.get("structural_errors")
    if not isinstance(errors, list) or not all(isinstance(e, str) and e for e in errors):
        return False
    # Global duplicate identity check must never be persisted per package.
    if "duplicate_package_identity" in errors:
        return False
    return all(type(row.get(k)) is int and row[k] >= 0 for k in
               ("semantic_error_count", "semantic_warning_count"))


class MechanicalValidationCache:
    def __init__(self, directory: Path, root: Path, context: str):
        root = root.resolve()
        directory = directory.absolute()
        resolved = directory.resolve()
        if resolved.is_relative_to(root):
            allowed = root / CACHE_DIR
            if resolved != allowed or directory != allowed:
                raise ValueError("cache must be in the ignored sprint cache directory or external scratch")
        if directory != resolved:
            raise ValueError("cache directory may not traverse symbolic links")
        resolved.mkdir(mode=0o700, parents=True, exist_ok=True)
        if not resolved.is_dir() or resolved.is_symlink():
            raise ValueError("cache must be a real directory")
        self.directory = resolved
        self.context = context
        self.hits = 0
        self.misses = 0
        self.write_errors = 0

    def _key(self, name: str, source_hash: str) -> str:
        return digest({"schema": CACHE_SCHEMA, "context": self.context,
                       "file": name, "source_sha256": source_hash})

    def get(self, name: str, source_hash: str) -> dict | None:
        key = self._key(name, source_hash)
        path = self.directory / f"{key}.json"
        try:
            # Cache is an optional accelerator, not a source of approval.
            if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_ENTRY_BYTES:
                raise ValueError("absent or unsafe cache entry")
            with path.open("rb") as fh:
                raw = fh.read(MAX_ENTRY_BYTES + 1)
            if len(raw) > MAX_ENTRY_BYTES:
                raise ValueError("oversized cache entry")
            entry = json.loads(raw)
            row = entry["row"]
            if (entry["schema"] != CACHE_SCHEMA or entry["key"] != key or
                    entry["row_sha256"] != digest(row) or not _valid_row(row, name, source_hash)):
                raise ValueError("stale or malformed cache")
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            self.misses += 1
            return None
        self.hits += 1
        return row

    def put(self, name: str, source_hash: str, row: dict) -> None:
        if not _valid_row(row, name, source_hash):
            raise ValueError("cache accepts only per-package mechanical results")
        key = self._key(name, source_hash)
        payload = json.dumps({"schema": CACHE_SCHEMA, "key": key, "row": row,
                              "row_sha256": digest(row)}, sort_keys=True).encode()
        if len(payload) > MAX_ENTRY_BYTES:
            self.write_errors += 1
            return
        temporary = None
        try:
            fd, temporary = tempfile.mkstemp(prefix=".validation-", dir=self.directory)
            with os.fdopen(fd, "wb") as fh:
                fh.write(payload)
            # Atomic publication, never follow an existing entry symlink.
            os.replace(temporary, self.directory / f"{key}.json")
        except OSError:
            self.write_errors += 1
        finally:
            if temporary is not None:
                try:
                    Path(temporary).unlink(missing_ok=True)
                except OSError:
                    self.write_errors += 1
