"""Deterministic recovery projection for quarantined question candidates.

This service reads the filesystem inventory discovered by
``question_bank_reconcile`` and returns review candidates.  It does not write
content, use a database, execute candidate code, or change release metadata.
Every emitted payload is explicitly unverified and quarantined, even when its
schema is complete enough to pass deterministic checks.
"""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Mapping

from app.services.company_lens import FOUNDER_TARGET_COMPANY_IDS, company_id, relevance
from app.services.question_bank_audit import content_fingerprint, iter_batches
from app.services.question_bank_reconcile import discover_question_sources
from app.services.question_release import normalize_question
from app.services.question_visualization import VisualizationError, resolve_engine
from app.services.service_company_sprint import lesson_for_domain
from app.services.skill_taxonomy import (
    canonical_domain,
    canonical_skill_id,
    is_canonical,
    resolve_skill_to_category,
    resolve_skill_to_competency,
)


SERVICE_VERSION = "question-candidate-recovery.v1"
UNVERIFIED = "UNVERIFIED"
QUARANTINED = "QUARANTINED"
HUMAN_REVIEW_PENDING = "HUMAN_REVIEW_PENDING"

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
_PROMPT_ALIASES = ("prompt", "text", "question_text")
_CASE_ALIAS_GROUPS = (
    ("test_cases", ("testcases", "visible_test_cases")),
    ("hidden_test_cases", ("hidden_testcases", "hidden_tests")),
)
_HINT_ALIASES = ("hints", "progressive_hints", "hint_steps")
_ESTIMATED_TIME_ALIASES = (
    "estimated_time",
    "time_minutes",
    "duration_minutes",
    "duration_min",
    "est_minutes",
)
_SOURCE_CLAIM_FIELDS = (
    "source_url",
    "source",
    "sources",
    "provenance",
    "curated_source",
    "trust_status",
    "serving_status",
    "review_status",
    "trust_report",
    "verification_version",
    "quality_tier",
    "is_curated",
)
_REMOVED_CLAIM_FIELDS = {
    "source",
    "sources",
    "provenance",
    "curated_source",
    "trust_report",
    "verification_version",
    "quality_tier",
    "is_curated",
    "review_status",
    "release_status",
}
_LESSON_DOMAIN_BY_CANONICAL_DOMAIN = {
    "coding": "programming_fundamentals",
    "dsa": "arrays_hashing",
    "aptitude": "quantitative_aptitude",
    "reasoning": "logical_reasoning",
    "pseudocode": "programming_fundamentals",
    "verbal": "verbal_ability",
    "sql": "sql",
    "cs_fundamentals": "computer_science",
    "interview": "programming_fundamentals",
    "behavioral": "programming_fundamentals",
}
_SLUG_RE = re.compile(r"[^a-z0-9]+")

_ASSESSMENT_FAMILY_BY_QUESTION_TYPE = {
    "coding": "coding_hidden_tests",
    "sql": "sql_hidden_tests",
    "interview": "rubric_interview",
    "behavioral": "rubric_interview",
    "hr": "rubric_interview",
    "mcq": "deterministic_single_choice",
    "aptitude": "deterministic_single_choice",
    "logical": "deterministic_single_choice",
    "reasoning": "deterministic_single_choice",
    "verbal": "deterministic_single_choice",
    "pseudocode": "deterministic_single_choice",
}


def _default_backend_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _present(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, set, dict)):
        return bool(value)
    return True


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def assessment_family_for_question_type(question_type: Any) -> str:
    """Return the existing deterministic assessment-family policy.

    This classifies the assessment contract only.  It does not assert that a
    question has an independent assessment reference, correct answer, or
    publication approval.
    """

    kind = str(question_type or "").strip().lower()
    return _ASSESSMENT_FAMILY_BY_QUESTION_TYPE.get(kind, "manual_review")


def _slug(value: Any) -> str:
    text = str(value or "").strip().lower().replace("&", " and ")
    result = _SLUG_RE.sub("_", text).strip("_")
    return result or "unmapped"


def _json_equal(left: Any, right: Any) -> bool:
    try:
        return json.dumps(left, sort_keys=True, separators=(",", ":"), ensure_ascii=False) == json.dumps(
            right, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
    except (TypeError, ValueError):
        return left == right


def _payload_hash(value: Mapping[str, Any]) -> str:
    """Hash the complete candidate payload, including mechanical metadata fixes."""

    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    ).hexdigest()


def _alias_compare(field: str, value: Any) -> Any:
    if field == "companies":
        values = [value] if isinstance(value, str) else value if isinstance(value, list) else []
        normalized = []
        for item in values:
            if isinstance(item, str) and item.strip():
                normalized.append(company_id(item))
        return tuple(sorted(set(normalized)))
    if isinstance(value, str):
        return value.strip()
    return value


