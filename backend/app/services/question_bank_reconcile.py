"""Deterministic, read-only reconciliation manifest for governed question banks.

The question-bank audit is the finding authority.  This module projects those
findings into a review manifest with explicit source-preservation or
quarantine decisions.  It deliberately does not import ``question_store`` or
any database client: question payloads remain in versioned files, and this
manifest is not a release or promotion mechanism.

``KEEP`` has a deliberately narrow meaning here: retain the exact source
record as a candidate for human review.  It never means trusted, published, or
eligible to serve students.
"""

from __future__ import annotations

from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Iterable, Mapping, Sequence

from app.services.question_bank_audit import (
    DEFAULT_BATCH_SIZE,
    audit_question_banks,
    content_fingerprint,
    governed_bank_specs,
    iter_batches,
)
from app.services.question_release import normalize_question


MANIFEST_VERSION = "question-bank-reconciliation.v1"
POLICY_VERSION = "question-bank-reconciliation-policy.v1"
ALL_BATCHES = "all"

# Inventory is deliberately a separate, opt-in projection.  It is not a second
# bank registry and it never feeds question_store or a release operation.
INVENTORY_MODE = "INVENTORY_ONLY"
_INVENTORY_ROOTS = ("app/data", "app/content")
_INVENTORY_PATH_SIGNALS = frozenset(
    {
        "aptitude",
        "bank",
        "banks",
        "candidate",
        "candidates",
        "coding",
        "dsa",
        "interview",
        "leetcode",
        "mcq",
        "placement",
        "problem",
        "problems",
        "question",
        "questions",
        "quiz",
        "reasoning",
        "release",
        "releases",
        "sql",
        "striver",
        "verbal",
    }
)
_INVENTORY_PATH_EXCLUSIONS = frozenset(
    {
        "audit",
        "backups",
        "blog",
        "blogs",
        "catalog",
        "curriculum",
        "curricula",
        "learning",
        "lesson",
        "lessons",
        "lesson_packages",
        "manifest",
        "manifests",
        "metadata",
        "navigation",
        "private",
        "quality_reports",
        "research",
        "recovery",
        "report",
        "reports",
        "resource",
        "resources",
        "world",
        "worlds",
    }
)
_QUESTION_TYPES = frozenset(
    {
        "aptitude",
        "behavioral",
        "coding",
        "hr",
        "interview",
        "logical",
        "mcq",
        "pseudocode",
        "reasoning",
        "short_answer",
        "sql",
        "verbal",
    }
)
_PROMPT_FIELDS = ("question", "prompt", "text", "question_text")

_BATCH_RANGE = re.compile(r"^(?P<start>\d+):(?P<end>\d+)$")
_BATCH_INCLUSIVE = re.compile(r"^(?P<start>\d+)-(?P<end>\d+)$")


def _default_backend_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _path_tokens(path: Path) -> set[str]:
    return {
        token
        for part in path.parts
        for token in re.split(r"[^a-z0-9]+", part.lower())
        if token
    }


def _inventory_path_allowed(relative_path: Path) -> bool:
    """Return whether a path is a conservative inventory candidate.

    JSON under ``app/data`` and ``app/content`` is not inherently a question
    bank: lesson packages, curriculum projections and reports also live there.
    A path must carry a question-bank signal and must not carry a known
    lesson/content-artifact signal before its JSON shape is inspected.
    """

    if relative_path.suffix.lower() != ".json":
        return False
    tokens = _path_tokens(relative_path.with_suffix(""))
    if tokens & _INVENTORY_PATH_EXCLUSIONS:
        return False
    return bool(tokens & _INVENTORY_PATH_SIGNALS)


def _canonical_registry_paths() -> frozenset[str]:
    return frozenset(
        str(spec.bank).replace("\\", "/")
        for spec in governed_bank_specs(include_offline_artifacts=False)
    )


