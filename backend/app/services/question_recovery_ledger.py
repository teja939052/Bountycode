"""Deterministic, read-only per-record recovery ledger.

The ledger is a safe projection over the existing filesystem inventory and
reconciliation systems.  It records enough stable evidence for a reviewer to
locate a source record and decide what to inspect later, but never copies the
record payload into the ledger.  In particular, it never writes source files,
question content, release metadata, or database rows.
"""

from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from app.services.question_bank_audit import (
    DEFAULT_BATCH_SIZE,
    iter_batches,
    content_fingerprint,
)
from app.services.question_bank_reconcile import (
    ALL_BATCHES,
    _question_shape,
    discover_question_sources,
    parse_batch_selector,
)
from app.services.question_release import normalize_question


LEDGER_VERSION = "question-recovery-ledger.v1"
POLICY_VERSION = "question-recovery-ledger-policy.v1"
PUBLICATION_DECISION = "QUARANTINE"

# These are presence-only signals.  Their values are never projected into the
# ledger; the names describe the educational contract without exposing a
# prompt, answer, or grading case.
_EDUCATIONAL_FIELDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("prompt_present", ("question", "prompt", "text", "question_text")),
    ("type_present", ("type", "question_type")),
    ("topic_present", ("topic",)),
    ("difficulty_present", ("difficulty",)),
    ("options_present", ("options",)),
    ("grading_key_present", ("correct_answer", "correct_index", "answer")),
    ("explanation_present", ("explanation",)),
    ("solution_present", ("solution",)),
    ("hints_present", ("hints",)),
    ("examples_present", ("examples",)),
    ("constraints_present", ("constraints",)),
    ("learning_objective_present", ("learning_objective", "objective")),
    ("transfer_present", ("transfer", "transfer_task", "transfer_prompt")),
    (
        "visible_grading_contract_present",
        ("test_cases", "testcases", "visible_test_cases", "expected_output"),
    ),
    (
        "hidden_grading_contract_present",
        ("hidden_test_cases", "hidden_testcases", "hidden_tests"),
    ),
    ("rubric_present", ("rubric",)),
    ("sql_schema_present", ("sql_schema",)),
    ("follow_up_present", ("follow_up", "followups", "follow_ups")),
)

_COMPANY_FIELDS = ("companies", "company", "company_tags")
_SKILL_FIELDS = ("canonical_skill_id", "skill_id", "skill_ids", "skills", "skill")
_CONCEPT_FIELDS = ("concept_ids", "concept_id", "concepts", "concept")
_PATTERN_FIELDS = ("visualization_pattern", "patterns", "pattern")


def _default_backend_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _validate_window(*, offset: int, limit: int | None) -> None:
    if type(offset) is not int or offset < 0:
        raise ValueError("offset must be a non-negative integer")
    if limit is not None and (type(limit) is not int or limit < 0):
        raise ValueError("limit must be a non-negative integer")


def _resolve_source_path(raw_path: str | Path, backend_root: Path) -> Path:
    raw = Path(raw_path)
    resolved = (backend_root / raw).resolve() if not raw.is_absolute() else raw.resolve()
    root = backend_root.resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f"source path escapes backend root: {raw_path}")
    return resolved


def _load_records(path: Path) -> list[Any]:
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    records = payload.get("questions") if isinstance(payload, Mapping) and "questions" in payload else payload
    return records if isinstance(records, list) else []


def _present(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, set, dict)):
        return bool(value)
    return True


def _present_any(record: Mapping[str, Any], aliases: Sequence[str]) -> bool:
    return any(alias in record and _present(record.get(alias)) for alias in aliases)


def _string_values(record: Mapping[str, Any], fields: Sequence[str]) -> tuple[list[str], list[str]]:
    """Return explicit string tags and their source field names only."""

    values: list[str] = []
    source_fields: list[str] = []
    for field in fields:
        if field not in record or not _present(record.get(field)):
            continue
        source_fields.append(field)
        value = record.get(field)
        candidates = value if isinstance(value, (list, tuple, set)) else (value,)
        for candidate in candidates:
            if isinstance(candidate, str) and candidate.strip():
                values.append(candidate.strip())
    unique_values = sorted(set(values), key=lambda item: (item.casefold(), item))
    return unique_values, sorted(set(source_fields))


def _explicit_fields(record: Mapping[str, Any], fields: Sequence[str]) -> dict[str, Any]:
    values, source_fields = _string_values(record, fields)
    return {"values": values, "source_fields": source_fields}


def _educational_contract_flags(record: Mapping[str, Any]) -> dict[str, bool]:
    return {
        name: _present_any(record, aliases)
        for name, aliases in _EDUCATIONAL_FIELDS
    }


