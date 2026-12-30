"""Bounded, deterministic answer verification for non-coding questions.

This module is deliberately smaller than a general question solver.  It only
accepts self-contained multiple-choice records for which an independent oracle
can be evaluated without an LLM, network access, source metadata, or bank
mutation.  A successful record is evidence about the exact current payload;
it is not a trust-state transition.

Supported independent oracles:

* explicit arithmetic, percentage, interest, ratio, counting, and clock-angle
  prompts with unambiguous numeric operands;
* an explicit ``expected_answer`` (or ``answer_oracle.value``) that can be
  matched exactly to one option.

Anything outside those bounded forms is blocked rather than guessed.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from fractions import Fraction
import hashlib
import json
import math
import re
from typing import Any


SERVICE_VERSION = "question-independent-verifier.v1"

_NUMBER = r"[-+]?(?:\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)"
_NUMBER_RE = re.compile(_NUMBER)
_ARITHMETIC_RE = re.compile(
    rf"(?<![\w.])({_NUMBER})\s*(\+|−|\-|×|\*|÷|/|plus|minus|times|multiplied\s+by|divided\s+by)\s*({_NUMBER})(?![\w.])",
    re.IGNORECASE,
)
_RATIO_RE = re.compile(rf"({_NUMBER})\s*:\s*({_NUMBER})")
_CLOCK_RE = re.compile(r"\b(\d{1,2})\s*[:.]\s*(\d{2})\b")

_NON_CODING_BLOCKLIST = frozenset({"coding", "sql"})


def payload_digest(payload: Mapping[str, Any]) -> str:
    """Return the repository-standard digest of the exact current payload."""

    encoded = json.dumps(
        dict(payload),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def verify_independent_answer(candidate: Mapping[str, Any]) -> dict[str, Any]:
    """Verify one candidate without changing it or consulting trust metadata.

    The returned object contains no answer key or question content.  On a real
    deterministic match it contains ``independent_correctness_verified=True``.
    On every other path it contains a stable ``blocked_reason`` instead.  The
    candidate and its nested payload are never mutated.
    """

    candidate_id = candidate.get("candidate_id") if isinstance(candidate, Mapping) else None
    payload = candidate.get("payload") if isinstance(candidate, Mapping) else None
    record: dict[str, Any] = {
        "verifier_version": SERVICE_VERSION,
        "candidate_id": candidate_id,
        "payload_sha256": None,
        "cases_checked": 0,
        "cases_passed": 0,
        "case_results": [],
    }

    if not isinstance(payload, Mapping):
        return _blocked(record, "missing_payload")
    try:
        record["payload_sha256"] = payload_digest(payload)
    except (TypeError, ValueError):
        return _blocked(record, "payload_digest_unavailable")

    question_type = _text(payload.get("type") or payload.get("question_type")).lower()
    if question_type in _NON_CODING_BLOCKLIST:
        return _blocked(record, "coding_or_sql_not_supported")

    options = payload.get("options")
    if not isinstance(options, list) or len(options) < 2:
        return _blocked(record, "mcq_options_required")
    option_texts = [_option_text(option) for option in options]
    if any(value is None or not value.strip() for value in option_texts):
        return _blocked(record, "invalid_option_text")

    declared_index, answer_error = _declared_answer_index(payload, option_texts)
    if answer_error:
        return _blocked(record, answer_error)
    assert declared_index is not None

    oracles: list[dict[str, Any]] = []
    exact_oracle = _explicit_exact_oracle(payload)
    if exact_oracle is not None:
        if "blocked_reason" in exact_oracle:
            return _blocked(record, str(exact_oracle["blocked_reason"]))
        oracles.append(exact_oracle)

    numeric_oracle = _numeric_oracle(_text(payload.get("question") or payload.get("prompt")))
    if numeric_oracle is not None:
        if "blocked_reason" in numeric_oracle:
            # A recognized family with malformed/ambiguous operands is not
            # allowed to fall through to a weaker interpretation.
            return _blocked(
                record,
                str(numeric_oracle["blocked_reason"]),
                case=numeric_oracle.get("case"),
            )
        oracles.append(numeric_oracle)

    if not oracles:
        return _blocked(record, "no_bounded_deterministic_oracle")

    for oracle in oracles:
        result = _check_oracle(oracle, option_texts, declared_index)
        record["cases_checked"] += 1
        record["case_results"].append(result)
        if result["status"] == "passed":
            record["cases_passed"] += 1
        if result["status"] != "passed":
            return _blocked(record, str(result["blocked_reason"]))

    record["independent_correctness_verified"] = True
    record["status"] = "passed"
    return record


def verify_candidate(candidate: Mapping[str, Any]) -> dict[str, Any]:
    """Compatibility alias for callers that name the input a candidate."""

    return verify_independent_answer(candidate)


def verify_question(candidate: Mapping[str, Any]) -> dict[str, Any]:
    """Compatibility alias for question-oriented callers."""

    return verify_independent_answer(candidate)


def verify_payload(candidate_id: str, payload: Mapping[str, Any]) -> dict[str, Any]:
    """Verify a payload directly, retaining the same content-bound contract."""

    return verify_independent_answer({"candidate_id": candidate_id, "payload": payload})


def verify_candidates(candidates: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Verify an iterable without side effects; no bulk promotion is implied."""

    return [verify_independent_answer(candidate) for candidate in candidates]