def _inventory_records(payload: Any) -> tuple[str, list[Any]] | None:
    """Extract only the two bank containers accepted by the audit.

    In particular, a lesson object with a ``lessons``/``activities`` list is
    not treated as a question source merely because it is valid JSON.
    """

    if isinstance(payload, list):
        return "json_array", payload
    if isinstance(payload, Mapping) and isinstance(payload.get("questions"), list):
        return "questions_envelope", payload["questions"]
    return None


def _question_shape(record: Any) -> str | None:
    """Classify a recoverable question-shaped record without exposing it."""

    if not isinstance(record, Mapping):
        return None
    raw_id = record.get("id")
    prompt = next(
        (
            value
            for field in _PROMPT_FIELDS
            for value in (record.get(field),)
            if isinstance(value, str) and value.strip()
        ),
        None,
    )
    kind = record.get("type") or record.get("question_type")
    if not isinstance(raw_id, str) or not raw_id.strip() or prompt is None:
        return None
    if not isinstance(kind, str) or kind not in _QUESTION_TYPES:
        return None

    # Keep the distinction useful to reviewers without copying any content.
    # A canonical shape is only a deterministic schema check; it is not a
    # trust, serving, or promotion decision.
    try:
        normalize_question(dict(record))
    except (TypeError, ValueError):
        return "question_like"
    return "canonical_question_shape"


def _inventory_source_row(path: Path, relative_path: str) -> dict[str, Any] | None:
    """Return a hash-and-counts-only row for one discovered source file."""

    raw_bytes = path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8-sig"))

    extracted = _inventory_records(payload)
    if extracted is None:
        return None
    json_shape, records = extracted
    shape_counts: dict[str, int] = defaultdict(int)
    for record in records:
        shape = _question_shape(record)
        if shape:
            shape_counts[shape] += 1
    question_count = sum(shape_counts.values())
    if not question_count:
        return None

    file_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    return {
        "path": relative_path,
        "sha256": file_sha256,
        "file_sha256": file_sha256,
        "json_shape": json_shape,
        "records": len(records),
        "question_shaped_records": question_count,
        "schema_shape_counts": dict(sorted(shape_counts.items())),
        "decision": "QUARANTINE",
        "quarantine_reason": "discovered_outside_canonical_registry",
    }