def _normalization(record: Any) -> dict[str, str | None]:
    if not isinstance(record, Mapping):
        return {
            "result": "ERROR",
            "error": f"TypeError: record must be an object, got {type(record).__name__}",
        }
    try:
        # The normalized object is deliberately discarded.  It is a validation
        # result, not ledger output.
        normalize_question(dict(record))
    except (TypeError, ValueError) as exc:
        return {"result": "ERROR", "error": f"{type(exc).__name__}: {exc}"}
    return {"result": "NORMALIZED", "error": None}


def _record_map(
    source_rows: Sequence[Mapping[str, Any]],
    *,
    backend_root: Path,
    batch_size: int,
) -> dict[tuple[str, int], Any]:
    """Load source records in bounded batches, keyed by stable source row."""

    result: dict[tuple[str, int], Any] = {}
    for source in sorted(source_rows, key=lambda row: str(row.get("path", ""))):
        source_path = str(source["path"])
        records = _load_records(_resolve_source_path(source_path, backend_root))
        for batch_index, batch in enumerate(iter_batches(records, batch_size)):
            start = batch_index * batch_size
            for offset, record in enumerate(batch):
                # Inventory sources may contain a mixture of question rows and
                # adjacent metadata. Keep only the same conservative shape the
                # inventory classified as recoverable, while preserving the
                # original source row for rollback/reference.
                if _question_shape(record) is None:
                    continue
                result[(source_path, start + offset)] = record
    return result


def _duplicate_index(groups: Iterable[Mapping[str, Any]]) -> dict[tuple[str, int], dict[str, Any]]:
    index: dict[tuple[str, int], dict[str, Any]] = {}
    for group in groups:
        occurrences = [
            occurrence
            for occurrence in group.get("occurrences", [])
            if isinstance(occurrence, Mapping)
        ]
        keeper = group.get("keeper")
        keeper_key = (
            str(keeper.get("bank")), int(keeper.get("record_index"))
            if isinstance(keeper, Mapping) and keeper.get("record_index") is not None
            else None
        ) if isinstance(keeper, Mapping) else None
        for occurrence in occurrences:
            try:
                key = (str(occurrence["bank"]), int(occurrence["record_index"]))
            except (KeyError, TypeError, ValueError):
                continue
            index[key] = {
                "in_duplicate_group": True,
                "group_size": len(occurrences),
                "conflicting_content": bool(group.get("conflicting_content", False)),
                "is_keeper": keeper_key == key if keeper_key is not None else False,
            }
    return index


def _duplicate_status(
    *,
    key: tuple[str, int],
    stable_id_groups: Mapping[tuple[str, int], Mapping[str, Any]],
    fingerprint_groups: Mapping[tuple[str, int], Mapping[str, Any]],
    reconciliation_decision: str,
) -> dict[str, Any]:
    stable = stable_id_groups.get(key, {
        "in_duplicate_group": False,
        "group_size": 1,
        "conflicting_content": False,
        "is_keeper": True,
    })
    fingerprint = fingerprint_groups.get(key, {
        "in_duplicate_group": False,
        "group_size": 1,
        "conflicting_content": False,
        "is_keeper": True,
    })
    return {
        "stable_id": dict(stable),
        "content_fingerprint": dict(fingerprint),
        # This is only a source-order recovery candidate.  It is never a
        # publication decision; every ledger row remains QUARANTINE.
        "canonical_candidate": reconciliation_decision == "KEEP",
    }