def _repair_case_aliases(
    raw: Mapping[str, Any],
    repaired: dict[str, Any],
    corrections: list[dict[str, str]],
    conflicts: list[str],
) -> None:
    """Collapse only equivalent visible/hidden case aliases.

    An empty alias carries no grading evidence and may be replaced by a
    populated sibling.  Two populated aliases are collapsed only when their
    JSON values are identical.  A disagreement is left untouched and marks the
    canonical field as conflicting so the candidate remains quarantined.
    """

    for canonical, aliases in _CASE_ALIAS_GROUPS:
        names = (canonical,) + aliases
        present = [(name, raw.get(name)) for name in names if name in raw]
        populated = [(name, value) for name, value in present if _present(value)]
        if not populated:
            continue

        baseline = populated[0][1]
        if any(not _json_equal(baseline, value) for _, value in populated[1:]):
            conflicts.append(canonical)
            continue

        if canonical not in raw or not _present(raw.get(canonical)):
            source_name, source_value = populated[0]
            repaired[canonical] = deepcopy(source_value)
            corrections.append({
                "field": canonical,
                "from": source_name,
                "reason": "equivalent_case_alias_copied",
            })

        # Keep exactly one canonical alias after equivalence has been proven.
        for alias in aliases:
            if alias in repaired:
                repaired.pop(alias, None)
                corrections.append({
                    "field": canonical,
                    "from": alias,
                    "reason": "equivalent_case_alias_collapsed",
                })


def _numeric_minutes(value: Any) -> int | None:
    """Return a valid integer minute value, never parsing prose or booleans."""

    if type(value) is int and 1 <= value <= 120:
        return value
    if type(value) is float and value.is_integer() and 1 <= int(value) <= 120:
        return int(value)
    return None


def _repair_estimated_minutes(
    raw: Mapping[str, Any],
    repaired: dict[str, Any],
    corrections: list[dict[str, str]],
    conflicts: list[str],
) -> None:
    """Copy a missing estimate only from an unambiguous numeric time field."""

    if _present(raw.get("estimated_minutes")):
        return

    sources = [(name, raw.get(name)) for name in _ESTIMATED_TIME_ALIASES if name in raw and _present(raw.get(name))]
    numeric = [(name, minutes) for name, value in sources if (minutes := _numeric_minutes(value)) is not None]
    if not numeric:
        return

    # A prose range or another non-numeric alias cannot be reconciled safely
    # with a numeric value.  Leave the record blocked instead of choosing one.
    if any(_numeric_minutes(value) is None for _, value in sources):
        conflicts.append("estimated_minutes")
        return
    if len({minutes for _, minutes in numeric}) != 1:
        conflicts.append("estimated_minutes")
        return

    source_name, minutes = numeric[0]
    repaired["estimated_minutes"] = minutes
    corrections.append({
        "field": "estimated_minutes",
        "from": source_name,
        "reason": "explicit_numeric_time_alias",
    })


def _hint_texts(value: Any) -> list[str] | None:
    """Extract existing hint text without resolving ambiguous shapes."""

    values = [value] if isinstance(value, str) else value if isinstance(value, list) else None
    if values is None:
        return None
    result: list[str] = []
    for item in values:
        if isinstance(item, str):
            text = item.strip()
        elif isinstance(item, Mapping):
            candidates = [item.get(key) for key in ("text", "hint", "content", "explanation") if _present(item.get(key))]
            if not candidates or any(str(candidate).strip() != str(candidates[0]).strip() for candidate in candidates[1:]):
                return None
            text = str(candidates[0]).strip()
        else:
            return None
        if not text:
            return None
        result.append(text)
    return result


def _hint_reveals_answer(hints: list[str], record: Mapping[str, Any]) -> bool:
    """Reject normalization when an existing hint directly states the answer."""

    answer_fragments: list[str] = []
    answer = record.get("correct_answer")
    if _text(answer):
        answer_fragments.append(str(answer).strip())
    index = record.get("correct_index")
    options = record.get("options")
    if type(index) is int and isinstance(options, list) and 0 <= index < len(options):
        option = options[index]
        if isinstance(option, Mapping):
            option = option.get("text")
        if _text(option):
            answer_fragments.append(str(option).strip())

    solution = record.get("solution")
    code = solution.get("code") if isinstance(solution, Mapping) else solution if isinstance(solution, str) else None
    folded_hints = [hint.casefold() for hint in hints]
    for fragment in answer_fragments:
        folded = fragment.casefold()
        if len(folded) < 3:
            if any(hint.strip() == folded for hint in folded_hints):
                return True
        elif any(folded in hint for hint in folded_hints):
            return True
    return isinstance(code, str) and len(code.strip()) >= 16 and any(code.strip() in hint for hint in hints)


