"""Deterministic, fail-closed repair for quarantined question payloads.

This module repairs only unambiguous representation problems.  It never
authors an answer, derives an expected output, executes a solution, assigns
provenance, writes a database record, or promotes a question.  The returned
payload is always explicitly unverified and quarantined.
"""

from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from typing import Any, Iterable, Mapping

from app.services.question_release import digest, normalize_question, normalize_tag
from app.services.question_quality import validate_structure
from app.services.question_visualization import resolve_engine


SERVICE_VERSION = "question-content-repair.v1"
UNVERIFIED = "UNVERIFIED"
QUARANTINED = "QUARANTINED"
MAX_BATCH = 10_000


def _present(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, dict, set)):
        return bool(value)
    return True


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _stable_digest(value: Mapping[str, Any]) -> str:
    try:
        return digest(dict(value))
    except (TypeError, ValueError):
        encoded = json.dumps(dict(value), sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()


def _comparison_value(field: str, value: Any) -> Any:
    if field in {"type", "difficulty", "language"} and isinstance(value, str):
        return value.strip().lower()
    if field == "companies":
        values = [value] if isinstance(value, str) else value
        if not isinstance(values, (list, tuple)):
            return value
        return tuple(sorted({normalize_tag(item) for item in values if isinstance(item, str) and item.strip()}))
    if field == "constraints":
        if isinstance(value, str):
            return (value.strip(),)
        if isinstance(value, (list, tuple)):
            return tuple(item.strip() for item in value if isinstance(item, str) and item.strip())
    if isinstance(value, str):
        return value.strip()
    return value


def _change(changes: list[dict[str, Any]], field: str, source: str, reason: str) -> None:
    changes.append({"field": field, "source": source, "reason": reason})


def _conflict(reasons: list[str], field: str) -> None:
    code = f"conflicting_alias:{field}"
    if code not in reasons:
        reasons.append(code)


def _coalesce_alias(
    payload: dict[str, Any],
    target: str,
    aliases: tuple[str, ...],
    changes: list[dict[str, Any]],
    reasons: list[str],
) -> None:
    """Copy an alias only when every populated spelling has the same value."""

    names = (target,) + aliases
    populated = [(name, payload.get(name)) for name in names if _present(payload.get(name))]
    if not populated:
        return
    baseline = _comparison_value(target, populated[0][1])
    if any(_comparison_value(target, value) != baseline for _, value in populated[1:]):
        _conflict(reasons, target)
        return
    if _present(payload.get(target)):
        return
    source, value = populated[0]
    if target == "companies" and isinstance(value, str):
        value = [value]
    if target in {"type", "difficulty", "language"} and isinstance(value, str):
        value = value.strip().lower()
    payload[target] = deepcopy(value)
    _change(changes, target, source, "unambiguous_schema_alias")


def _normalize_options_shape(payload: dict[str, Any], changes: list[dict[str, Any]], reasons: list[str]) -> None:
    options = payload.get("options")
    if not isinstance(options, Mapping):
        return
    ordered = [options[key] for key in sorted(options, key=lambda item: str(item).casefold())]
    if 2 <= len(ordered) <= 10 and all(_text(item) for item in ordered):
        payload["options"] = ordered
        _change(changes, "options", "mapping", "ordered_explicit_option_labels")
    else:
        reasons.append("invalid_options_shape")


def _normalize_text_list(
    payload: dict[str, Any],
    field: str,
    changes: list[dict[str, Any]],
    reasons: list[str],
) -> None:
    value = payload.get(field)
    if isinstance(value, str):
        if value.strip():
            payload[field] = [value.strip()]
            _change(changes, field, field, "canonical_text_list")
        return
    if isinstance(value, tuple):
        value = list(value)
        payload[field] = value
        _change(changes, field, field, "canonical_sequence")
    if value is None:
        return
    if not isinstance(value, list) or any(not _text(item) for item in value):
        reasons.append(f"invalid_{field}_shape")
        return
    normalized = [item.strip() for item in value]
    if normalized != value:
        payload[field] = normalized
        _change(changes, field, field, "trimmed_text_list")


def _repair_constraints(payload: dict[str, Any], changes: list[dict[str, Any]], reasons: list[str]) -> None:
    _coalesce_alias(payload, "constraints", ("constraint", "limits"), changes, reasons)
    _normalize_text_list(payload, "constraints", changes, reasons)


def _extract_text_shape(value: Any, *, field: str, reasons: list[str]) -> str | None:
    if isinstance(value, str):
        return value.strip() or None
    if not isinstance(value, Mapping):
        if value is not None:
            reasons.append(f"invalid_{field}_shape")
        return None
    candidates = [(key, value.get(key)) for key in ("text", "body", "summary", "content") if _present(value.get(key))]
    if not candidates:
        reasons.append(f"invalid_{field}_shape")
        return None
    baseline = str(candidates[0][1]).strip()
    if any(str(item).strip() != baseline for _, item in candidates[1:]):
        reasons.append(f"ambiguous_{field}_shape")
        return None
    return baseline


def _repair_explanation_and_hints(payload: dict[str, Any], changes: list[dict[str, Any]], reasons: list[str]) -> None:
    solution = payload.get("solution") if isinstance(payload.get("solution"), Mapping) else {}

    if not _present(payload.get("explanation")) and _present(solution.get("explanation")):
        explanation = _extract_text_shape(solution.get("explanation"), field="explanation", reasons=reasons)
        if explanation:
            payload["explanation"] = explanation
            _change(changes, "explanation", "solution.explanation", "explicit_learner_explanation_alias")
    elif _present(payload.get("explanation")):
        explanation = _extract_text_shape(payload["explanation"], field="explanation", reasons=reasons)
        if explanation and explanation != payload["explanation"]:
            payload["explanation"] = explanation
            _change(changes, "explanation", "explanation", "canonical_text_shape")

    if not _present(payload.get("hints")) and _present(solution.get("hints")):
        payload["hints"] = deepcopy(solution["hints"])
        _change(changes, "hints", "solution.hints", "explicit_hint_alias")
    elif isinstance(payload.get("hints"), str):
        payload["hints"] = [payload["hints"].strip()]
        _change(changes, "hints", "hints", "canonical_hint_list")

    hints = payload.get("hints")
    if hints is None:
        return
    if not isinstance(hints, list):
        reasons.append("invalid_hints_shape")
        return
    normalized: list[str] = []
    for hint in hints:
        if isinstance(hint, str):
            text = hint.strip()
        elif isinstance(hint, Mapping):
            candidates = [hint.get(key) for key in ("text", "hint", "content", "explanation") if _present(hint.get(key))]
            if not candidates or any(str(item).strip() != str(candidates[0]).strip() for item in candidates[1:]):
                reasons.append("ambiguous_hint_shape")
                return
            text = str(candidates[0]).strip()
        else:
            reasons.append("invalid_hints_shape")
            return
        if not text:
            reasons.append("invalid_hints_shape")
            return
        normalized.append(text)
    if normalized != hints:
        payload["hints"] = normalized
        _change(changes, "hints", "hints", "canonical_hint_text_shape")


def _case_sources(payload: dict[str, Any], hidden: bool, changes: list[dict[str, Any]], reasons: list[str]) -> list[Any] | None:
    canonical = "hidden_test_cases" if hidden else "test_cases"
    aliases = ("hidden_testcases", "hidden_tests") if hidden else ("testcases",)
    _coalesce_alias(payload, canonical, aliases, changes, reasons)
    cases = payload.get(canonical)
    if cases is None:
        return None
    if not isinstance(cases, list):
        reasons.append(f"invalid_{canonical}_shape")
        return None
    return cases


def _repair_expected_outputs(payload: dict[str, Any], changes: list[dict[str, Any]], reasons: list[str]) -> None:
    for hidden in (False, True):
        cases = _case_sources(payload, hidden, changes, reasons)
        if cases is None:
            continue
        repaired_cases: list[Any] = []
        for case in cases:
            if not isinstance(case, Mapping):
                reasons.append("invalid_test_case_shape")
                repaired_cases.append(deepcopy(case))
                continue
            item = deepcopy(dict(case))
            expected = item.get("expected")
            expected_output = item.get("expected_output")
            output = item.get("output")
            if expected is not None and expected_output is not None and expected != expected_output:
                reasons.append("conflicting_expected_output")
            elif expected is None and expected_output is not None:
                item["expected"] = deepcopy(expected_output)
                _change(changes, "expected", "expected_output", "canonical_expected_output_alias")
            elif expected is None and output is not None and not hidden:
                item["expected"] = deepcopy(output)
                _change(changes, "expected", "output", "visible_case_expected_output_alias")
            elif expected is None and output is not None and hidden:
                reasons.append("ambiguous_hidden_output")
            if "input" not in item or item.get("input") is None:
                reasons.append("missing_case_input")
            repaired_cases.append(item)
        if repaired_cases != cases:
            payload["hidden_test_cases" if hidden else "test_cases"] = repaired_cases


def _first_mapping_input(payload: Mapping[str, Any]) -> dict[str, Any] | None:
    for field in ("visualization_input", "visual_input"):
        value = payload.get(field)
        if isinstance(value, Mapping):
            return deepcopy(dict(value))
    visualization = payload.get("visualization")
    if isinstance(visualization, Mapping) and isinstance(visualization.get("input_data"), Mapping):
        return deepcopy(dict(visualization["input_data"]))
    for field in ("test_cases", "hidden_test_cases"):
        cases = payload.get(field)
        if isinstance(cases, list):
            for case in cases:
                if isinstance(case, Mapping) and isinstance(case.get("input"), Mapping):
                    return deepcopy(dict(case["input"]))
    return None


def _repair_visual_mapping(payload: dict[str, Any], changes: list[dict[str, Any]], reasons: list[str]) -> None:
    existing = payload.get("visualization") if isinstance(payload.get("visualization"), Mapping) else {}
    topic = existing.get("topic") or existing.get("canonical_topic") or payload.get("visual_topic")
    pattern = existing.get("pattern") or payload.get("visual_pattern") or payload.get("pattern")
    if not topic and not pattern:
        return
    try:
        spec = resolve_engine(str(topic) if topic else None, str(pattern) if pattern else None)
    except (TypeError, ValueError):
        if existing and existing.get("available") is True:
            reasons.append("unsupported_visual_mapping")
        return
    input_data = _first_mapping_input(payload)
    binding = deepcopy(dict(existing))
    binding.update({
        "canonical_topic": spec.canonical_topic,
        "pattern": spec.canonical_topic,
        "engine": spec.engine,
        "deterministic": True,
        "execution_verified": False,
    })
    if input_data is not None:
        binding["input_data"] = input_data
        binding["input_status"] = "BOUND_FROM_CANDIDATE"
    else:
        binding.pop("input_data", None)
        binding["input_status"] = "INPUT_REQUIRED"
    if binding != existing:
        payload["visualization"] = binding
        _change(changes, "visualization", "explicit_pattern_and_input", "deterministic_engine_binding")


def repair_candidate(candidate: Mapping[str, Any]) -> dict[str, Any]:
    """Repair one candidate payload without promotion or correctness claims."""

    if not isinstance(candidate, Mapping):
        raise TypeError("candidate must be a mapping")
    source = candidate.get("payload") if isinstance(candidate.get("payload"), Mapping) else candidate
    if not isinstance(source, Mapping):
        raise TypeError("candidate payload must be a mapping")
    original = deepcopy(dict(source))
    payload = deepcopy(dict(source))
    changes: list[dict[str, Any]] = []
    reasons: list[str] = []

    _coalesce_alias(payload, "id", ("question_id",), changes, reasons)
    _coalesce_alias(payload, "question", ("question_text", "prompt", "text", "statement"), changes, reasons)
    _coalesce_alias(payload, "type", ("question_type",), changes, reasons)
    _coalesce_alias(payload, "companies", ("company", "company_tags"), changes, reasons)
    _coalesce_alias(payload, "options", ("choices",), changes, reasons)
    _coalesce_alias(payload, "correct_index", ("answer_index",), changes, reasons)
    _coalesce_alias(payload, "rubric", ("evaluation_rubric",), changes, reasons)
    _coalesce_alias(payload, "difficulty", ("level",), changes, reasons)
    _coalesce_alias(payload, "language", ("programming_language",), changes, reasons)
    _coalesce_alias(payload, "estimated_minutes", ("estimated_time",), changes, reasons)
    _normalize_options_shape(payload, changes, reasons)
    _repair_constraints(payload, changes, reasons)
    _repair_expected_outputs(payload, changes, reasons)
    _repair_explanation_and_hints(payload, changes, reasons)
    _repair_visual_mapping(payload, changes, reasons)

    try:
        normalized = normalize_question(payload)
    except (TypeError, ValueError) as exc:
        normalized = payload
        reasons.append(f"schema_normalization_failed:{exc}")
    else:
        if normalized != payload:
            payload = normalized
            _change(changes, "payload", "question_release.normalize_question", "canonical_schema_normalization")

    # A repair result is never a release decision, even if the input arrived
    # with unsafe source labels claiming otherwise.
    payload["trust_status"] = UNVERIFIED
    payload["serving_status"] = QUARANTINED
    payload["is_active"] = False
    payload["candidate_status"] = QUARANTINED
    if any(payload.get(key) != original.get(key) for key in ("trust_status", "serving_status", "is_active", "candidate_status")):
        _change(changes, "trust_status", "repair_policy", "force_unverified_quarantine")

    unique_reasons = list(dict.fromkeys(reasons))
    content_changed = any(
        change.get("field") not in {"trust_status", "serving_status", "candidate_status", "is_active"}
        for change in changes
    )
    return {
        "service_version": SERVICE_VERSION,
        "candidate_id": str(candidate.get("candidate_id") or payload.get("id") or "unknown"),
        "original_digest": _stable_digest(original),
        "repaired_digest": _stable_digest(payload),
        "changed": payload != original,
        "content_changed": content_changed,
        "payload": payload,
        "changes": changes,
        "quarantine": {
            "quarantined": True,
            "reasons": unique_reasons,
            "trust_status": UNVERIFIED,
            "serving_status": QUARANTINED,
            "promotion_allowed": False,
        },
        "structure": validate_structure(payload),
    }


def repair_candidates(candidates: Iterable[Mapping[str, Any]], *, limit: int = MAX_BATCH) -> dict[str, Any]:
    """Transform a bounded iterable and return deterministic review metadata."""

    if type(limit) is not int or not 1 <= limit <= MAX_BATCH:
        raise ValueError(f"limit must be an integer between 1 and {MAX_BATCH}")
    results: list[dict[str, Any]] = []
    iterator = iter(candidates)
    truncated = False
    for _ in range(limit):
        try:
            item = next(iterator)
        except StopIteration:
            break
        results.append(repair_candidate(item))
    else:
        try:
            next(iterator)
            truncated = True
        except StopIteration:
            pass
    return {
        "service_version": SERVICE_VERSION,
        "deterministic": True,
        "processed": len(results),
        "truncated": truncated,
        "results": results,
        "summary": {
            "processed": len(results),
            "changed": sum(1 for item in results if item["changed"]),
            "quarantined": len(results),
            "promotion_allowed": 0,
            "release_eligible": 0,
        },
    }