def _local_duplicate_indexes(
    raw_records: Mapping[tuple[str, int], Any],
    normalization: Mapping[tuple[str, int], Mapping[str, Any]],
) -> tuple[
    dict[tuple[str, int], dict[str, Any]],
    dict[tuple[str, int], dict[str, Any]],
    dict[tuple[str, int], str | None],
    int,
    int,
]:
    """Build duplicate groups in one pass without materializing audit issues.

    The full audit remains the authority for governed reconciliation. This
    recovery ledger needs only source-order duplicate evidence, so it avoids
    re-running the expensive issue-example projection for all 85k records.
    """

    id_groups: defaultdict[str, list[tuple[str, int]]] = defaultdict(list)
    fingerprint_groups: defaultdict[str, list[tuple[str, int]]] = defaultdict(list)
    fingerprints: dict[tuple[str, int], str | None] = {}
    for key in sorted(raw_records):
        record = raw_records[key]
        if isinstance(record, Mapping):
            raw_id = record.get("id")
            if isinstance(raw_id, str) and raw_id.strip():
                id_groups[raw_id.strip()].append(key)
            try:
                normalized = normalize_question(dict(record))
            except (TypeError, ValueError):
                normalized = None
            try:
                fingerprint = content_fingerprint(record, normalized)
            except (TypeError, ValueError):
                fingerprint = None
            fingerprints[key] = fingerprint
            if fingerprint:
                fingerprint_groups[fingerprint].append(key)
        else:
            fingerprints[key] = None

    def project(groups: Mapping[str, Sequence[tuple[str, int]]], *, conflict_by_id: bool = False) -> tuple[dict[tuple[str, int], dict[str, Any]], int]:
        output: dict[tuple[str, int], dict[str, Any]] = {}
        group_count = 0
        for members in groups.values():
            if len(members) < 2:
                continue
            group_count += 1
            conflict = conflict_by_id and len({fingerprints.get(member) for member in members}) > 1
            keeper = None if conflict else next(
                (member for member in members if normalization.get(member, {}).get("result") == "NORMALIZED"),
                None,
            )
            for member in members:
                output[member] = {
                    "in_duplicate_group": True,
                    "group_size": len(members),
                    "conflicting_content": conflict,
                    "is_keeper": keeper == member,
                }
        return output, group_count

    stable_index, stable_count = project(id_groups, conflict_by_id=True)
    fingerprint_index, fingerprint_count = project(fingerprint_groups)
    return stable_index, fingerprint_index, fingerprints, stable_count, fingerprint_count


def _ledger_record(
    *,
    reconciled: Mapping[str, Any],
    raw_record: Any,
    source_sha256: str | None,
    stable_id_groups: Mapping[tuple[str, int], Mapping[str, Any]],
    fingerprint_groups: Mapping[tuple[str, int], Mapping[str, Any]],
) -> dict[str, Any]:
    reference = reconciled.get("reference", {})
    source_path = str(reference.get("bank", ""))
    source_row = int(reference.get("record_index", 0))
    key = (source_path, source_row)
    mapping = raw_record if isinstance(raw_record, Mapping) else {}
    fingerprint = reference.get("content_fingerprint")
    if fingerprint is None and isinstance(raw_record, Mapping):
        try:
            normalized = normalize_question(dict(raw_record))
        except (TypeError, ValueError):
            normalized = None
        try:
            fingerprint = content_fingerprint(raw_record, normalized)
        except (TypeError, ValueError):
            fingerprint = None

    company_values, company_fields = _string_values(mapping, _COMPANY_FIELDS)
    return {
        "source_path": source_path,
        "source_row": source_row,
        "source_row_number": source_row + 1,
        "source_sha256": source_sha256,
        **({"stable_id": reference["id"]} if reference.get("id") is not None else {}),
        "content_fingerprint": fingerprint,
        "normalization": _normalization(raw_record),
        "duplicate_status": _duplicate_status(
            key=key,
            stable_id_groups=stable_id_groups,
            fingerprint_groups=fingerprint_groups,
            reconciliation_decision=str(reconciled.get("decision", "QUARANTINE")),
        ),
        "explicit_company_tags": {
            "values": company_values,
            "source_fields": company_fields,
            "relation": "unverified",
        },
        "explicit_taxonomy": {
            "skills": _explicit_fields(mapping, _SKILL_FIELDS),
            "concepts": _explicit_fields(mapping, _CONCEPT_FIELDS),
            "patterns": _explicit_fields(mapping, _PATTERN_FIELDS),
        },
        "educational_contract_flags": _educational_contract_flags(mapping),
        "publication_decision": PUBLICATION_DECISION,
    }