def _dedupe_hints(hints: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for hint in hints:
        key = hint.casefold()
        if key not in seen:
            seen.add(key)
            result.append(hint)
    return result


def _repair_progressive_hints(
    raw: Mapping[str, Any],
    repaired: dict[str, Any],
    corrections: list[dict[str, str]],
    conflicts: list[str],
) -> None:
    """Normalize only an existing, distinct, non-answer hint scaffold."""

    present = [(name, raw.get(name)) for name in _HINT_ALIASES if name in raw and _present(raw.get(name))]
    if not present:
        return
    extracted = [(name, _hint_texts(value)) for name, value in present]
    if any(value is None for _, value in extracted):
        return
    normalized_values = [_dedupe_hints(value) for _, value in extracted if value is not None]
    if any(not _json_equal(normalized_values[0], value) for value in normalized_values[1:]):
        conflicts.append("hints")
        return

    source_name, hints = extracted[0]
    assert hints is not None
    hints = _dedupe_hints(hints)
    distinct = {hint.casefold() for hint in hints}
    if len(distinct) < 2 or _hint_reveals_answer(hints, repaired):
        return

    deduped = hints
    if repaired.get("hints") != deduped:
        repaired["hints"] = deduped
        corrections.append({
            "field": "hints",
            "from": source_name,
            "reason": "existing_progressive_non_answer_steps",
        })
    for alias in _HINT_ALIASES[1:]:
        if alias in repaired:
            repaired.pop(alias, None)
            corrections.append({
                "field": "hints",
                "from": alias,
                "reason": "equivalent_hint_alias_collapsed",
            })


def _repair_schema_aliases(raw: Mapping[str, Any]) -> tuple[dict[str, Any], list[dict[str, str]], list[str]]:
    """Repair only aliases whose source value has one unambiguous meaning.

    No answer, expected output, provenance, or hidden test is inferred.  A
    conflicting alias is recorded and left quarantined so normalization cannot
    silently select a grading key.
    """

    repaired = deepcopy(dict(raw))
    corrections: list[dict[str, str]] = []
    conflicts: list[str] = []

    def coalesce(target: str, aliases: tuple[str, ...]) -> None:
        names = (target,) + aliases
        present = [(name, raw.get(name)) for name in names if _present(raw.get(name))]
        if not present:
            return
        baseline = _alias_compare(target, present[0][1])
        if any(not _json_equal(baseline, _alias_compare(target, value)) for _, value in present[1:]):
            conflicts.append(target)
            return
        if _present(raw.get(target)):
            return
        source_name, source_value = present[0]
        if target == "companies" and isinstance(source_value, str):
            source_value = [source_value]
        repaired[target] = deepcopy(source_value)
        corrections.append({"field": target, "from": source_name, "reason": "unambiguous_schema_alias"})

    coalesce("id", ("question_id",))
    coalesce("question", _PROMPT_ALIASES)
    coalesce("type", ("question_type",))
    coalesce("options", ("choices",))
    coalesce("correct_index", ("answer_index",))
    coalesce("companies", ("company", "company_tags"))
    coalesce("rubric", ("evaluation_rubric",))

    # Some historical MCQ rows use an A/B/C/D object instead of the canonical
    # ordered list. Ordering by the explicit option label is deterministic and
    # does not invent an answer key; conflicting or non-string values stay
    # quarantined for review.
    options = repaired.get("options")
    if isinstance(options, Mapping):
        ordered = [options[key] for key in sorted(options, key=lambda value: str(value).casefold())]
        if 2 <= len(ordered) <= 10 and all(_text(value) for value in ordered):
            repaired["options"] = ordered
            corrections.append({"field": "options", "from": "mapping", "reason": "ordered_explicit_option_labels"})

    _repair_case_aliases(raw, repaired, corrections, conflicts)
    _repair_estimated_minutes(raw, repaired, corrections, conflicts)
    _repair_progressive_hints(raw, repaired, corrections, conflicts)
    return repaired, corrections, sorted(set(conflicts))


def _is_question_shaped(record: Any) -> bool:
    if not isinstance(record, Mapping) or not _text(record.get("id")):
        return False
    prompt = record.get("question")
    if not _text(prompt):
        prompt = next((record.get(alias) for alias in _PROMPT_ALIASES if _text(record.get(alias))), None)
    kind = record.get("type") or record.get("question_type")
    return _text(prompt) and isinstance(kind, str) and kind in _QUESTION_TYPES


def _resolve_source_path(raw_path: Any, backend_root: Path) -> tuple[Path, str]:
    raw = Path(str(raw_path))
    if raw.is_absolute():
        resolved = raw.resolve()
    elif raw.parts[:2] == ("backend", "app"):
        resolved = (backend_root.parent / raw).resolve()
    else:
        resolved = (backend_root / raw).resolve()
    root = backend_root.resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f"source path escapes backend root: {raw_path}")
    return resolved, resolved.relative_to(root).as_posix()