def _blocked(record: dict[str, Any], reason: str, *, case: Mapping[str, Any] | None = None) -> dict[str, Any]:
    if case is not None:
        record["cases_checked"] = 1
        record["case_results"] = [dict(case)]
    record["status"] = "blocked"
    record["blocked_reason"] = reason
    return record


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _option_text(option: Any) -> str | None:
    if isinstance(option, str):
        return option.strip()
    if isinstance(option, Mapping) and isinstance(option.get("text"), str):
        return option["text"].strip()
    return None


def _declared_answer_index(payload: Mapping[str, Any], options: list[str | None]) -> tuple[int | None, str | None]:
    raw_index = payload.get("correct_index")
    raw_answer = payload.get("correct_answer")
    index: int | None = None

    if raw_index is not None:
        if type(raw_index) is not int or not 0 <= raw_index < len(options):
            return None, "invalid_declared_answer_index"
        index = raw_index

    if raw_answer is not None:
        answer = _exact_key(raw_answer)
        matches = [i for i, option in enumerate(options) if option is not None and _exact_key(option) == answer]
        if len(matches) != 1:
            return None, "declared_answer_not_one_unique_option"
        if index is not None and index != matches[0]:
            return None, "declared_answer_fields_conflict"
        index = matches[0]

    if index is None:
        return None, "declared_answer_required"
    return index, None


def _explicit_exact_oracle(payload: Mapping[str, Any]) -> dict[str, Any] | None:
    """Read only an explicit independent expected-answer field.

    ``correct_answer`` is intentionally excluded: it is the answer key being
    checked, not an independent oracle.  Mapping forms are accepted only when
    they explicitly declare an exact-option value.
    """

    if "expected_answer" in payload:
        value = payload.get("expected_answer")
        if _is_scalar(value):
            return {"kind": "exact_option", "expected": value}
        return {"blocked_reason": "invalid_expected_answer"}

    for key in ("answer_oracle", "deterministic_oracle"):
        oracle = payload.get(key)
        if not isinstance(oracle, Mapping):
            continue
        kind = _text(oracle.get("kind") or oracle.get("type")).lower()
        if kind not in {"exact_option", "exact_answer"}:
            return {"blocked_reason": "unsupported_answer_oracle"}
        value = oracle.get("value", oracle.get("expected_answer"))
        if _is_scalar(value):
            return {"kind": "exact_option", "expected": value}
        return {"blocked_reason": "invalid_expected_answer"}
    return None