def discover_question_sources(*, backend_root: str | Path | None = None) -> dict[str, Any]:
    """Discover unregistered question-shaped JSON sources by path and shape.

    This is intentionally a source inventory, not a question-bank audit.  It
    reports only relative paths, source hashes and counts.  Every discovered
    source is quarantined, and the canonical ``BANK_OWNERSHIP`` registry is
    never changed by this function.
    """

    root = Path(backend_root).resolve() if backend_root is not None else _default_backend_root()
    registered = _canonical_registry_paths()
    scanned_json_files = 0
    path_candidate_files = 0
    registered_files_skipped = 0
    non_question_shape_candidates = 0
    unreadable_candidates = 0
    sources: list[dict[str, Any]] = []

    for root_name in _INVENTORY_ROOTS:
        directory = (root / root_name).resolve()
        if not directory.exists():
            continue
        if not directory.is_relative_to(root):
            raise ValueError(f"inventory root escapes backend root: {root_name}")
        for path in sorted(directory.rglob("*.json"), key=lambda item: item.as_posix().lower()):
            if not path.is_file():
                continue
            resolved = path.resolve()
            if not resolved.is_relative_to(root):
                continue
            relative_path = resolved.relative_to(root).as_posix()
            scanned_json_files += 1
            if not _inventory_path_allowed(Path(relative_path)):
                continue
            path_candidate_files += 1
            if relative_path in registered:
                registered_files_skipped += 1
                continue
            try:
                row = _inventory_source_row(resolved, relative_path)
            except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
                unreadable_candidates += 1
                continue
            if row is None:
                non_question_shape_candidates += 1
                continue
            sources.append(row)

    sources.sort(key=lambda row: str(row["path"]))
    file_hashes = {str(row["path"]): str(row["sha256"]) for row in sources}
    shape_counts: dict[str, int] = defaultdict(int)
    question_records = 0
    for row in sources:
        question_records += int(row["question_shaped_records"])
        for shape, count in row["schema_shape_counts"].items():
            shape_counts[str(shape)] += int(count)

    return {
        "manifest_version": MANIFEST_VERSION,
        "policy_version": POLICY_VERSION,
        "mode": INVENTORY_MODE,
        "deterministic": True,
        "read_only": True,
        "database_accessed": False,
        "content_mutated": False,
        "promotion_performed": False,
        "question_payloads_included": False,
        "scope": {
            "backend_root": root.as_posix(),
            "source": "filesystem_inventory_opt_in",
            "governed_roots": list(_INVENTORY_ROOTS),
            "path_policy": "question-bank path signal plus bank-shaped JSON container",
            "schema_policy": "id + prompt/text alias + supported question type",
            "canonical_registry_preserved": True,
            "quarantine_default": True,
        },
        "summary": {
            "scanned_json_files": scanned_json_files,
            "path_candidate_files": path_candidate_files,
            "registered_files_skipped": registered_files_skipped,
            "non_question_shape_candidates": non_question_shape_candidates,
            "unreadable_candidates": unreadable_candidates,
            "discovered_sources": len(sources),
            "discovered_question_shaped_records": question_records,
            "quarantined_sources": len(sources),
            "schema_shape_counts": dict(sorted(shape_counts.items())),
        },
        "sources": sources,
        "file_hashes": dict(sorted(file_hashes.items())),
        "decision_policy": {
            "discovered_source": "QUARANTINE",
            "meaning": "source evidence only; never eligible to serve or promote",
            "no_automatic_promotion": True,
            "payloads_emitted": False,
        },
    }


def build_inventory_manifest(*, backend_root: str | Path | None = None) -> dict[str, Any]:
    """Explicit inventory-mode entry point used by the reconciliation CLI."""

    return discover_question_sources(backend_root=backend_root)


def _resolve_path(raw_path: str | Path, backend_root: Path) -> tuple[Path, str]:
    """Resolve a bank path using the same backend-root contract as the audit."""

    raw = Path(raw_path)
    if raw.is_absolute():
        resolved = raw.resolve()
    elif raw.parts[:2] == ("backend", "app"):
        resolved = (backend_root.parent / raw).resolve()
    else:
        resolved = (backend_root / raw).resolve()
    root = backend_root.resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f"bank path escapes backend root: {raw_path}")
    return resolved, resolved.relative_to(root).as_posix()


def parse_batch_selector(selector: str | None, total_batches: int) -> tuple[int, ...]:
    """Return zero-based global batch indexes selected by a CLI selector.

    The selector is ``all`` (the default), one index such as ``3``, a
    half-open range such as ``2:5``, or an inclusive range such as ``2-5``.
    Global batches use stable bank-path order followed by source record order.
    """

    if type(total_batches) is not int or total_batches < 0:
        raise ValueError("total_batches must be a non-negative integer")
    raw = ALL_BATCHES if selector is None else str(selector).strip().lower()
    if raw in {"", ALL_BATCHES}:
        return tuple(range(total_batches))

    indexes: range
    if raw.isdigit():
        index = int(raw)
        if index >= total_batches:
            raise ValueError(f"batch index {index} is outside 0..{max(total_batches - 1, 0)}")
        indexes = range(index, index + 1)
    else:
        match = _BATCH_RANGE.fullmatch(raw)
        inclusive = False
        if match is None:
            match = _BATCH_INCLUSIVE.fullmatch(raw)
            inclusive = match is not None
        if match is None:
            raise ValueError("batch selector must be all, N, N:M, or N-M")
        start = int(match.group("start"))
        end = int(match.group("end"))
        if inclusive:
            end += 1
        if start >= end:
            raise ValueError("batch selector range must have start < end")
        if end > total_batches:
            raise ValueError(f"batch selector ends at {end}, but only {total_batches} batches exist")
        indexes = range(start, end)
    return tuple(indexes)