def build_recovery_ledger(
    *,
    backend_root: str | Path | None = None,
    batch_size: int = DEFAULT_BATCH_SIZE,
    batch_selector: str | None = ALL_BATCHES,
    offset: int = 0,
    limit: int | None = None,
) -> dict[str, Any]:
    """Build a machine-readable, per-record recovery ledger.

    Source discovery is delegated to ``question_bank_reconcile`` inventory.
    Normalization and source-order duplicate keepers are then computed in one
    local pass so selecting a 500-record batch does not materialize every audit
    issue example. ``offset`` and ``limit`` apply after the optional global
    batch selector, while all source processing remains bounded by
    ``batch_size``.
    """

    _validate_window(offset=offset, limit=limit)
    root = Path(backend_root).resolve() if backend_root is not None else _default_backend_root()
    inventory = discover_question_sources(backend_root=root)
    source_rows = [row for row in inventory.get("sources", []) if isinstance(row, Mapping)]
    source_rows.sort(key=lambda row: str(row.get("path", "")))
    source_hashes = {
        str(row["path"]): str(row["sha256"])
        for row in source_rows
        if row.get("sha256")
    }

    raw_records = _record_map(source_rows, backend_root=root, batch_size=batch_size)
    normalization: dict[tuple[str, int], dict[str, Any]] = {
        key: _normalization(record) for key, record in raw_records.items()
    }
    stable_id_groups, fingerprint_groups, fingerprints, stable_group_count, fingerprint_group_count = _local_duplicate_indexes(raw_records, normalization)
    ordered_keys = sorted(raw_records)
    total_batches = (len(ordered_keys) + batch_size - 1) // batch_size if ordered_keys else 0
    selected_batch_indexes = parse_batch_selector(batch_selector, total_batches)
    selected_set = set(selected_batch_indexes)
    selected_keys = [
        key for index, key in enumerate(ordered_keys)
        if index // batch_size in selected_set
    ]
    window = selected_keys[offset:] if limit is None else selected_keys[offset : offset + limit]
    records: list[dict[str, Any]] = []
    normalization_counts: defaultdict[str, int] = defaultdict(int)
    candidate_count = 0
    for key in window:
        raw_record = raw_records.get(key)
        normalized_result = normalization.get(key, {}).get("result")
        duplicate = _duplicate_status(
            key=key,
            stable_id_groups=stable_id_groups,
            fingerprint_groups=fingerprint_groups,
            reconciliation_decision=("KEEP" if normalized_result == "NORMALIZED" and (
                stable_id_groups.get(key, {}).get("is_keeper", True)
                and fingerprint_groups.get(key, {}).get("is_keeper", True)
            ) else "QUARANTINE"),
        )
        reference: dict[str, Any] = {"bank": key[0], "record_index": key[1]}
        if isinstance(raw_record, Mapping) and isinstance(raw_record.get("id"), str) and raw_record["id"].strip():
            reference["id"] = raw_record["id"]
        reference["content_fingerprint"] = fingerprints.get(key)
        reconciled = {"reference": reference, "decision": "KEEP" if duplicate["canonical_candidate"] else "QUARANTINE"}
        row = _ledger_record(
            reconciled=reconciled,
            raw_record=raw_record,
            source_sha256=source_hashes.get(key[0]),
            stable_id_groups=stable_id_groups,
            fingerprint_groups=fingerprint_groups,
        )
        records.append(row)
        normalization_counts[str(row["normalization"]["result"])] += 1
        if row["duplicate_status"]["canonical_candidate"]:
            candidate_count += 1

    return {
        "ledger_version": LEDGER_VERSION,
        "policy_version": POLICY_VERSION,
        "deterministic": True,
        "read_only": True,
        "database_accessed": False,
        "content_mutated": False,
        "payloads_included": False,
        "scope": {
            "backend_root": root.as_posix(),
            "source": "question_bank_reconcile.inventory + local deterministic recovery pass",
            "batch_size": batch_size,
            "batch_selector": ALL_BATCHES if batch_selector is None else str(batch_selector),
            "selected_batch_indexes": list(selected_batch_indexes),
            "offset": offset,
            "limit": limit,
            "global_batch_order": "sorted source path, then source row",
        },
        "summary": {
            "source_files": len(source_rows),
            "total_records": len(ordered_keys),
            "selected_records_before_window": len(selected_keys),
            "ledger_records": len(records),
            "batches_processed": total_batches,
            "normalization_results": dict(sorted(normalization_counts.items())),
            "canonical_candidate_records": candidate_count,
            "stable_id_duplicate_groups": stable_group_count,
            "content_duplicate_groups": fingerprint_group_count,
            "publication_decision_counts": {PUBLICATION_DECISION: len(records)},
        },
        "source_files": [
            {
                "path": str(row["path"]),
                "sha256": str(row["sha256"]),
                "record_count": int(row.get("records", 0)),
            }
            for row in source_rows
        ],
        "records": records,
        "decision_policy": {
            "publication_decision": PUBLICATION_DECISION,
            "canonical_candidate_meaning": "source-order recovery candidate only; not trusted or publishable",
            "company_relation_meaning": "explicit source tag only; relation is unverified",
            "payload_policy": "never emit prompts, answers, grading cases, solutions, or provenance claims",
        },
    }


# Short aliases keep the service discoverable without introducing another
# implementation or another source inventory.
build_question_recovery_ledger = build_recovery_ledger
create_recovery_ledger = build_recovery_ledger


__all__ = [
    "LEDGER_VERSION",
    "POLICY_VERSION",
    "PUBLICATION_DECISION",
    "build_question_recovery_ledger",
    "build_recovery_ledger",
    "create_recovery_ledger",
]