def _is_scalar(value: Any) -> bool:
    return value is not None and (isinstance(value, (str, int, float, bool)) and not isinstance(value, (list, dict)))


def _check_oracle(oracle: Mapping[str, Any], options: list[str | None], declared_index: int) -> dict[str, Any]:
    kind = str(oracle.get("kind", "unknown"))
    if kind == "exact_option":
        expected_key = _exact_key(oracle.get("expected"))
        matches = [i for i, option in enumerate(options) if option is not None and _exact_key(option) == expected_key]
        if len(matches) != 1:
            return {
                "kind": kind,
                "status": "blocked",
                "blocked_reason": "expected_answer_not_one_unique_option",
            }
        return _case_result(kind, declared_index, matches[0])

    expected = oracle.get("expected")
    if not isinstance(expected, Fraction):
        return {"kind": kind, "status": "blocked", "blocked_reason": "invalid_numeric_oracle"}
    matches: list[int] = []
    for index, option in enumerate(options):
        parsed = _parse_numeric_option(option or "")
        if parsed == expected:
            matches.append(index)
    if len(matches) != 1:
        return {
            "kind": kind,
            "status": "blocked",
            "blocked_reason": "computed_answer_not_one_unique_option",
        }
    return _case_result(kind, declared_index, matches[0])


def _case_result(kind: str, declared_index: int, oracle_index: int) -> dict[str, Any]:
    if declared_index == oracle_index:
        return {
            "kind": kind,
            "status": "passed",
            "declared_option_index": declared_index,
            "oracle_option_index": oracle_index,
        }
    return {
        "kind": kind,
        "status": "failed",
        "blocked_reason": "declared_answer_disagrees_with_deterministic_oracle",
        "declared_option_index": declared_index,
        "oracle_option_index": oracle_index,
    }


def _numeric_oracle(prompt: str) -> dict[str, Any] | None:
    if not prompt:
        return None
    text = prompt.lower().replace("–", "-").replace("—", "-")

    for recognizer in (
        _clock_oracle,
        _interest_oracle,
        _percentage_oracle,
        _ratio_oracle,
        _counting_oracle,
        _arithmetic_oracle,
    ):
        result = recognizer(text)
        if result is not None:
            return result
    return None


def _numeric_result(kind: str, value: Fraction) -> dict[str, Any]:
    return {"kind": kind, "expected": value}


def _numeric_operands(text: str) -> list[Fraction]:
    return [_parse_number(match.group(0)) for match in _NUMBER_RE.finditer(text)]


def _parse_number(value: str) -> Fraction:
    cleaned = value.replace(",", "")
    if "." in cleaned:
        whole, decimal = cleaned.split(".", 1)
        sign = -1 if whole.startswith("-") else 1
        whole = whole.lstrip("+-") or "0"
        return sign * Fraction(int(whole) * 10 ** len(decimal) + int(decimal), 10 ** len(decimal))
    return Fraction(int(cleaned), 1)


def _parse_numeric_option(value: str) -> Fraction | None:
    text = value.strip().lower().replace(",", "")
    fraction = re.fullmatch(r"\s*([-+]?\d+)\s*/\s*(\d+)\s*(?:%|percent)?\s*", text)
    if fraction:
        denominator = int(fraction.group(2))
        return Fraction(int(fraction.group(1)), denominator) if denominator else None
    match = re.fullmatch(r"\s*([-+]?\d+(?:\.\d+)?)\s*(?:%|percent)?\s*(?:[a-z₹$€£]+)?\s*", text)
    if not match:
        return None
    return _parse_number(match.group(1))