def _load_records(path: Path) -> list[Any]:
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    if isinstance(payload, Mapping) and "questions" in payload:
        payload = payload["questions"]
    return payload if isinstance(payload, list) else []


def _source_completeness(record: Mapping[str, Any]) -> dict[str, Any]:
    checks = {
        "source_url": _text(record.get("source_url")),
        "company": _present(record.get("company")) or _present(record.get("companies")),
        "section": _text(record.get("section")),
        "topic": _text(record.get("topic")),
        "difficulty": _text(record.get("difficulty")),
    }
    missing = sorted(key for key, present in checks.items() if not present)
    score = round(100 * (len(checks) - len(missing)) / len(checks))
    return {
        "score": score,
        "required_fields": sorted(checks),
        "present_fields": sorted(key for key, present in checks.items() if present),
        "missing_fields": missing,
        "verification_status": UNVERIFIED,
    }


def _content_requirements(record: Mapping[str, Any]) -> list[str]:
    kind = record.get("type") or record.get("question_type")
    required = ["id", "question", "type", "topic", "difficulty"]
    if kind in {"mcq", "aptitude", "logical", "reasoning", "verbal", "pseudocode"}:
        required.extend(("options", "correct_index", "explanation"))
    elif kind == "coding":
        required.extend(("hidden_test_cases", "expected_output", "solution"))
    elif kind == "sql":
        required.extend(("hidden_test_cases", "sql_schema"))
    elif kind in {"interview", "behavioral", "hr"}:
        required.append("rubric")
    else:
        required.extend(("correct_answer", "explanation"))
    return required


def _content_completeness(record: Mapping[str, Any]) -> dict[str, Any]:
    required = _content_requirements(record)
    checks = {field: _present(record.get(field)) for field in required}
    missing = sorted(field for field, present in checks.items() if not present)
    score = round(100 * (len(required) - len(missing)) / len(required)) if required else 0
    return {
        "score": score,
        "required_fields": required,
        "present_fields": sorted(field for field, present in checks.items() if present),
        "missing_fields": missing,
    }


def _hidden_contract_passes(record: Mapping[str, Any]) -> bool:
    kind = record.get("type") or record.get("question_type")
    if kind not in {"coding", "sql"}:
        return True
    cases = record.get("hidden_test_cases") or record.get("hidden_testcases")
    if not isinstance(cases, list) or not cases:
        return False
    for case in cases:
        if not isinstance(case, Mapping) or "input" not in case:
            return False
        if "expected" not in case and "expected_output" not in case:
            return False
        if "expected" in case and "expected_output" in case and case["expected"] != case["expected_output"]:
            return False
    return kind != "sql" or _present(record.get("sql_schema"))


