"""Deterministic, read-only inventory and audit for versioned question banks.

This module deliberately does not import ``question_store``.  The canonical
store imports the database models and is the runtime release boundary; an audit
of immutable source files must remain useful when that database is unavailable
and must never turn an inventory into a release or persistence operation.

The audit is intentionally stricter than a successful JSON parse:

* ``normalize_question`` is the schema authority for deterministic question
  formats;
* the locked question metadata contract is checked independently so gaps are
  visible even when the legacy normalizer accepts an alias;
* coding and SQL hidden-test contracts are checked with explicit error codes;
* duplicate detection is global across all selected banks; and
* every finding is evidence for reconciliation, never an automatic mutation.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping, Sequence

from app.services.question_governance import BANK_OWNERSHIP, OFFLINE_PIPELINE_ARTIFACTS
from app.services.question_release import digest, normalize_question


MIN_BATCH_SIZE = 500
MAX_BATCH_SIZE = 1_000
DEFAULT_BATCH_SIZE = MIN_BATCH_SIZE
DEFAULT_MAX_EXAMPLES = 100

# The source-of-truth schema uses these fields.  ``company`` also accepts the
# canonical normalizer's plural ``companies`` alias; no other provenance alias
# is silently accepted here.
REQUIRED_METADATA_FIELDS = ("source_url", "company", "section", "topic", "difficulty")

# These are content-bearing fields used for a fingerprint.  Identity,
# provenance, trust, vote and other operational fields are intentionally left
# out so the same question copied between banks is still detectable.
_CONTENT_FIELDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("question", ("question", "prompt", "text", "question_text")),
    ("type", ("type", "question_type")),
    ("options", ("options",)),
    ("correct_answer", ("correct_answer",)),
    ("correct_index", ("correct_index",)),
    ("explanation", ("explanation",)),
    ("solution", ("solution",)),
    ("constraints", ("constraints",)),
    ("examples", ("examples",)),
    ("hints", ("hints",)),
    ("test_cases", ("test_cases", "testcases", "visible_test_cases")),
    ("hidden_test_cases", ("hidden_test_cases", "hidden_testcases", "hidden_tests")),
    ("sql_schema", ("sql_schema",)),
    ("rubric", ("rubric",)),
    ("expected_output", ("expected_output",)),
    ("expected_behaviour", ("expected_behaviour",)),
    ("buggy_code", ("buggy_code",)),
    ("correct_code", ("correct_code",)),
)


@dataclass(frozen=True)
class BankSpec:
    """A governed or explicitly selected bank, without loading its content."""

    bank: str
    owner: str
    declared_trust: str
    release_candidate: bool = False


def _default_backend_root() -> Path:
    return Path(__file__).resolve().parents[2]


def governed_bank_specs(*, include_offline_artifacts: bool = False) -> tuple[BankSpec, ...]:
    """Return the canonical governance inventory in stable registry order.

    ``BANK_OWNERSHIP`` is the question-bank registry.  Offline pipeline
    artifacts are opt-in because that list contains reports and other evidence
    files as well as historical question payloads; treating every report as a
    question bank by default would hide the distinction the governance file
    makes.
    """

    rows: list[Mapping[str, Any]] = list(BANK_OWNERSHIP)
    if include_offline_artifacts:
        known = {row["bank"] for row in rows}
        rows.extend(
            {"bank": path, "owner": "offline_pipeline", "trust": "OFFLINE"}
            for path in OFFLINE_PIPELINE_ARTIFACTS
            if path not in known
        )
    return tuple(
        BankSpec(
            bank=str(row["bank"]),
            owner=str(row.get("owner") or "unknown"),
            declared_trust=str(row.get("trust") or "UNKNOWN"),
            release_candidate=str(row.get("release_candidate", "")).lower() == "yes",
        )
        for row in rows
    )


def _validate_batch_size(batch_size: int) -> int:
    if type(batch_size) is not int or not MIN_BATCH_SIZE <= batch_size <= MAX_BATCH_SIZE:
        raise ValueError(f"batch_size must be between {MIN_BATCH_SIZE} and {MAX_BATCH_SIZE}")
    return batch_size


def iter_batches(records: Sequence[Any], batch_size: int = DEFAULT_BATCH_SIZE) -> Iterator[Sequence[Any]]:
    """Yield bounded record batches; the audit never processes an unbounded batch."""

    _validate_batch_size(batch_size)
    for start in range(0, len(records), batch_size):
        yield records[start : start + batch_size]


def _present(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, set, dict)):
        return bool(value)
    return True


def _status_label(value: Any) -> str:
    if value is None:
        return "MISSING"
    if isinstance(value, str):
        return value.strip().upper() or "EMPTY"
    return f"INVALID_{type(value).__name__.upper()}"


def _json_canonical(value: Any) -> Any:
    """Return a JSON-compatible, recursively sorted value for hashing."""

    if isinstance(value, Mapping):
        return {str(key): _json_canonical(value[key]) for key in sorted(value, key=str)}
    if isinstance(value, (list, tuple)):
        return [_json_canonical(item) for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    raise TypeError(f"unsupported fingerprint value: {type(value).__name__}")


def _content_projection(record: Mapping[str, Any], normalized: Mapping[str, Any] | None = None) -> dict[str, Any]:
    source: Mapping[str, Any] = normalized or record
    projection: dict[str, Any] = {}
    for canonical, aliases in _CONTENT_FIELDS:
        value = None
        found = False
        for alias in aliases:
            if alias in source and source[alias] is not None:
                value = source[alias]
                found = True
                break
        if not found and normalized is not None:
            for alias in aliases:
                if alias in record and record[alias] is not None:
                    value = record[alias]
                    found = True
                    break
        if found:
            projection[canonical] = _json_canonical(value)
    return projection


def content_fingerprint(record: Mapping[str, Any], normalized: Mapping[str, Any] | None = None) -> str:
    """Hash content while ignoring record identity and operational metadata.

    The implementation uses the canonical release ``digest`` helper after
    normalizing aliases, so fingerprints are deterministic and include grading
    keys, explanations, solutions and hidden cases without exposing them in
    the report.
    """

    if not isinstance(record, Mapping):
        raise TypeError("content fingerprint requires an object record")
    return digest(_content_projection(record, normalized))


def _hidden_test_contract(record: Mapping[str, Any]) -> list[tuple[str, str]]:
    """Return explicit hidden-test violations for coding and SQL records."""

    kind = record.get("type") or record.get("question_type")
    if kind not in {"coding", "sql"}:
        return []

    violations: list[tuple[str, str]] = []
    primary = record.get("hidden_test_cases")
    legacy = record.get("hidden_testcases")
    if primary is not None and legacy is not None and primary != legacy:
        violations.append(("hidden_test_alias_conflict", "hidden_test_cases and hidden_testcases differ"))
    cases = primary if primary is not None else legacy
    if not cases:
        violations.append(("hidden_test_cases_missing", "coding/SQL records need non-empty hidden test cases"))
        cases = []
    elif not isinstance(cases, list):
        violations.append(("hidden_test_cases_not_list", "hidden test cases must be a list"))
        cases = []

    for offset, case in enumerate(cases):
        location = f"hidden case {offset}"
        if not isinstance(case, Mapping):
            violations.append(("hidden_test_case_not_object", f"{location} must be an object"))
            continue
        if "input" not in case:
            violations.append(("hidden_test_input_missing", f"{location} is missing input"))
        has_expected = "expected" in case
        has_expected_output = "expected_output" in case
        if not has_expected and not has_expected_output:
            violations.append(("hidden_test_expected_output_missing", f"{location} is missing expected output"))
        if has_expected and has_expected_output and case["expected"] != case["expected_output"]:
            violations.append(("hidden_test_expected_output_conflict", f"{location} has conflicting expected outputs"))

    if kind == "sql" and not _present(record.get("sql_schema")):
        violations.append(("sql_schema_missing", "SQL records need sql_schema for deterministic execution"))
    return violations


def _resolve_path(raw_path: str | Path, backend_root: Path) -> tuple[Path, str]:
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


def _explicit_specs(paths: Iterable[str | Path]) -> tuple[BankSpec, ...]:
    by_path = {spec.bank: spec for spec in governed_bank_specs(include_offline_artifacts=True)}
    result: list[BankSpec] = []
    for path in paths:
        key = str(path).replace("\\", "/")
        governed = by_path.get(key)
        result.append(governed or BankSpec(bank=key, owner="explicit", declared_trust="UNKNOWN"))
    return tuple(result)


def _record_ref(bank: str, index: int, record: Mapping[str, Any]) -> dict[str, Any]:
    ref: dict[str, Any] = {
        "bank": bank,
        "record_index": index,
        "record_number": index + 1,
    }
    if isinstance(record.get("id"), str) and record["id"].strip():
        ref["id"] = record["id"]
    return ref


def _sorted_counter(counter: Counter[str]) -> dict[str, int]:
    return {key: counter[key] for key in sorted(counter)}


def _duplicate_groups(index: Mapping[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    return [
        {"key": key, "occurrences": sorted(index[key], key=lambda ref: (ref["bank"], ref["record_index"]))}
        for key in sorted(index)
        if len(index[key]) > 1
    ]


def _duplicate_summary(groups: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    records = sum(len(group["occurrences"]) for group in groups)
    return {
        "groups": len(groups),
        "records": records,
        "extra_records": records - len(groups),
    }


def _reconciliation_plan(summary: Mapping[str, Any]) -> dict[str, Any]:
    duplicate_ids = summary["duplicate_ids"]
    duplicate_fingerprints = summary["duplicate_content_fingerprints"]
    return {
        "mode": "AUDIT_ONLY",
        "safe_next_steps": [
            {
                "order": 1,
                "action": "Freeze this inventory as evidence",
                "details": "Record the selected bank paths, file hashes, counts and finding codes before any content change.",
                "mutation": "none",
            },
            {
                "order": 2,
                "action": "Review schema and metadata findings",
                "details": "Repair source files through a reviewed change; retain the original files and add independent verification evidence.",
                "finding_counts": {
                    "invalid_schema_records": summary["invalid_schema_records"],
                    "records_missing_required_metadata": summary["records_missing_required_metadata"],
                    "hidden_test_contract_violations": summary["hidden_test_contract_violations"],
                },
                "mutation": "reviewed source-file change only",
            },
            {
                "order": 3,
                "action": "Resolve duplicate IDs and content fingerprints",
                "details": "Create an explicit keep/merge/quarantine mapping per group; do not delete a record based on this report alone.",
                "finding_counts": {
                    "duplicate_id_groups": duplicate_ids["groups"],
                    "duplicate_content_fingerprint_groups": duplicate_fingerprints["groups"],
                },
                "mutation": "human-approved mapping only",
            },
            {
                "order": 4,
                "action": "Independently verify hidden tests and grading keys",
                "details": "Run deterministic visible/hidden tests and human-review the explanation and provenance before a trust transition.",
                "mutation": "no automatic promotion",
            },
            {
                "order": 5,
                "action": "Reconcile release metadata after approval",
                "details": "Match stable IDs to the reviewed file hash and current release policy; this audit never writes question content or release rows.",
                "mutation": "separate operator action; not performed here",
            },
        ],
        "guardrails": [
            "Never auto-promote, delete, or rewrite a question from audit output.",
            "Never write question statements, answers, tests or other content to PostgreSQL or MongoDB.",
            "Only TRUSTED plus current release metadata can serve; source labels alone are not serving evidence.",
            "Quarantine uncertain records until provenance, correctness and ambiguity review are complete.",
        ],
    }


def audit_question_banks(
    bank_paths: Iterable[str | Path] | None = None,
    *,
    backend_root: str | Path | None = None,
    batch_size: int = DEFAULT_BATCH_SIZE,
    include_offline_artifacts: bool = False,
    max_examples: int = DEFAULT_MAX_EXAMPLES,
) -> dict[str, Any]:
    """Audit governed question banks without database or content mutations.

    ``batch_size`` is intentionally constrained to 500--1,000 records.  A
    report contains exact counters and bounded issue examples; hashes and
    stable record references make a later reconciliation reproducible without
    copying question payloads into the report.
    """

    _validate_batch_size(batch_size)
    if type(max_examples) is not int or max_examples < 0:
        raise ValueError("max_examples must be a non-negative integer")

    root = Path(backend_root).resolve() if backend_root is not None else _default_backend_root()
    specs = (
        _explicit_specs(bank_paths)
        if bank_paths is not None
        else governed_bank_specs(include_offline_artifacts=include_offline_artifacts)
    )

    id_index: dict[str, list[dict[str, Any]]] = defaultdict(list)
    fingerprint_index: dict[str, list[dict[str, Any]]] = defaultdict(list)
    global_issue_counts: Counter[str] = Counter()
    global_schema_errors: Counter[str] = Counter()
    global_metadata_fields: Counter[str] = Counter()
    trust_counts: Counter[str] = Counter()
    serving_counts: Counter[str] = Counter()
    declared_trust_counts: Counter[str] = Counter(spec.declared_trust for spec in specs)
    issue_examples: list[dict[str, Any]] = []
    bank_reports: list[dict[str, Any]] = []
    total_records = 0
    schema_valid_records = 0
    records_with_issues = 0
    records_missing_metadata = 0
    hidden_contract_violations = 0
    records_with_hidden_violations = 0
    source_release_eligible = 0
    missing_files = 0
    unreadable_files = 0
    batches_processed = 0

    def add_issue(
        bank_report: dict[str, Any],
        bank_issue_counts: Counter[str],
        code: str,
        message: str,
        *,
        index: int | None = None,
        record: Mapping[str, Any] | None = None,
        details: Mapping[str, Any] | None = None,
    ) -> None:
        nonlocal issue_examples
        global_issue_counts[code] += 1
        bank_issue_counts[code] += 1
        if index is None:
            ref: dict[str, Any] = {"bank": bank_report["path"]}
        else:
            ref = _record_ref(bank_report["path"], index, record or {})
        ref.update({"code": code, "message": message})
        if details:
            ref.update(details)
        if len(issue_examples) < max_examples:
            issue_examples.append(ref)

    for spec in specs:
        path, display_path = _resolve_path(spec.bank, root)
        bank_issue_counts: Counter[str] = Counter()
        bank_schema_errors: Counter[str] = Counter()
        bank_metadata_fields: Counter[str] = Counter()
        bank_trust_counts: Counter[str] = Counter()
        bank_serving_counts: Counter[str] = Counter()
        bank_report: dict[str, Any] = {
            "path": display_path,
            "owner": spec.owner,
            "declared_trust": spec.declared_trust,
            "release_candidate": spec.release_candidate,
            "exists": path.exists(),
            "records": 0,
            "schema_valid_records": 0,
            "records_with_issues": 0,
            "issue_counts": {},
            "schema_error_counts": {},
            "missing_metadata_field_counts": {},
            "trust_status_counts": {},
            "serving_status_counts": {},
            "batches_processed": 0,
        }
        if not path.exists():
            missing_files += 1
            add_issue(bank_report, bank_issue_counts, "bank_missing", "bank file does not exist")
            bank_report["issue_counts"] = _sorted_counter(bank_issue_counts)
            bank_reports.append(bank_report)
            continue

        try:
            raw_bytes = path.read_bytes()
            bank_report["file_size_bytes"] = len(raw_bytes)
            bank_report["file_sha256"] = hashlib.sha256(raw_bytes).hexdigest()
            payload = json.loads(raw_bytes.decode("utf-8-sig"))
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
            unreadable_files += 1
            add_issue(bank_report, bank_issue_counts, "bank_read_error", f"{type(exc).__name__}: {exc}")
            bank_report["issue_counts"] = _sorted_counter(bank_issue_counts)
            bank_reports.append(bank_report)
            continue

        if isinstance(payload, Mapping) and "questions" in payload:
            records = payload["questions"]
        else:
            records = payload
        if not isinstance(records, list):
            unreadable_files += 1
            add_issue(
                bank_report,
                bank_issue_counts,
                "invalid_bank_envelope",
                "bank must be a JSON list or an object with a questions list",
            )
            bank_report["issue_counts"] = _sorted_counter(bank_issue_counts)
            bank_reports.append(bank_report)
            continue

        bank_report["records"] = len(records)
        total_records += len(records)
        for batch in iter_batches(records, batch_size):
            batches_processed += 1
            bank_report["batches_processed"] += 1
            start = (bank_report["batches_processed"] - 1) * batch_size
            for offset, record in enumerate(batch):
                index = start + offset
                record_issue_codes: set[str] = set()
                normalized: Mapping[str, Any] | None = None
                if not isinstance(record, Mapping):
                    add_issue(
                        bank_report,
                        bank_issue_counts,
                        "invalid_schema",
                        f"record must be an object, got {type(record).__name__}",
                        index=index,
                        record={},
                    )
                    record_issue_codes.add("invalid_schema")
                else:
                    trust_label = _status_label(record.get("trust_status"))
                    serving_label = _status_label(record.get("serving_status"))
                    trust_counts[trust_label] += 1
                    serving_counts[serving_label] += 1
                    bank_trust_counts[trust_label] += 1
                    bank_serving_counts[serving_label] += 1
                    try:
                        normalized = normalize_question(dict(record))
                        schema_valid_records += 1
                        bank_report["schema_valid_records"] += 1
                    except (TypeError, ValueError) as exc:
                        message = f"{type(exc).__name__}: {exc}"
                        global_schema_errors[message] += 1
                        bank_schema_errors[message] += 1
                        add_issue(
                            bank_report,
                            bank_issue_counts,
                            "invalid_schema",
                            message,
                            index=index,
                            record=record,
                        )
                        record_issue_codes.add("invalid_schema")

                    missing: list[str] = []
                    company_present = _present(record.get("company")) or _present(record.get("companies"))
                    for field in REQUIRED_METADATA_FIELDS:
                        present = company_present if field == "company" else _present(record.get(field))
                        if not present:
                            missing.append(field)
                    kind = record.get("type") or record.get("question_type")
                    if kind == "coding" and not _present(record.get("expected_output")):
                        missing.append("expected_output")
                    if missing:
                        records_missing_metadata += 1
                        record_issue_codes.add("missing_required_metadata")
                        global_metadata_fields.update(missing)
                        bank_metadata_fields.update(missing)
                        add_issue(
                            bank_report,
                            bank_issue_counts,
                            "missing_required_metadata",
                            "required metadata is missing or empty",
                            index=index,
                            record=record,
                            details={"fields": sorted(missing)},
                        )

                    hidden_issues = _hidden_test_contract(record)
                    if hidden_issues:
                        records_with_hidden_violations += 1
                        for code, message in hidden_issues:
                            hidden_contract_violations += 1
                            record_issue_codes.add("hidden_test_contract")
                            add_issue(
                                bank_report,
                                bank_issue_counts,
                                code,
                                message,
                                index=index,
                                record=record,
                            )

                    if (
                        normalized is not None
                        and _status_label(record.get("trust_status")) == "TRUSTED"
                        and _status_label(record.get("serving_status")) == "PUBLISHED"
                        and record.get("is_active") is True
                    ):
                        source_release_eligible += 1

                    raw_id = record.get("id")
                    if isinstance(raw_id, str) and raw_id.strip():
                        id_index[raw_id].append(_record_ref(display_path, index, record))
                    try:
                        fingerprint = content_fingerprint(record, normalized)
                        fingerprint_index[fingerprint].append(_record_ref(display_path, index, record))
                    except (TypeError, ValueError) as exc:
                        record_issue_codes.add("fingerprint_error")
                        add_issue(
                            bank_report,
                            bank_issue_counts,
                            "fingerprint_error",
                            f"{type(exc).__name__}: {exc}",
                            index=index,
                            record=record,
                        )

                if record_issue_codes:
                    records_with_issues += 1
                    bank_report["records_with_issues"] += 1

        bank_report["issue_counts"] = _sorted_counter(bank_issue_counts)
        bank_report["schema_error_counts"] = _sorted_counter(bank_schema_errors)
        bank_report["missing_metadata_field_counts"] = _sorted_counter(bank_metadata_fields)
        bank_report["trust_status_counts"] = _sorted_counter(bank_trust_counts)
        bank_report["serving_status_counts"] = _sorted_counter(bank_serving_counts)
        bank_reports.append(bank_report)

    duplicate_id_groups = _duplicate_groups(id_index)
    duplicate_fingerprint_groups = _duplicate_groups(fingerprint_index)
    duplicate_ids = _duplicate_summary(duplicate_id_groups)
    duplicate_fingerprints = _duplicate_summary(duplicate_fingerprint_groups)
    summary: dict[str, Any] = {
        "bank_count": len(bank_reports),
        "files_missing": missing_files,
        "files_unreadable": unreadable_files,
        "total_records": total_records,
        "schema_valid_records": schema_valid_records,
        "invalid_schema_records": global_issue_counts["invalid_schema"],
        "records_with_issues": records_with_issues,
        "records_missing_required_metadata": records_missing_metadata,
        "missing_required_metadata_fields": _sorted_counter(global_metadata_fields),
        "hidden_test_contract_violations": hidden_contract_violations,
        "records_with_hidden_test_violations": records_with_hidden_violations,
        "duplicate_ids": duplicate_ids,
        "duplicate_content_fingerprints": duplicate_fingerprints,
        "trust_status_counts": _sorted_counter(trust_counts),
        "serving_status_counts": _sorted_counter(serving_counts),
        "declared_bank_trust_counts": _sorted_counter(declared_trust_counts),
        "source_release_label_eligible_records": source_release_eligible,
        "batches_processed": batches_processed,
    }
    report: dict[str, Any] = {
        "report_version": "question-bank-audit.v1",
        "deterministic": True,
        "database_accessed": False,
        "content_mutated": False,
        "scope": {
            "backend_root": root.as_posix(),
            "batch_size": batch_size,
            "max_examples": max_examples,
            "source": "question_governance.BANK_OWNERSHIP" if bank_paths is None else "explicit bank_paths",
            "offline_artifacts_included": bool(include_offline_artifacts and bank_paths is None),
        },
        "summary": summary,
        "banks": sorted(bank_reports, key=lambda bank: bank["path"]),
        "issue_counts": _sorted_counter(global_issue_counts),
        "schema_error_counts": _sorted_counter(global_schema_errors),
        "issue_examples": sorted(issue_examples, key=lambda issue: (issue["bank"], issue.get("record_index", -1), issue["code"])),
        "duplicate_id_groups": duplicate_id_groups,
        "duplicate_content_fingerprint_groups": duplicate_fingerprint_groups,
    }
    report["reconciliation_plan"] = _reconciliation_plan(summary)
    return report


# A short alias is convenient for operator scripts and keeps the public entry
# point easy to discover without adding another implementation.
run_audit = audit_question_banks


__all__ = [
    "BankSpec",
    "DEFAULT_BATCH_SIZE",
    "MAX_BATCH_SIZE",
    "MIN_BATCH_SIZE",
    "REQUIRED_METADATA_FIELDS",
    "audit_question_banks",
    "content_fingerprint",
    "governed_bank_specs",
    "iter_batches",
    "run_audit",
]