def _record_key(bank: str, record_index: int) -> tuple[str, int]:
    return bank, record_index


def _record_reference(
    bank: str,
    record_index: int,
    record: Mapping[str, Any] | None,
    *,
    file_sha256: str | None,
    fingerprint: str | None,
) -> dict[str, Any]:
    reference: dict[str, Any] = {
        "bank": bank,
        "record_index": record_index,
        "record_number": record_index + 1,
    }
    if isinstance(record, Mapping) and isinstance(record.get("id"), str) and record["id"].strip():
        reference["id"] = record["id"]
    if fingerprint:
        reference["content_fingerprint"] = fingerprint
    reference["source_file_sha256"] = file_sha256
    return reference


def _load_records(path: Path) -> list[Any]:
    raw_bytes = path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8-sig"))
    records = payload.get("questions") if isinstance(payload, Mapping) and "questions" in payload else payload
    if not isinstance(records, list):
        return []
    return records


def _fingerprint(record: Any) -> str | None:
    if not isinstance(record, Mapping):
        return None
    normalized: Mapping[str, Any] | None = None
    try:
        normalized = normalize_question(dict(record))
    except (TypeError, ValueError):
        normalized = None
    try:
        return content_fingerprint(record, normalized)
    except (TypeError, ValueError):
        return None


def _finding_map(audit: Mapping[str, Any]) -> dict[tuple[str, int], list[dict[str, Any]]]:
    findings: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    for issue in audit.get("issue_examples", []):
        if not isinstance(issue, Mapping) or "record_index" not in issue:
            continue
        try:
            key = _record_key(str(issue["bank"]), int(issue["record_index"]))
        except (KeyError, TypeError, ValueError):
            continue
        finding = {"code": str(issue.get("code", "unknown"))}
        if issue.get("message"):
            finding["message"] = str(issue["message"])
        if isinstance(issue.get("fields"), list):
            finding["fields"] = sorted(str(field) for field in issue["fields"])
        findings[key].append(finding)
    for values in findings.values():
        values.sort(key=lambda item: (item["code"], item.get("message", ""), tuple(item.get("fields", []))))
    return findings


