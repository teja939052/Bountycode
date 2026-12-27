"""Read-only P0-D inventory for question-bank and lesson-package audits.

This module deliberately does not read PostgreSQL, change trust state, or
promote content.  It reports source-file evidence separately from the live
release authority, which remains ``question_store`` + PostgreSQL metadata.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

from app.services.question_governance import BANK_OWNERSHIP
from app.services.question_release import normalize_question


_REVIEWED_SOURCE_STATES = {"TRUSTED", "HUMAN_REVIEWED", "REVIEWED", "VERIFIED"}
_SPACE = re.compile(r"\s+")


def _items_from_payload(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        for key in ("questions", "items"):
            value = payload.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]
    return []


def _prompt_key(item: dict[str, Any]) -> str | None:
    prompt = item.get("question") or item.get("prompt") or item.get("text")
    if not isinstance(prompt, str) or not prompt.strip():
        return None
    return _SPACE.sub(" ", prompt).strip().casefold()


def _has_value(item: dict[str, Any], field: str) -> bool:
    """Check literal canonical metadata, with only documented safe aliases."""
    if field == "company":
        value = item.get("company", item.get("companies"))
    elif field == "section":
        # ``stage`` is not a section.  Do not silently turn it into one.
        value = item.get("section")
    else:
        value = item.get(field)
    if isinstance(value, list):
        return bool(value) and all(isinstance(entry, str) and entry.strip() for entry in value)
    return isinstance(value, str) and bool(value.strip())


def required_metadata(item: dict[str, Any]) -> tuple[str, ...]:
    """Return the locked-schema fields required for this item's type."""
    required = ["source_url", "company", "section", "topic", "difficulty"]
    kind = str(item.get("type") or item.get("question_type") or "").casefold()
    if kind == "coding":
        required.append("expected_output")
    return tuple(required)


def _stdio_cases_compatible(cases: Any) -> bool:
    """Mirror the existing submission case transport, not educational correctness."""
    return isinstance(cases, list) and all(
        isinstance(case, dict)
        and isinstance(case.get("input"), str)
        and isinstance(case.get("expected", case.get("expected_output")), str)
        for case in cases
    )


def audit_questions(items: Iterable[dict[str, Any]], *, source: str = "source") -> dict[str, Any]:
    """Return deterministic, non-mutating quality counts for a bank payload."""
    rows = list(items)
    ids: dict[str, list[int]] = defaultdict(list)
    prompts: dict[str, list[int]] = defaultdict(list)
    rejected: list[dict[str, Any]] = []
    missing_fields: Counter[str] = Counter()
    source_states: Counter[str] = Counter()
    coding_contract: Counter[str] = Counter()

    for index, item in enumerate(rows):
        question_id = item.get("id")
        if isinstance(question_id, str) and question_id:
            ids[question_id].append(index)
        prompt_key = _prompt_key(item)
        if prompt_key:
            prompts[prompt_key].append(index)

        state = str(item.get("trust_status") or "MISSING").upper()
        source_states[state] += 1
        for field in required_metadata(item):
            if not _has_value(item, field):
                missing_fields[field] += 1
        try:
            normalized = normalize_question(item)
        except (TypeError, ValueError) as exc:
            rejected.append({"index": index, "id": question_id, "reason": str(exc)})
        else:
            if normalized["format"] == "code":
                coding_contract["schema_valid_code"] += 1
                hidden = item.get("hidden_test_cases") or item.get("hidden_testcases")
                visible = item.get("visible_test_cases") or []
                hidden_compatible = _stdio_cases_compatible(hidden)
                if not hidden_compatible:
                    coding_contract["hidden_stdio_incompatible"] += 1
                if not _stdio_cases_compatible(visible):
                    coding_contract["visible_stdio_incompatible"] += 1
                if hidden_compatible and _stdio_cases_compatible(visible):
                    coding_contract["stdio_case_transport_compatible"] += 1
                if item.get("visible_testcases") and not item.get("visible_test_cases"):
                    coding_contract["legacy_visible_alias_not_used_by_submission"] += 1

    duplicate_id_groups = {key: value for key, value in ids.items() if len(value) > 1}
    duplicate_prompt_groups = {key: value for key, value in prompts.items() if len(value) > 1}
    unapproved = sum(count for state, count in source_states.items() if state not in _REVIEWED_SOURCE_STATES)
    return {
        "source": source,
        "total": len(rows),
        "schema_rejected": len(rejected),
        "rejected_by_reason": dict(sorted(Counter(item["reason"] for item in rejected).items())),
        "rejected_examples": rejected[:10],
        "duplicate_id_groups": len(duplicate_id_groups),
        "duplicate_id_rows": sum(len(value) for value in duplicate_id_groups.values()),
        "duplicate_prompt_groups": len(duplicate_prompt_groups),
        "duplicate_prompt_rows": sum(len(value) for value in duplicate_prompt_groups.values()),
        "missing_metadata": dict(sorted(missing_fields.items())),
        "source_trust_states": dict(sorted(source_states.items())),
        "source_marked_unapproved": unapproved,
        "coding_submission_case_contract": dict(sorted(coding_contract.items())),
    }


def audit_bank_file(path: str | Path) -> dict[str, Any]:
    """Audit one registered JSON bank without changing or caching its content."""
    file_path = Path(path)
    try:
        payload = json.loads(file_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return {
            "source": str(file_path),
            "total": 0,
            "parse_error": str(exc),
            "schema_rejected": 0,
            "rejected_by_reason": {},
            "rejected_examples": [],
            "duplicate_id_groups": 0,
            "duplicate_id_rows": 0,
            "duplicate_prompt_groups": 0,
            "duplicate_prompt_rows": 0,
            "missing_metadata": {},
            "source_trust_states": {},
            "source_marked_unapproved": 0,
            "coding_submission_case_contract": {},
        }
    items = _items_from_payload(payload)
    return audit_questions(items, source=str(file_path))


def audit_registered_banks(backend_root: str | Path) -> dict[str, Any]:
    """Audit every declared bank and expose cross-bank duplicate counts."""
    root = Path(backend_root).resolve()
    reports = []
    all_ids: dict[str, set[str]] = defaultdict(set)
    all_prompts: dict[str, set[str]] = defaultdict(set)
    for row in BANK_OWNERSHIP:
        path = root / row["bank"]
        report = audit_bank_file(path)
        report["owner"] = row["owner"]
        report["declared_trust"] = row["trust"]
        reports.append(report)
        if report.get("parse_error"):
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            continue
        for item in _items_from_payload(payload):
            if isinstance(item.get("id"), str):
                all_ids[item["id"]].add(str(path))
            prompt_key = _prompt_key(item)
            if prompt_key:
                all_prompts[prompt_key].add(str(path))

    cross_ids = {key: value for key, value in all_ids.items() if len(value) > 1}
    cross_prompts = {key: value for key, value in all_prompts.items() if len(value) > 1}
    return {
        "authority": "source-file inventory only; live publication requires PostgreSQL TRUSTED + PUBLISHED metadata and exact hash",
        "banks": reports,
        "cross_bank_duplicate_id_groups": len(cross_ids),
        "cross_bank_duplicate_prompt_groups": len(cross_prompts),
        "bank_count": len(reports),
    }
