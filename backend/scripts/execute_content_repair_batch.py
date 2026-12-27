"""Execute a bounded, read-only candidate repair batch.

This script consumes the deterministic queue produced by
``build_content_repair_queue.py``. It may create an in-memory normalized copy
only when the source row contains an explicit mechanical-normalization
authorization. It never edits a source bank, writes question content to a
database, changes trust/serving state, or promotes a candidate.

The report contains stable record keys and metadata only. It deliberately does
not contain question text, answers, options, test cases, or explanations.

Usage from ``backend``::

    python scripts/execute_content_repair_batch.py --limit 2000 \
        --output app/data/quality_reports/content_repair_batch_2000.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from copy import deepcopy
from pathlib import Path
from typing import Any, Mapping, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.services.question_release import digest, normalize_question  # noqa: E402

from build_content_repair_queue import (  # noqa: E402
    _load_items,
    build_queue,
)


BATCH_SCHEMA_VERSION = 1
DEFAULT_LIMIT = 2_000
MAX_LIMIT = 2_000
EVIDENCE_FIELD = "mechanical_normalization_evidence"
ALLOWED_EVIDENCE_FIELDS = frozenset(
    {
        "question",
        "prompt",
        "text",
        "topic",
        "difficulty",
        "companies",
        "company",
        "company_tags",
        "options",
    }
)


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _batch_fingerprint(rows: Sequence[Mapping[str, Any]]) -> str:
    record_keys = [str(row["record_key"]) for row in rows]
    return _sha256(json.dumps(record_keys, separators=(",", ":"), ensure_ascii=True))


def _source_items(backend_root: Path, source: str, cache: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    if source not in cache:
        items, parse_error = _load_items(backend_root / source)
        if parse_error:
            raise ValueError("SOURCE_FILE_PARSE_ERROR")
        cache[source] = items
    return cache[source]


def _source_row(
    backend_root: Path,
    row: Mapping[str, Any],
    cache: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:
    items = _source_items(backend_root, str(row["source"]), cache)
    row_number = int(row["row_number"])
    if row_number < 1 or row_number > len(items):
        raise ValueError("SOURCE_ROW_NOT_FOUND")
    item = items[row_number - 1]
    if not isinstance(item, dict):
        raise ValueError("SOURCE_ROW_NOT_OBJECT")
    if digest(item) != row.get("source_content_hash"):
        raise ValueError("SOURCE_CONTENT_HASH_CHANGED")
    return item


def _duplicate_record_keys(rows: Sequence[Mapping[str, Any]]) -> set[str]:
    """Return non-canonical duplicate rows in deterministic queue order.

    A row is retained as the canonical representative for each duplicate
    identity/prompt group. A row belonging to a group already represented by a
    previous row is counted once even when it duplicates on both keys.
    """
    seen_identity: set[str] = set()
    seen_prompt: set[str] = set()
    deduplicated: set[str] = set()
    for row in rows:
        record_key = str(row["record_key"])
        identity = row.get("identity_group") or {}
        prompt = row.get("prompt_group") or {}
        identity_key = identity.get("key") if identity.get("member_count", 0) > 1 else None
        prompt_key = prompt.get("key") if prompt.get("member_count", 0) > 1 else None
        already_seen = bool(
            (identity_key and identity_key in seen_identity)
            or (prompt_key and prompt_key in seen_prompt)
        )
        if already_seen:
            deduplicated.add(record_key)
        if identity_key:
            seen_identity.add(identity_key)
        if prompt_key:
            seen_prompt.add(prompt_key)
    return deduplicated


def _explicit_evidence(raw: Mapping[str, Any]) -> tuple[list[str] | None, str | None]:
    """Read the narrowly defined authorization for mechanical normalization.

    Provenance, trust labels, review labels and source URLs are not
    authorization. The marker must explicitly identify the evidence reference,
    set ``mechanical_safe`` to true, and enumerate only allowed fields.
    """
    marker = raw.get(EVIDENCE_FIELD)
    if marker is None:
        return None, "MISSING_EXPLICIT_MECHANICAL_EVIDENCE"
    if not isinstance(marker, dict):
        return None, "INVALID_EXPLICIT_MECHANICAL_EVIDENCE"
    if marker.get("mechanical_safe") is not True:
        return None, "MECHANICAL_SAFETY_NOT_EXPLICIT"
    if not isinstance(marker.get("evidence_ref"), str) or not marker["evidence_ref"].strip():
        return None, "MISSING_MECHANICAL_EVIDENCE_REFERENCE"
    fields = marker.get("fields")
    if not isinstance(fields, list) or not fields or any(not isinstance(field, str) for field in fields):
        return None, "MISSING_MECHANICAL_EVIDENCE_FIELDS"
    normalized_fields = sorted(set(fields))
    if len(normalized_fields) != len(fields) or not set(normalized_fields) <= ALLOWED_EVIDENCE_FIELDS:
        return None, "UNSUPPORTED_MECHANICAL_EVIDENCE_FIELDS"
    return normalized_fields, None


def _strip_string(value: Any) -> tuple[Any, bool]:
    if not isinstance(value, str):
        return value, False
    normalized = value.strip()
    return normalized, normalized != value


def _apply_mechanical_normalization(raw: Mapping[str, Any], fields: Sequence[str]) -> tuple[dict[str, Any], bool]:
    """Apply only lossless whitespace/list-shape normalization.

    No answer key, solution, test case, option order, or semantic value is
    inferred or generated. The caller must validate the returned copy.
    """
    candidate = deepcopy(dict(raw))
    changed = False
    for field in fields:
        if field in {"question", "prompt", "text", "topic", "difficulty"}:
            value, field_changed = _strip_string(candidate.get(field))
            candidate[field] = value
            changed |= field_changed
        elif field in {"companies", "company", "company_tags"}:
            value = candidate.get(field)
            if isinstance(value, str):
                normalized = value.strip()
                if normalized != value:
                    candidate[field] = normalized
                    changed = True
        elif field == "options" and isinstance(candidate.get(field), list):
            options = candidate[field]
            normalized_options = []
            field_changed = False
            for option in options:
                if isinstance(option, str):
                    normalized, option_changed = _strip_string(option)
                    normalized_options.append(normalized)
                    field_changed |= option_changed
                else:
                    normalized_options.append(option)
            if field_changed:
                candidate[field] = normalized_options
                changed = True
    return candidate, changed


def _passes_schema_validation(raw: Mapping[str, Any]) -> bool:
    """Check the canonical schema without changing or releasing the source row."""
    try:
        normalize_question(dict(raw))
    except (TypeError, ValueError):
        return False
    return True


def execute_batch(
    backend_root: str | Path,
    *,
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
) -> dict[str, Any]:
    """Execute a bounded queue batch without mutating content or trust state."""
    if limit < 1 or limit > MAX_LIMIT:
        raise ValueError(f"limit must be between 1 and {MAX_LIMIT}")
    if offset < 0:
        raise ValueError("offset must be non-negative")

    root = Path(backend_root).resolve()
    queue_report = build_queue(root)
    all_rows = queue_report["queue"]
    batch_rows = all_rows[offset: offset + limit]
    # Deduplicate using full queue order, so offset batches do not reset groups.
    deduplicated_keys = _duplicate_record_keys(all_rows)
    source_cache: dict[str, list[dict[str, Any]]] = {}
    outcomes: list[dict[str, Any]] = []
    counts = Counter()
    reason_counts = Counter()
    action_counts = Counter()
    source_counts = Counter()

    for row in batch_rows:
        record_key = str(row["record_key"])
        source = str(row["source"])
        source_counts[source] += 1
        counts["processed"] += 1
        outcome: str
        reason: str
        action: str
        validated = False
        mechanically_repaired = False

        if record_key in deduplicated_keys:
            outcome = "DEDUPLICATED_CANDIDATE"
            reason = "DUPLICATE_GROUP_NON_CANONICAL"
            action = "resolve_duplicate_identity_or_prompt"
            counts["deduplicated_candidates"] += 1
        else:
            try:
                raw = _source_row(root, row, source_cache)
            except ValueError as exc:
                outcome = "REJECTED"
                reason = str(exc)
                action = "QUARANTINE_SOURCE_ROW"
                counts["rejected"] += 1
            else:
                fields, evidence_error = _explicit_evidence(raw)
                if evidence_error:
                    if _passes_schema_validation(raw):
                        validated = True
                        counts["validated"] += 1
                        outcome = "QUARANTINED"
                        reason = evidence_error
                        action = "human_review_source_evidence"
                    else:
                        outcome = "REJECTED"
                        reason = "SCHEMA_VALIDATION_FAILED_WITHOUT_EXPLICIT_MECHANICAL_EVIDENCE"
                        action = "repair_schema_contract"
                        counts["rejected"] += 1
                else:
                    candidate, changed = _apply_mechanical_normalization(raw, fields or [])
                    try:
                        normalize_question(candidate)
                    except (TypeError, ValueError):
                        outcome = "REJECTED"
                        reason = "SCHEMA_VALIDATION_FAILED_AFTER_MECHANICAL_NORMALIZATION"
                        action = "repair_schema_contract"
                        counts["rejected"] += 1
                    else:
                        validated = True
                        mechanically_repaired = changed
                        counts["validated"] += 1
                        if changed:
                            counts["mechanically_repaired"] += 1
                        outcome = "VALIDATED_BUT_QUARANTINED"
                        reason = "NO_AUTO_PROMOTION"
                        action = "verify_postgres_release_metadata_and_exact_hash"

        counts["still_quarantined"] += 1
        reason_counts[reason] += 1
        action_counts[action] += 1
        outcomes.append(
            {
                "record_key": record_key,
                "source": source,
                "row_number": row["row_number"],
                "issue_codes": row["issue_codes"],
                "outcome": outcome,
                "reason_code": reason,
                "review_action": action,
                "validated": validated,
                "mechanically_repaired": mechanically_repaired,
                "trust_gate_decision": "BLOCKED_NO_PROMOTION_OR_PUBLICATION",
            }
        )

    counts.setdefault("mechanically_repaired", 0)
    counts.setdefault("deduplicated_candidates", 0)
    counts.setdefault("validated", 0)
    counts.setdefault("rejected", 0)
    counts.setdefault("still_quarantined", 0)
    return {
        "batch_schema_version": BATCH_SCHEMA_VERSION,
        "authority": "read-only candidate repair evidence; no source, database, trust, or serving mutation",
        "source_registry": "app.services.question_governance.BANK_OWNERSHIP",
        "selection": {
            "queue_schema_version": queue_report["queue_schema_version"],
            "queue_records_available": len(all_rows),
            "offset": offset,
            "requested_limit": limit,
            "selected_records": len(batch_rows),
            "batch_fingerprint": _batch_fingerprint(batch_rows),
        },
        "mechanical_normalization_contract": {
            "evidence_field": EVIDENCE_FIELD,
            "required_marker": {
                "mechanical_safe": True,
                "evidence_ref": "non-empty source evidence reference",
                "fields": "non-empty list restricted to the documented allowlist",
            },
            "allowed_fields": sorted(ALLOWED_EVIDENCE_FIELDS),
            "operations": ["trim_explicit_string_fields", "trim_explicit_string_company_tag", "trim_explicit_string_options"],
            "semantic_inference": False,
            "answer_generation": False,
        },
        "validation_scope": "canonical normalize_question only; validation never changes trust or serving state",
        "summary": {
            **dict(sorted(counts.items())),
            "reason_counts": dict(sorted(reason_counts.items())),
            "action_counts": dict(sorted(action_counts.items())),
            "source_counts": dict(sorted(source_counts.items())),
        },
        "records": outcomes,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--output", type=Path, help="write the text-free JSON report to this path")
    args = parser.parse_args(argv)
    report = execute_batch(Path(__file__).resolve().parents[1], limit=args.limit, offset=args.offset)
    payload = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