def _arithmetic_oracle(text: str) -> dict[str, Any] | None:
    matches = list(_ARITHMETIC_RE.finditer(text))
    if not matches or len(_numeric_operands(text)) != 2:
        return None
    match = matches[0]
    left, right = _parse_number(match.group(1)), _parse_number(match.group(3))
    operator = match.group(2).lower().replace("−", "-").replace("×", "*").replace("÷", "/")
    if operator in {"+", "plus"}:
        result = left + right
    elif operator in {"-", "minus"}:
        result = left - right
    elif operator in {"*", "times", "multiplied by"}:
        result = left * right
    elif operator in {"/", "divided by"}:
        if right == 0:
            return {"blocked_reason": "division_by_zero"}
        result = left / right
    else:
        return {"blocked_reason": "unsupported_arithmetic_operator"}
    return _numeric_result("arithmetic", result)


def _percentage_oracle(text: str) -> dict[str, Any] | None:
    of = re.search(rf"({_NUMBER})\s*(?:%|percent)\s+of\s+({_NUMBER})", text)
    if of and len(_numeric_operands(text)) == 2:
        return _numeric_result("percentage", _parse_number(of.group(1)) * _parse_number(of.group(2)) / 100)

    change = re.search(rf"({_NUMBER})\s+(increased|decreased)\s+by\s+({_NUMBER})\s*(?:%|percent)", text)
    if change and len(_numeric_operands(text)) == 2:
        base = _parse_number(change.group(1))
        rate = _parse_number(change.group(3)) / 100
        return _numeric_result("percentage", base * (1 + rate if change.group(2) == "increased" else 1 - rate))

    percent_of = re.search(rf"(?:what|find)\s+(?:is\s+)?(?:the\s+)?(?:percentage|percent)\s+of\s+({_NUMBER})\s+(?:in|of)\s+({_NUMBER})", text)
    if percent_of and len(_numeric_operands(text)) == 2:
        denominator = _parse_number(percent_of.group(2))
        if denominator == 0:
            return {"blocked_reason": "percentage_denominator_zero"}
        return _numeric_result("percentage", _parse_number(percent_of.group(1)) * 100 / denominator)
    return None


def _interest_oracle(text: str) -> dict[str, Any] | None:
    if "interest" not in text or not re.search(r"\b(simple|compound)\s+interest\b", text):
        return None
    match = re.search(
        rf"(?:on|principal\s*(?:is|=)?)\s*(?:rs\.?|₹|\$)?\s*({_NUMBER}).*?"
        rf"(?:at|rate\s*(?:is|=)?)\s*({_NUMBER})\s*(?:%|percent).*?"
        rf"(?:for|time\s*(?:is|=)?)\s*({_NUMBER})\s*(?:years?|yrs?)",
        text,
    )
    if not match or len(_numeric_operands(text)) != 3:
        return None
    principal = _parse_number(match.group(1))
    rate = _parse_number(match.group(2))
    years = _parse_number(match.group(3))
    if years.denominator != 1 or years < 0:
        return {"blocked_reason": "interest_time_must_be_non_negative_integer_years"}
    if "compound" in text:
        interest = principal * ((1 + rate / 100) ** years.numerator - 1)
        kind = "compound_interest"
    else:
        interest = principal * rate * years / 100
        kind = "simple_interest"
    if "amount" in text or "total" in text:
        interest += principal
    return _numeric_result(kind, interest)