def _resolve_mapping(record: Mapping[str, Any]) -> dict[str, Any]:
    explicit_sources = ("canonical_skill_id", "skill_id", "skill")
    derived_sources = ("domain", "pattern", "sub_topic", "topic", "section", "type")

    def resolve(value: Any) -> str | None:
        if not isinstance(value, str) or not value.strip():
            return None
        candidate = canonical_skill_id(value.strip())
        return candidate if candidate and is_canonical(candidate) else None

    explicit = [resolve(record.get(field)) for field in explicit_sources]
    explicit = [value for value in explicit if value]
    conflicts = sorted(set(explicit)) if len(set(explicit)) > 1 else []
    canonical = None if conflicts else (explicit[0] if explicit else None)
    mapping_source = "conflicting_explicit_fields" if conflicts else None
    kind = str(record.get("type") or record.get("question_type") or "unknown")
    if canonical is None and not conflicts and kind == "sql":
        # ``skill_taxonomy`` contains both the broad CS-fundamentals SQL node
        # and the SQL assessment namespace. The question contract is the
        # stronger signal for this placement bank, so bind SQL rows to the
        # canonical SQL query skill rather than losing them under CS basics.
        canonical = "sql.queries"
        mapping_source = "question_type"
    if canonical is None and not conflicts:
        for field in derived_sources:
            value = resolve(record.get(field))
            if value:
                canonical = value
                mapping_source = field
                break
    if canonical:
        domain = canonical.split(".", 1)[0]
        pattern_value = record.get("pattern") or record.get("sub_topic") or canonical.split(".", 1)[1]
    else:
        domain_value = record.get("domain") or record.get("section") or record.get("type")
        domain = _slug(domain_value) if _present(domain_value) else None
        pattern_value = record.get("pattern") or record.get("sub_topic") or record.get("topic")
    pattern = _slug(pattern_value) if _present(pattern_value) else None
    lesson_domain = _LESSON_DOMAIN_BY_CANONICAL_DOMAIN.get(domain)
    lesson_slug = (
        _slug(record.get("lesson_slug")) if _text(record.get("lesson_slug"))
        else lesson_for_domain(lesson_domain) if lesson_domain else None
    )
    if kind in {"coding", "sql"}:
        repair_family = f"{kind}_correctness"
    elif kind in {"interview", "behavioral", "hr"}:
        repair_family = "rubric_repair"
    elif kind in {"mcq", "aptitude", "logical", "reasoning", "verbal", "pseudocode"}:
        repair_family = "concept_accuracy"
    else:
        repair_family = "content_repair"
    assessment_family = assessment_family_for_question_type(kind)

    visualization: dict[str, Any] | None = None
    if canonical:
        try:
            spec = resolve_engine(topic=None, pattern=canonical)
            visualization = {"available": True, "canonical_topic": spec.canonical_topic, "engine": spec.engine}
        except (VisualizationError, TypeError, ValueError):
            visualization = {"available": False}

    company_values = record.get("companies") or record.get("company") or []
    if isinstance(company_values, str):
        company_values = [company_values]
    company_ids = sorted({company_id(value) for value in company_values if isinstance(value, str) and value.strip()})
    lens_weights = {canonical: 1.0} if canonical else {}
    language = record.get("language")
    if not _text(language) and isinstance(record.get("solution"), Mapping):
        language = record["solution"].get("language")
    target_lenses = {}
    if canonical:
        for target in FOUNDER_TARGET_COMPANY_IDS:
            try:
                relation = relevance(
                    {"skill_id": canonical, "companies": company_ids, "language": language},
                    target, lens_weights, str(language or "python").lower(),
                )
            except (TypeError, ValueError):
                relation = None
            if relation:
                target_lenses[target] = relation
    mapping = {
        "domain": domain,
        "canonical_skill_id": canonical,
        "concept_id": canonical or (f"concept:{pattern}" if pattern else None),
        "pattern": pattern,
        "lesson_slug": lesson_slug,
        "assessment_category": resolve_skill_to_category(canonical) if canonical else None,
        "assessment_competency": resolve_skill_to_competency(canonical) if canonical else None,
        "repair_family": repair_family,
        "assessment_family": assessment_family,
        "retention_policy": "srs_default",
        "mapping_source": mapping_source or "unmapped",
        "mapping_conflicts": conflicts,
        "company_ids": company_ids,
        "target_company_lenses": target_lenses,
        "company_tags_status": UNVERIFIED,
    }
    if visualization is not None:
        mapping["visualization"] = visualization
    return mapping


def _source_claims(record: Mapping[str, Any]) -> dict[str, Any]:
    present = sorted(field for field in _SOURCE_CLAIM_FIELDS if _present(record.get(field)))
    provenance: dict[str, Any] = {
        "status": UNVERIFIED,
        "promotion_allowed": False,
        "fields_present": present,
    }
    if _text(record.get("source_url")):
        provenance["source_url"] = record["source_url"]
    if _present(record.get("provenance")):
        provenance["provenance_present"] = True
    return provenance


