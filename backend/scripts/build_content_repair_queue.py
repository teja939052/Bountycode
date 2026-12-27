"""Build a deterministic, read-only repair queue from registered source banks.

This is an operator review artifact, not a promotion or quarantine mutator.
It reads the JSON files declared by ``BANK_OWNERSHIP`` and emits machine-
readable metadata about each source row without copying question text, answer
keys, test cases, or explanations into the report.

Usage from ``backend``::

    python scripts/build_content_repair_queue.py
    python scripts/build_content_repair_queue.py --output /path/to/queue.json

The optional output path is for the report only. This script never writes a
question bank, PostgreSQL, MongoDB, trust status, or serving status.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.content_audit import (  # noqa: E402
    _has_value,
    _items_from_payload,
    _prompt_key,
    required_metadata,
)
from app.services.question_governance import BANK_OWNERSHIP  # noqa: E402
from app.services.question_release import normalize_question  # noqa: E402


QUEUE_SCHEMA_VERSION = 1
REVIEWED_SOURCE_STATES = {"TRUSTED", "HUMAN_REVIEWED", "REVIEWED", "VERIFIED"}
BLOCKING_ISSUES = {
    "DUPLICATE_ID",
    "DUPLICATE_PROMPT",
    "MISSING_METADATA",
    "SCHEMA_REJECTED",
}
ACTION_ORDER = {
    "QUARANTINE_SOURCE_FILE": 0,
    "QUARANTINE_FOR_REPAIR": 1,
    "QUARANTINE_FOR_REVIEW": 2,
    "VERIFY_POSTGRES_RELEASE_GATE": 3,
}


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _canonical_json(value: Mapping[str, Any]) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def _relative_source(path: Path, backend_root: Path) -> str:
    """Return a stable repository-relative source path."""
    return path.resolve().relative_to(backend_root.resolve()).as_posix()


def _identity_group_id(item: Mapping[str, Any]) -> tuple[str, str]:
    raw_id = item.get("id")
    if isinstance(raw_id, str) and raw_id.strip():
        return "id", f"identity:{_sha256(raw_id.strip())[:24]}"
    return "content", f"identity:{_sha256(_canonical_json(item))[:24]}"


def _prompt_group_id(item: Mapping[str, Any]) -> str | None:
    prompt = _prompt_key(dict(item))
    if prompt is None:
        return None
    return f"prompt:{_sha256(prompt)[:24]}"


def _record_key(source: str, item: Mapping[str, Any]) -> str:
    """Identify a source row without exposing its question content."""
    identity_kind, identity_group = _identity_group_id(item)
    content_hash = _sha256(_canonical_json(item))[:24]
    return f"{source}|{identity_kind}:{identity_group.removeprefix('identity:')}|content:{content_hash}"


def _schema_rejection(item: Mapping[str, Any]) -> str | None:
    try:
        normalize_question(dict(item))
    except (TypeError, ValueError) as exc:
        return str(exc)
    return None


def _missing_metadata(item: Mapping[str, Any]) -> list[str]:
    return [field for field in required_metadata(dict(item)) if not _has_value(dict(item), field)]


def _action_for(*, issues: set[str], source_state: str, parse_error: bool = False) -> str:
    if parse_error:
        return "QUARANTINE_SOURCE_FILE"
    if issues & BLOCKING_ISSUES:
        return "QUARANTINE_FOR_REPAIR"
    if source_state not in REVIEWED_SOURCE_STATES:
        return "QUARANTINE_FOR_REVIEW"
    # Source labels never authorize release. A clean source row still needs
    # the canonical PostgreSQL trust/serving/hash gate.
    return "VERIFY_POSTGRES_RELEASE_GATE"


def _actions_for(*, issues: set[str], source_state: str) -> list[str]:
    actions: list[str] = []
    if "DUPLICATE_ID" in issues:
        actions.append("resolve_duplicate_identity")
    if "DUPLICATE_PROMPT" in issues:
        actions.append("resolve_duplicate_prompt")
    if "SCHEMA_REJECTED" in issues:
        actions.append("repair_schema_contract")
    if "MISSING_METADATA" in issues:
        actions.append("complete_required_metadata")
    if source_state not in REVIEWED_SOURCE_STATES:
        actions.append("human_review_trust_state")
    actions.append("verify_postgres_release_metadata_and_exact_hash")
    return actions


def _load_items(path: Path) -> tuple[list[dict[str, Any]], str | None]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return [], str(exc)
    return _items_from_payload(payload), None


def _group_members(
    rows: Sequence[dict[str, Any]],
    *,
    key_fn,
) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        key = key_fn(row)
        if key:
            groups[key].append(row["record_key"])
    return {key: sorted(values) for key, values in groups.items() if len(values) > 1}


def _bank_rows(backend_root: Path, registry: Iterable[Mapping[str, str]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    rows: list[dict[str, Any]] = []
    bank_reports: list[dict[str, Any]] = []
    for entry in registry:
        relative_path = str(entry["bank"])
        path = backend_root / relative_path
        source = _relative_source(path, backend_root)
        items, parse_error = _load_items(path)
        if parse_error:
            bank_reports.append({
                "source": source,
                "owner": entry.get("owner"),
                "declared_trust": entry.get("trust"),
                "total": 0,
                "parse_error": parse_error,
            })
            continue
        source_key_counts: Counter[str] = Counter()
        for row_number, item in enumerate(items, start=1):
            identity_kind, identity_group = _identity_group_id(item)
            prompt_group = _prompt_group_id(item)
            source_state = str(item.get("trust_status") or "MISSING").upper()
            rejection = _schema_rejection(item)
            missing = _missing_metadata(item)
            record_key = _record_key(source, item)
            source_key_counts[record_key] += 1
            if source_key_counts[record_key] > 1:
                record_key += f"|occurrence:{source_key_counts[record_key]}"
            rows.append({
                "source": source,
                "owner": entry.get("owner"),
                "declared_trust": entry.get("trust"),
                "row_number": row_number,
                "id": item.get("id") if isinstance(item.get("id"), str) else None,
                "identity_kind": identity_kind,
                "identity_group": identity_group,
                "prompt_group": prompt_group,
                "record_key": record_key,
                "source_content_hash": _sha256(_canonical_json(item)),
                "trust_status": source_state,
                "type": item.get("type") or item.get("question_type"),
                "topic": item.get("topic"),
                "difficulty": item.get("difficulty"),
                "schema_rejection_reason": rejection,
                "missing_metadata": missing,
            })
        bank_reports.append({
            "source": source,
            "owner": entry.get("owner"),
            "declared_trust": entry.get("trust"),
            "total": len(items),
            "parse_error": None,
        })
    return rows, bank_reports


def _queue_row(row: Mapping[str, Any], identity_groups: Mapping[str, list[str]], prompt_groups: Mapping[str, list[str]]) -> dict[str, Any]:
    issues: set[str] = set()
    if row["schema_rejection_reason"]:
        issues.add("SCHEMA_REJECTED")
    if row["missing_metadata"]:
        issues.add("MISSING_METADATA")
    if row["identity_group"] in identity_groups:
        issues.add("DUPLICATE_ID" if row["identity_kind"] == "id" else "DUPLICATE_CONTENT_IDENTITY")
    if row["prompt_group"] and row["prompt_group"] in prompt_groups:
        issues.add("DUPLICATE_PROMPT")
    source_state = str(row["trust_status"])
    action = _action_for(issues=issues, source_state=source_state)
    return {
        "record_key": row["record_key"],
        "source_content_hash": row["source_content_hash"],
        "source": row["source"],
        "row_number": row["row_number"],
        "id": row["id"],
        "identity_group": {
            "key": row["identity_group"],
            "kind": row["identity_kind"],
            "member_count": len(identity_groups.get(row["identity_group"], [])),
        },
        "prompt_group": (
            {
                "key": row["prompt_group"],
                "member_count": len(prompt_groups.get(row["prompt_group"], [])),
            }
            if row["prompt_group"]
            else None
        ),
        "owner": row["owner"],
        "declared_trust": row["declared_trust"],
        "source_trust_status": source_state,
        "type": row["type"],
        "topic": row["topic"],
        "difficulty": row["difficulty"],
        "issue_codes": sorted(issues),
        "schema_rejection_reason": row["schema_rejection_reason"],
        "missing_metadata": row["missing_metadata"],
        "proposed_review_action": action,
        "proposed_review_actions": _actions_for(issues=issues, source_state=source_state),
        "trust_gate_decision": "BLOCKED_PENDING_POSTGRES_RELEASE_GATE",
    }


def build_queue(backend_root: str | Path, registry: Iterable[Mapping[str, str]] = BANK_OWNERSHIP) -> dict[str, Any]:
    """Build the full source-row queue without mutating any source or database."""
    root = Path(backend_root).resolve()
    rows, bank_reports = _bank_rows(root, registry)
    identity_groups = _group_members(rows, key_fn=lambda row: row["identity_group"])
    prompt_groups = _group_members(rows, key_fn=lambda row: row["prompt_group"])
    queue = [_queue_row(row, identity_groups, prompt_groups) for row in rows]
    queue.sort(key=lambda row: (
        ACTION_ORDER[row["proposed_review_action"]],
        row["source"],
        row["row_number"],
        row["record_key"],
    ))

    action_counts = Counter(row["proposed_review_action"] for row in queue)
    issue_counts = Counter(issue for row in queue for issue in row["issue_codes"])
    rejection_counts = Counter(row["schema_rejection_reason"] for row in queue if row["schema_rejection_reason"])
    missing_counts = Counter(field for row in queue for field in row["missing_metadata"])
    source_states = Counter(row["source_trust_status"] for row in queue)
    declared_trust = Counter(str(row["declared_trust"]) for row in queue)
    return {
        "queue_schema_version": QUEUE_SCHEMA_VERSION,
        "authority": "read-only source-file review artifact; it cannot promote, publish, quarantine, or write question content",
        "source_registry": "app.services.question_governance.BANK_OWNERSHIP",
        "trust_pipeline": {
            "states": ["UNVERIFIED", "AUTOMATED_CHECKED", "HUMAN_REVIEWED", "TRUSTED"],
            "release_requires": ["TRUSTED", "PUBLISHED", "exact_content_hash", "is_active"],
            "source_labels_authorize_release": False,
            "database_writes": False,
            "question_content_writes": False,
        },
        "summary": {
            "source_file_count": len(bank_reports),
            "records_seen": len(rows),
            "queue_records": len(queue),
            "parse_error_files": sum(1 for report in bank_reports if report.get("parse_error")),
            "action_counts": dict(sorted(action_counts.items())),
            "issue_counts": dict(sorted(issue_counts.items())),
            "schema_rejection_reasons": dict(sorted(rejection_counts.items())),
            "missing_metadata": dict(sorted(missing_counts.items())),
            "source_trust_states": dict(sorted(source_states.items())),
            "declared_bank_trust": dict(sorted(declared_trust.items())),
            "duplicate_identity_groups": len(identity_groups),
            "duplicate_identity_rows": sum(len(values) for values in identity_groups.values()),
            "duplicate_prompt_groups": len(prompt_groups),
            "duplicate_prompt_rows": sum(len(values) for values in prompt_groups.values()),
        },
        "banks": bank_reports,
        "queue": queue,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write the JSON report to this path")
    args = parser.parse_args(argv)
    report = build_queue(Path(__file__).resolve().parents[1])
    payload = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