def _ratio_oracle(text: str) -> dict[str, Any] | None:
    ratio = _RATIO_RE.search(text)
    if not ratio:
        return None
    operands = _numeric_operands(text)
    if len(operands) != 3:
        return None
    first, second = _parse_number(ratio.group(1)), _parse_number(ratio.group(2))
    if first <= 0 or second <= 0:
        return {"blocked_reason": "ratio_parts_must_be_positive"}
    total_match = re.search(rf"(?:total|sum)\s*(?:is|=|of)?\s*({_NUMBER})", text)
    divide_match = re.search(rf"(?:divide|distribute)\s+({_NUMBER})\s+(?:in|into)\s+(?:the\s+)?ratio", text)
    if total_match:
        total = _parse_number(total_match.group(1))
    elif divide_match:
        total = _parse_number(divide_match.group(1))
    else:
        total = next((number for number in operands if number not in {first, second}), None)
    if total is None:
        return {"blocked_reason": "ratio_total_required"}

    if re.search(r"\b(smaller|smallest|lesser)\b", text):
        selected = min(first, second)
    elif re.search(r"\b(larger|largest|greater)\b", text):
        selected = max(first, second)
    elif re.search(r"\b(second|b|y)\s+(?:part|share|number)?\b", text):
        selected = second
    elif re.search(r"\b(first|a|x)\s+(?:part|share|number)?\b", text):
        selected = first
    else:
        return {"blocked_reason": "ratio_target_part_required"}
    return _numeric_result("ratio", total * selected / (first + second))


def _counting_oracle(text: str) -> dict[str, Any] | None:
    operands = _numeric_operands(text)
    combination = re.search(rf"({_NUMBER})\s*(?:c|choose)\s*({_NUMBER})|choose\s+({_NUMBER})\s+from\s+({_NUMBER})", text)
    if combination and len(operands) == 2:
        if combination.group(1) is not None:
            n, r = _parse_number(combination.group(1)), _parse_number(combination.group(2))
        else:
            r, n = _parse_number(combination.group(3)), _parse_number(combination.group(4))
        if not _non_negative_ints(n, r) or r > n or n > 100:
            return {"blocked_reason": "counting_operands_out_of_bounds"}
        return _numeric_result("counting_combination", Fraction(math.comb(n.numerator, r.numerator)))

    permutation = re.search(rf"({_NUMBER})\s*p\s*({_NUMBER})|arrange\s+({_NUMBER})\s+from\s+({_NUMBER})", text)
    if permutation and len(operands) == 2:
        if permutation.group(1) is not None:
            n, r = _parse_number(permutation.group(1)), _parse_number(permutation.group(2))
        else:
            r, n = _parse_number(permutation.group(3)), _parse_number(permutation.group(4))
        if not _non_negative_ints(n, r) or r > n or n > 100:
            return {"blocked_reason": "counting_operands_out_of_bounds"}
        return _numeric_result("counting_permutation", Fraction(math.perm(n.numerator, r.numerator)))

    bounded = re.search(rf"(?:from|between)\s+({_NUMBER})\s+(?:to|and)\s+({_NUMBER}).*\binclusive\b", text)
    if bounded and len(operands) == 2 and any(word in text for word in ("integer", "number", "whole")):
        lower, upper = _parse_number(bounded.group(1)), _parse_number(bounded.group(2))
        if lower.denominator != 1 or upper.denominator != 1:
            return {"blocked_reason": "counting_bounds_must_be_integers"}
        return _numeric_result("counting_range", Fraction(abs(upper.numerator - lower.numerator) + 1))
    return None


def _non_negative_ints(*values: Fraction) -> bool:
    return all(value.denominator == 1 and value >= 0 for value in values)


def _clock_oracle(text: str) -> dict[str, Any] | None:
    if "angle" not in text:
        return None
    match = _CLOCK_RE.search(text)
    if not match or len(_numeric_operands(text)) != 2:
        return None
    hour, minute = int(match.group(1)), int(match.group(2))
    if not 1 <= hour <= 12 or not 0 <= minute <= 59:
        return {"blocked_reason": "invalid_clock_time"}
    hour_angle = Fraction((hour % 12) * 30, 1) + Fraction(minute, 2)
    minute_angle = Fraction(minute * 6, 1)
    smaller = abs(hour_angle - minute_angle)
    smaller = min(smaller, Fraction(360) - smaller)
    result = Fraction(360) - smaller if "reflex" in text else smaller
    return _numeric_result("clock_angle", result)


def _exact_key(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value).strip().casefold()
    return _text(value).casefold()