def _runtime_availability(record: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Report evidence, never capability, for the four requested runtimes."""

    solution = record.get("solution") if isinstance(record.get("solution"), Mapping) else {}
    declared_language = record.get("language") or solution.get("language")
    code = solution.get("code") if isinstance(solution, Mapping) else None
    contract_signals = any(
        record.get(field) is not None
        for field in ("execution_contract", "function_name", "method_name", "class_name", "function_params", "parameters")
    )
    reports: dict[str, dict[str, Any]] = {}
    for runtime in ("c", "cpp", "python", "java"):
        contract_declared = bool(
            contract_signals and isinstance(declared_language, str)
            and declared_language.strip().lower() == runtime
        )
        reference_evidence = bool(
            isinstance(code, str) and code.strip() and
            isinstance(declared_language, str) and declared_language.strip().lower() == runtime
        )
        reports[runtime] = {
            "contract_declared": contract_declared,
            "reference_evidence": reference_evidence,
            "runtime_evidence": False,
            "available": False,
            "reason": (
                "Candidate runtime was not executed during recovery; native/compiler evidence is required."
                if reference_evidence or contract_declared
                else "No explicit source contract or reference solution for this runtime."
            ),
        }
    return reports


def _safe_payload(record: Mapping[str, Any], status: str) -> dict[str, Any]:
    payload = deepcopy(dict(record))
    for field in _REMOVED_CLAIM_FIELDS:
        payload.pop(field, None)
    payload["trust_status"] = UNVERIFIED
    payload["serving_status"] = QUARANTINED
    payload["candidate_status"] = status
    payload["provenance_status"] = UNVERIFIED
    payload["is_active"] = False
    return payload


def _occurrence(source_path: str, source_row: Mapping[str, Any], index: int, fingerprint: str | None) -> dict[str, Any]:
    return {
        "path": source_path,
        "record_index": index,
        "record_number": index + 1,
        "id": source_row.get("id"),
        "source_file_sha256": source_row.get("file_sha256") or source_row.get("sha256"),
        "content_fingerprint": fingerprint,
    }


def _build_candidate(
    raw: Mapping[str, Any],
    repaired: Mapping[str, Any],
    normalized: Mapping[str, Any] | None,
    corrections: list[dict[str, str]],
    conflicts: list[str],
    source_path: str,
    source_row: Mapping[str, Any],
    index: int,
    fingerprint: str | None,
    source_fingerprint: str | None,
    payload_hash: str | None,
    source_payload_hash: str | None,
) -> dict[str, Any]:
    payload_for_checks = normalized or repaired
    source_score = _source_completeness(payload_for_checks)
    content_score = _content_completeness(payload_for_checks)
    hidden_contract = _hidden_contract_passes(payload_for_checks)
    mapping = _resolve_mapping(payload_for_checks)
    normalization_passed = normalized is not None and not conflicts
    quarantine_reasons: list[str] = []
    if conflicts:
        quarantine_reasons.append("conflicting_schema_aliases")
    if not normalization_passed:
        quarantine_reasons.append("normalization_failed")
    if content_score["missing_fields"]:
        quarantine_reasons.append("content_incomplete")
    if not hidden_contract:
        quarantine_reasons.append("hidden_test_contract_failed")
    if not fingerprint:
        quarantine_reasons.append("content_fingerprint_unavailable")
    if mapping.get("mapping_conflicts"):
        quarantine_reasons.append("conflicting_skill_mapping")
    status = QUARANTINED if quarantine_reasons else HUMAN_REVIEW_PENDING
    automated_passed = (
        normalization_passed
        and not content_score["missing_fields"]
        and hidden_contract
        and _present(payload_for_checks.get("estimated_minutes"))
        and not mapping.get("mapping_conflicts")
    )
    identity = fingerprint or hashlib.sha256(f"{source_path}:{index}".encode("utf-8")).hexdigest()
    mapping["retention_schedule"] = {
        "engine": "SpacedRepetitionEngine",
        "policy": "SM-2",
        "initial_step": "10_minutes",
        "next_good_steps": ["1_day", "3_days", "adaptive_interval"],
        "authoritative_state": "PostgreSQL_review_cards",
    }
    safe_payload = _safe_payload(payload_for_checks, status)
    safe_payload["content_fingerprint"] = fingerprint
    safe_payload["source_content_fingerprint"] = source_fingerprint
    safe_payload["payload_hash"] = payload_hash
    safe_payload["source_payload_hash"] = source_payload_hash
    occurrence = _occurrence(source_path, {**source_row, "id": raw.get("id")}, index, fingerprint)
    occurrence["source_content_fingerprint"] = source_fingerprint
    provenance = _source_claims(raw)
    provenance.update({
        "mechanical_corrections": deepcopy(corrections),
        "source_content_fingerprint": source_fingerprint,
        "normalized_content_fingerprint": fingerprint,
        "source_payload_hash": source_payload_hash,
        "normalized_payload_hash": payload_hash,
    })
    candidate = {
        "candidate_id": f"question-candidate:{identity}",
        "fingerprint": fingerprint,
        "status": status,
        "candidate_status": status,
        "trust_status": UNVERIFIED,
        "serving_status": QUARANTINED,
        "review_status": HUMAN_REVIEW_PENDING,
        "release_eligible": False,
        "normalization": {
            "passed": normalization_passed,
            "corrections": corrections,
            "conflicts": conflicts,
            "error": None if normalized is not None else "release_normalizer_rejected_payload",
            "mechanical_correction": bool(corrections),
            "source_content_fingerprint": source_fingerprint,
            "normalized_content_fingerprint": fingerprint,
            "fingerprint_changed": bool(source_fingerprint and fingerprint and source_fingerprint != fingerprint),
            "source_payload_hash": source_payload_hash,
            "normalized_payload_hash": payload_hash,
            "payload_hash_changed": bool(source_payload_hash and payload_hash and source_payload_hash != payload_hash),
        },
        "automated_validation": {
            "passed": automated_passed,
            "checks": {
                "release_schema_normalized": normalization_passed,
                "content_fields_complete": not content_score["missing_fields"],
                "hidden_test_contract": hidden_contract,
                "candidate_code_executed": False,
            },
        },
        "source_completeness": source_score,
        "content_completeness": content_score,
        "mapping": mapping,
        "source_evidence": {
            "inventory_decision": QUARANTINED,
            "inventory_quarantine_reason": source_row.get("quarantine_reason", "discovered_source"),
            "source_file_sha256": source_row.get("file_sha256") or source_row.get("sha256"),
            "source_content_fingerprint": source_fingerprint,
            "normalized_content_fingerprint": fingerprint,
            "source_payload_hash": source_payload_hash,
            "normalized_payload_hash": payload_hash,
            "record": occurrence,
            "occurrences": [occurrence],
            "duplicate_count": 0,
            "provenance": provenance,
        },
        # Runtime availability is evidence-only and is filled for the bounded
        # selected set after global recovery.  No candidate code is executed.
        "runtime_availability": None,
        "quarantine_reasons": sorted(set(quarantine_reasons)),
        "payload": safe_payload,
    }
    for field, value in mapping.items():
        candidate[field] = value
    return candidate


def _candidate_score(candidate: Mapping[str, Any]) -> tuple[int, str, int]:
    content = candidate.get("content_completeness") if isinstance(candidate.get("content_completeness"), Mapping) else {}
    source = candidate.get("source_completeness") if isinstance(candidate.get("source_completeness"), Mapping) else {}
    score = int(content.get("score", 0)) * 2 + int(source.get("score", 0))
    score += 30 if candidate.get("automated_validation", {}).get("passed") else 0
    score += 10 if candidate.get("mapping", {}).get("canonical_skill_id") else 0
    occurrence = candidate.get("source_evidence", {}).get("record", {})
    return (-score, str(occurrence.get("path", "")), int(occurrence.get("record_index", 0)))


def _select_candidates(all_candidates: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    eligible = [
        candidate for candidate in all_candidates
        if candidate.get("mapping", {}).get("canonical_skill_id")
    ]
    by_domain: dict[str, list[dict[str, Any]]] = {}
    for candidate in eligible:
        domain = str(candidate.get("mapping", {}).get("domain") or "other")
        by_domain.setdefault(domain, []).append(candidate)
    for rows in by_domain.values():
        rows.sort(key=_candidate_score)
    quotas = {
        "aptitude": 5_000,
        "dsa": 3_000,
        "coding": 500,
        "sql": 800,
        "interview": 150,
        "behavioral": 50,
        "verbal": 120,
        "reasoning": 25,
        "pseudocode": 25,
        "cs_fundamentals": 85,
    }
    selected: list[dict[str, Any]] = []
    selected_ids: set[str] = set()
    for domain, quota in quotas.items():
        for candidate in by_domain.get(domain, [])[:quota]:
            if len(selected) >= limit:
                break
            selected.append(candidate)
            selected_ids.add(str(candidate.get("candidate_id")))
    remainder = sorted(
        (candidate for candidate in eligible if str(candidate.get("candidate_id")) not in selected_ids),
        key=_candidate_score,
    )
    selected.extend(remainder[: max(0, limit - len(selected))])
    return sorted(selected[:limit], key=lambda candidate: str(candidate.get("candidate_id", "")))


def recover_candidate_bank(*, backend_root: str | Path | None = None, limit: int = 10000, batch_size: int = 1000) -> dict[str, Any]:
    """Load the full inventory, recover payloads, dedupe globally, then select."""

    if type(limit) is not int or limit < 0:
        raise ValueError("limit must be a non-negative integer")
    if type(batch_size) is not int or not 1 <= batch_size <= 1000:
        raise ValueError("batch_size must be between 1 and 1,000")

    root = Path(backend_root).resolve() if backend_root is not None else _default_backend_root()
    inventory = discover_question_sources(backend_root=root)
    sources = sorted(
        (row for row in inventory.get("sources", []) if isinstance(row, Mapping)),
        key=lambda row: str(row.get("path", "")),
    )
    unique_by_fingerprint: dict[str, dict[str, Any]] = {}
    fingerprint_counts: Counter[str] = Counter()
    fingerprintless: list[dict[str, Any]] = []
    potential = recovered = corrected = deduplicated = auto_validated = 0
    loaded_records = non_question_records = source_read_errors = source_files_loaded = 0
    fingerprint_failures = 0

    for source in sources:
        try:
            path, display_path = _resolve_source_path(source.get("path"), root)
            records = _load_records(path)
        except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError):
            source_read_errors += 1
            continue
        source_files_loaded += 1
        loaded_records += len(records)
        processed = 0
        for batch in iter_batches(records, batch_size if batch_size >= 500 else 500):
            for offset, raw_record in enumerate(batch):
                index = processed + offset
                if not _is_question_shaped(raw_record):
                    non_question_records += 1
                    continue
                potential += 1
                raw = dict(raw_record)
                repaired, corrections, conflicts = _repair_schema_aliases(raw)
                normalized: Mapping[str, Any] | None = None
                try:
                    normalized = normalize_question(repaired)
                except (TypeError, ValueError):
                    normalized = None
                if normalized is not None and not conflicts:
                    recovered += 1
                corrected += int(bool(corrections))
                try:
                    source_fingerprint = content_fingerprint(raw)
                except (TypeError, ValueError):
                    source_fingerprint = None
                try:
                    source_payload_hash = _payload_hash(raw)
                except (TypeError, ValueError):
                    source_payload_hash = None
                try:
                    fingerprint = content_fingerprint(repaired, normalized)
                except (TypeError, ValueError):
                    fingerprint = None
                    fingerprint_failures += 1
                try:
                    payload_hash = _payload_hash(normalized or repaired)
                except (TypeError, ValueError):
                    payload_hash = None
                if fingerprint:
                    fingerprint_counts[fingerprint] += 1
                candidate = _build_candidate(raw, repaired, normalized, corrections, conflicts,
                                             display_path, source, index, fingerprint, source_fingerprint,
                                             payload_hash, source_payload_hash)
                if candidate["automated_validation"]["passed"]:
                    auto_validated += 1
                if fingerprint and fingerprint in unique_by_fingerprint:
                    deduplicated += 1
                    existing = unique_by_fingerprint[fingerprint]
                    existing["source_evidence"]["occurrences"].append(candidate["source_evidence"]["occurrences"][0])
                    existing["source_evidence"]["duplicate_count"] += 1
                    if _candidate_score(candidate) < _candidate_score(existing):
                        candidate["source_evidence"]["occurrences"] = existing["source_evidence"]["occurrences"]
                        candidate["source_evidence"]["duplicate_count"] = existing["source_evidence"]["duplicate_count"]
                        unique_by_fingerprint[fingerprint] = candidate
                    continue
                if fingerprint:
                    unique_by_fingerprint[fingerprint] = candidate
                else:
                    fingerprintless.append(candidate)
            processed += len(batch)

    all_candidates = list(unique_by_fingerprint.values()) + fingerprintless
    all_candidates.sort(key=lambda candidate: str(candidate.get("candidate_id", "")))
    selected = _select_candidates(all_candidates, limit)
    for candidate in selected:
        candidate["runtime_availability"] = _runtime_availability(candidate.get("payload", {}))
    status_counts = Counter(str(candidate.get("status", QUARANTINED)) for candidate in all_candidates)
    mapping_counts = Counter(str(candidate.get("mapping", {}).get("domain") or "unmapped") for candidate in selected)
    human_pending = status_counts.get(HUMAN_REVIEW_PENDING, 0)
    summary = {
        "potential": potential,
        "recovered": recovered,
        "corrected": corrected,
        "deduplicated": deduplicated,
        "auto_validated": auto_validated,
        "human_review_pending": human_pending,
        "release_eligible": 0,
        "unique_candidates": len(all_candidates),
        "emitted_candidates": len(selected),
        "quarantined": status_counts.get(QUARANTINED, 0),
        "loaded_records": loaded_records,
        "question_records_loaded": potential,
        "inventory_question_shaped_records": inventory.get("summary", {}).get(
            "discovered_question_shaped_records", potential
        ),
        "non_question_records": non_question_records,
        "source_files_discovered": len(sources),
        "source_files_loaded": source_files_loaded,
        "source_read_errors": source_read_errors,
        "fingerprint_failures": fingerprint_failures,
        "duplicate_groups": sum(1 for count in fingerprint_counts.values() if count > 1),
        "status_counts": dict(sorted(status_counts.items())),
        "selected_domain_counts": dict(sorted(mapping_counts.items())),
        "runtime_execution_checked": 0,
        "runtime_execution_passed": 0,
        "runtime_execution_failed": 0,
    }
    result = {
        "service_version": SERVICE_VERSION,
        "deterministic": True,
        "database_accessed": False,
        "content_mutated": False,
        "candidate_code_executed": False,
        "inventory": inventory.get("summary", {}),
        "summary": summary,
        "candidates": selected,
        "questions": selected,
        "decision_policy": {
            "trust_status": UNVERIFIED,
            "serving_status": QUARANTINED,
            "review_status": HUMAN_REVIEW_PENDING,
            "release_eligible_count": 0,
            "source_claims": UNVERIFIED,
            "no_automatic_promotion": True,
            "runtime_evidence": "not executed by recovery; native/compiler validation remains a separate gate",
        },
        "content_policy": {
            "automatic_validation_scope": "schema, content-field completeness, and explicit hidden-contract shape only",
            "correctness_claim": "none until independent solver/compiler evidence and human review",
            "candidate_status": UNVERIFIED,
            "serving_status": QUARANTINED,
            "no_llm": True,
            "no_fabricated_provenance": True,
            "no_fabricated_visual_traces": True,
        },
    }
    return result


__all__ = ["recover_candidate_bank"]