def _sorted_occurrences(group: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows = [dict(row) for row in group.get("occurrences", []) if isinstance(row, Mapping)]
    return sorted(rows, key=lambda row: (str(row.get("bank", "")), int(row.get("record_index", -1))))


def _groups_by_record(
    groups: Sequence[Mapping[str, Any]],
) -> dict[tuple[str, int], list[tuple[int, Mapping[str, Any]]]]:
    """Index duplicate groups once so decision projection stays linear."""

    index: dict[tuple[str, int], list[tuple[int, Mapping[str, Any]]]] = defaultdict(list)
    for group_index, group in enumerate(groups):
        for occurrence in group.get("occurrences", []):
            if not isinstance(occurrence, Mapping):
                continue
            try:
                key = _record_key(str(occurrence["bank"]), int(occurrence["record_index"]))
            except (KeyError, TypeError, ValueError):
                continue
            index[key].append((group_index, group))
    return index


def _choose_keeper(
    occurrences: Sequence[Mapping[str, Any]],
    finding_map: Mapping[tuple[str, int], Sequence[Mapping[str, Any]]],
) -> tuple[str, int] | None:
    """Choose the first clean occurrence, with source order as the tie-breaker."""

    candidates: list[tuple[str, int]] = []
    for occurrence in occurrences:
        try:
            key = _record_key(str(occurrence["bank"]), int(occurrence["record_index"]))
        except (KeyError, TypeError, ValueError):
            continue
        if not finding_map.get(key):
            candidates.append(key)
    return min(candidates) if candidates else None


def _decision_projection(
    *,
    key: tuple[str, int],
    findings: Sequence[Mapping[str, Any]],
    id_groups: Sequence[tuple[int, Mapping[str, Any]]],
    fingerprint_groups: Sequence[tuple[int, Mapping[str, Any]]],
    id_keeper: Mapping[tuple[str, int], tuple[str, int] | None],
    fingerprint_keeper: Mapping[tuple[str, int], tuple[str, int] | None],
    conflicting_id_groups: set[int],
) -> tuple[str, list[str], list[str]]:
    finding_codes = sorted({str(finding.get("code", "unknown")) for finding in findings})
    reasons = [f"audit_finding:{code}" for code in finding_codes]
    categories: set[str] = set()
    for code in finding_codes:
        if code == "invalid_schema":
            categories.add("schema_failure")
        elif code == "missing_required_metadata":
            categories.add("missing_provenance")
        elif code.startswith("hidden_test_") or code == "sql_schema_missing":
            categories.add("hidden_test_contract_failure")
        else:
            categories.add("audit_finding")

    decision = "KEEP"
    if findings:
        decision = "QUARANTINE"

    for group_index, group in id_groups:
        occurrences = _sorted_occurrences(group)
        occurrence_keys = {
            _record_key(str(row.get("bank")), int(row.get("record_index", -1)))
            for row in occurrences
        }
        if key not in occurrence_keys:
            continue
        if group_index in conflicting_id_groups:
            decision = "QUARANTINE"
            reasons.append("duplicate_stable_id_conflict")
            categories.add("stable_id_duplicate")
        elif id_keeper.get(key) != key:
            decision = "QUARANTINE"
            reasons.append("duplicate_stable_id_noncanonical")
            categories.add("stable_id_duplicate")
        else:
            categories.add("stable_id_duplicate")

    for _group_index, group in fingerprint_groups:
        occurrences = _sorted_occurrences(group)
        occurrence_keys = {
            _record_key(str(row.get("bank")), int(row.get("record_index", -1)))
            for row in occurrences
        }
        if key not in occurrence_keys:
            continue
        if fingerprint_keeper.get(key) != key:
            decision = "QUARANTINE"
            reasons.append("duplicate_content_noncanonical")
        categories.add("content_duplicate")

    return decision, sorted(set(reasons)), sorted(categories)


def _source_file_rows(audit: Mapping[str, Any]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    rows: list[dict[str, Any]] = []
    hashes: dict[str, str] = {}
    for bank in audit.get("banks", []):
        if not isinstance(bank, Mapping):
            continue
        path = str(bank.get("path", ""))
        row = {
            "path": path,
            "owner": bank.get("owner"),
            "declared_trust": bank.get("declared_trust"),
            "release_candidate": bool(bank.get("release_candidate", False)),
            "exists": bool(bank.get("exists", False)),
            "records": int(bank.get("records", 0)),
            "file_size_bytes": bank.get("file_size_bytes"),
            "sha256": bank.get("file_sha256"),
            "file_sha256": bank.get("file_sha256"),
        }
        rows.append(row)
        if row["sha256"]:
            hashes[path] = str(row["sha256"])
    rows.sort(key=lambda row: row["path"])
    return rows, dict(sorted(hashes.items()))


def build_reconciliation_manifest(
    bank_paths: Iterable[str | Path] | None = None,
    *,
    backend_root: str | Path | None = None,
    batch_size: int = DEFAULT_BATCH_SIZE,
    batch_selector: str | None = ALL_BATCHES,
    include_offline_artifacts: bool = False,
    inventory_mode: bool = False,
) -> dict[str, Any]:
    """Build a versioned reconciliation manifest without mutating any source.

    The audit runs twice only when needed: a zero-example pass obtains the
    complete finding count, then a second pass retains every bounded issue
    reference so each record decision can be traced to the audit.  The second
    pass remains read-only and does not copy question payloads into the output.

    ``inventory_mode`` is an explicit, separate source-discovery mode.  It
    scans only conservative candidates under ``app/data`` and ``app/content``
    and returns hashes/counts with a quarantine decision for every source; it
    does not run the serving-bank audit or alter the canonical registry.
    """

    if inventory_mode:
        if bank_paths is not None:
            raise ValueError("inventory mode cannot be combined with explicit bank paths")
        return build_inventory_manifest(backend_root=backend_root)

    if not isinstance(bank_paths, type(None)):
        bank_paths = tuple(bank_paths)
    root = Path(backend_root).resolve() if backend_root is not None else _default_backend_root()

    first_audit = audit_question_banks(
        bank_paths,
        backend_root=root,
        batch_size=batch_size,
        include_offline_artifacts=include_offline_artifacts,
        max_examples=0,
    )
    issue_total = sum(int(value) for value in first_audit.get("issue_counts", {}).values())
    audit = first_audit
    if issue_total:
        audit = audit_question_banks(
            bank_paths,
            backend_root=root,
            batch_size=batch_size,
            include_offline_artifacts=include_offline_artifacts,
            max_examples=issue_total,
        )
    if len(audit.get("issue_examples", [])) != issue_total:
        raise RuntimeError("question-bank audit findings could not be fully materialized")

    source_files, file_hashes = _source_file_rows(audit)
    bank_info = {str(row["path"]): row for row in source_files}
    finding_map = _finding_map(audit)
    id_groups = [dict(group) for group in audit.get("duplicate_id_groups", [])]
    fingerprint_groups = [dict(group) for group in audit.get("duplicate_content_fingerprint_groups", [])]
    id_groups_by_record = _groups_by_record(id_groups)
    fingerprint_groups_by_record = _groups_by_record(fingerprint_groups)
    fingerprints: dict[tuple[str, int], str | None] = {}
    records: list[dict[str, Any]] = []
    raw_record_by_key: dict[tuple[str, int], Mapping[str, Any] | None] = {}
    bank_batches: dict[str, int] = {}

    # Work in the same stable bank order emitted by the audit.  ``iter_batches``
    # enforces the 500--1,000 operational bound for every source file.
    for bank in sorted(source_files, key=lambda row: str(row["path"])):
        path_string = str(bank["path"])
        if not bank.get("exists") or not bank.get("sha256"):
            continue
        path, _ = _resolve_path(path_string, root)
        try:
            raw_records = _load_records(path)
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
            continue
        processed_batches = 0
        for batch in iter_batches(raw_records, batch_size):
            processed_batches += 1
            start = (processed_batches - 1) * batch_size
            for offset, record in enumerate(batch):
                index = start + offset
                key = _record_key(path_string, index)
                fp = _fingerprint(record)
                fingerprints[key] = fp
                raw_record_by_key[key] = record if isinstance(record, Mapping) else None
                records.append({"key": key, "fingerprint": fp})
        bank_batches[path_string] = processed_batches

    records.sort(key=lambda row: row["key"])
    id_keeper: dict[tuple[str, int], tuple[str, int] | None] = {}
    conflicting_id_groups: set[int] = set()
    for group_index, group in enumerate(id_groups):
        occurrences = _sorted_occurrences(group)
        values = {fingerprints.get(_record_key(str(row["bank"]), int(row["record_index"]))) for row in occurrences}
        values.discard(None)
        if len(values) > 1:
            conflicting_id_groups.add(group_index)
            keeper = None
        else:
            keeper = _choose_keeper(occurrences, finding_map)
        for occurrence in occurrences:
            id_keeper[_record_key(str(occurrence["bank"]), int(occurrence["record_index"]))] = keeper

    fingerprint_keeper: dict[tuple[str, int], tuple[str, int] | None] = {}
    for group in fingerprint_groups:
        occurrences = _sorted_occurrences(group)
        keeper = _choose_keeper(occurrences, finding_map)
        for occurrence in occurrences:
            fingerprint_keeper[_record_key(str(occurrence["bank"]), int(occurrence["record_index"]))] = keeper

    decisions: dict[tuple[str, int], dict[str, Any]] = {}
    decision_counts = {"KEEP": 0, "QUARANTINE": 0}
    category_counts: dict[str, int] = defaultdict(int)
    reason_counts: dict[str, int] = defaultdict(int)
    for row in records:
        key = row["key"]
        findings = finding_map.get(key, [])
        decision, reasons, categories = _decision_projection(
            key=key,
            findings=findings,
            id_groups=id_groups_by_record.get(key, ()),
            fingerprint_groups=fingerprint_groups_by_record.get(key, ()),
            id_keeper=id_keeper,
            fingerprint_keeper=fingerprint_keeper,
            conflicting_id_groups=conflicting_id_groups,
        )
        decision_counts[decision] += 1
        for category in categories:
            category_counts[category] += 1
        for reason in reasons:
            reason_counts[reason] += 1
        decisions[key] = {
            "decision": decision,
            "reasons": reasons,
            "finding_categories": categories,
            "findings": findings,
        }

    total_records = len(records)
    total_batches = (total_records + batch_size - 1) // batch_size if total_records else 0
    selected_batches = parse_batch_selector(batch_selector, total_batches)
    selected_set = set(selected_batches)
    selected_records: list[dict[str, Any]] = []
    for global_index, row in enumerate(records):
        if global_index // batch_size not in selected_set:
            continue
        key = row["key"]
        path_string, record_index = key
        file_sha256 = str(bank_info[path_string].get("sha256")) if path_string in bank_info else None
        reference = _record_reference(
            path_string,
            record_index,
            raw_record_by_key.get(key),
            file_sha256=file_sha256,
            fingerprint=fingerprints.get(key),
        )
        decision = decisions[key]
        selected_records.append(
            {
                "reference": reference,
                "decision": decision["decision"],
                "decision_scope": "source_record_only",
                "reasons": decision["reasons"],
                "finding_categories": decision["finding_categories"],
                "findings": decision["findings"],
                "rollback_reference": {
                    "bank": path_string,
                    "source_file_sha256": file_sha256,
                    "record_index": record_index,
                    "record_number": record_index + 1,
                    "identity": reference.get("id"),
                    "content_fingerprint": fingerprints.get(key),
                },
            }
        )

    def group_projection(groups: Sequence[Mapping[str, Any]], kind: str) -> list[dict[str, Any]]:
        output: list[dict[str, Any]] = []
        for group_index, group in enumerate(groups):
            occurrences = _sorted_occurrences(group)
            occurrence_keys = [
                _record_key(str(row.get("bank")), int(row.get("record_index", -1))) for row in occurrences
            ]
            keeper = (
                id_keeper.get(occurrence_keys[0]) if kind == "stable_id" and occurrence_keys else
                fingerprint_keeper.get(occurrence_keys[0]) if occurrence_keys else None
            )
            conflicting = kind == "stable_id" and group_index in conflicting_id_groups
            output.append(
                {
                    "key": group.get("key"),
                    "kind": kind,
                    "keeper": {
                        "bank": keeper[0],
                        "record_index": keeper[1],
                        "record_number": keeper[1] + 1,
                        "source_file_sha256": bank_info.get(keeper[0], {}).get("sha256"),
                    } if keeper is not None else None,
                    "conflicting_content": conflicting,
                    "occurrences": [
                        {
                            "bank": occurrence.get("bank"),
                            "record_index": occurrence.get("record_index"),
                            "record_number": occurrence.get("record_number"),
                            "id": occurrence.get("id"),
                            "source_file_sha256": bank_info.get(str(occurrence.get("bank")), {}).get("sha256"),
                            "decision": decisions.get(
                                _record_key(str(occurrence.get("bank")), int(occurrence.get("record_index", -1))),
                                {"decision": "QUARANTINE"},
                            )["decision"],
                        }
                        for occurrence in occurrences
                    ],
                    "resolution": "QUARANTINE_GROUP" if conflicting else "KEEP_ONE_SOURCE_REFERENCE",
                }
            )
        return output

    stable_id_groups = group_projection(id_groups, "stable_id")
    content_groups = group_projection(fingerprint_groups, "content_fingerprint")
    audit_summary = dict(audit.get("summary", {}))
    summary = {
        "audit_total_records": int(audit_summary.get("total_records", 0)),
        "manifest_total_records": total_records,
        "selected_records": len(selected_records),
        "selected_batches": len(selected_batches),
        "total_batches": total_batches,
        "batches_processed": sum(bank_batches.values()),
        "decision_counts": decision_counts,
        "finding_category_counts": dict(sorted(category_counts.items())),
        "reason_counts": dict(sorted(reason_counts.items())),
        "schema_failure_records": int(audit_summary.get("invalid_schema_records", 0)),
        "missing_provenance_records": int(audit_summary.get("records_missing_required_metadata", 0)),
        "hidden_test_contract_failures": int(audit_summary.get("hidden_test_contract_violations", 0)),
        "stable_id_duplicate_groups": len(stable_id_groups),
        "content_duplicate_groups": len(content_groups),
        "audit_issue_counts": dict(audit.get("issue_counts", {})),
    }

    return {
        "manifest_version": MANIFEST_VERSION,
        "policy_version": POLICY_VERSION,
        "deterministic": True,
        "read_only": True,
        "database_accessed": False,
        "content_mutated": False,
        "promotion_performed": False,
        "question_payloads_included": False,
        "scope": {
            "backend_root": root.as_posix(),
            "batch_size": batch_size,
            "batch_selector": ALL_BATCHES if batch_selector is None else str(batch_selector),
            "selected_batch_indexes": list(selected_batches),
            "source": "question_governance.BANK_OWNERSHIP" if bank_paths is None else "explicit bank_paths",
            "offline_artifacts_included": bool(include_offline_artifacts and bank_paths is None),
            "global_batch_order": "sorted bank path, then source record index",
        },
        "summary": summary,
        "audit": {
            "report_version": audit.get("report_version"),
            "summary": audit_summary,
            "issue_counts": dict(audit.get("issue_counts", {})),
            "schema_error_counts": dict(audit.get("schema_error_counts", {})),
        },
        "source_files": source_files,
        "file_hashes": file_hashes,
        "stable_id_duplicate_groups": stable_id_groups,
        "content_duplicate_groups": content_groups,
        "records": selected_records,
        "rollback": {
            "reference_type": "source_file_sha256_plus_json_array_record_index",
            "source_files": [
                {"path": row["path"], "sha256": row["sha256"], "records": row["records"]}
                for row in source_files
            ],
            "safe_to_restore": True,
            "restore_instruction": "Restore the exact source file hash and locate the record by record_index; this manifest contains no replacement payload.",
        },
        "decision_policy": {
            "keep": "retain exact source record as a review candidate only; never a serving or promotion decision",
            "quarantine": "exclude from reconciliation acceptance until the cited audit findings or duplicate conflict are independently reviewed",
            "duplicate_keeper": "first source-order occurrence without audit findings",
            "duplicate_conflict": "all occurrences quarantine when one stable ID maps to different content fingerprints",
            "missing_provenance": "any missing required metadata is a quarantine finding, including source_url and company evidence",
            "no_automatic_promotion": True,
        },
    }


# A concise alias for callers that use the audit vocabulary.
reconcile_question_banks = build_reconciliation_manifest


__all__ = [
    "ALL_BATCHES",
    "INVENTORY_MODE",
    "MANIFEST_VERSION",
    "POLICY_VERSION",
    "build_inventory_manifest",
    "build_reconciliation_manifest",
    "discover_question_sources",
    "parse_batch_selector",
    "reconcile_question_banks",
]
