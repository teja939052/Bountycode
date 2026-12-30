"""Bounded, deterministic answer verification for non-coding questions.

This module is deliberately smaller than a general question solver.  It only
accepts self-contained multiple-choice records for which an independent oracle
can be evaluated without an LLM, network access, source metadata, or bank
mutation.  A successful record is evidence about the exact current payload;
it is not a trust-state transition.

Supported oracles are anchored, self-contained quantitative problem forms.
A stored expected answer is not independent evidence. It may corroborate a
computed answer but cannot substitute for one. Output contains no option keys.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from fractions import Fraction
import hashlib
import json
import math
import re
from typing import Any


SERVICE_VERSION = "question-independent-verifier.v2"

# Bounded decimal / grouped integer operands; no eval or arbitrary expressions.
_NUMBER = r"[-+]?(?:\d{1,3}(?:,\d{3}){1,3}|\d{1,12}(?:\.\d{1,8})?)"
_CURRENCY = r"(?:rs\.?\s*|₹\s*)?"
_PREFIX = re.compile(r"^(?:(?:practice problem|sample quantitative question|quantitative practice question) \d{1,6}:\s*|\((?:si|ci|simple interest|hcf|lcm|discount|geometry|time & work|average speed)\)\s*)")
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
    if exact_oracle is not None and "blocked_reason" in exact_oracle:
        return _blocked(record, str(exact_oracle["blocked_reason"]))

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
    if exact_oracle is not None:
        oracles.append(exact_oracle)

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

    if type(raw_answer) is int:
        # The canonical schema permits an integer alias only when paired with
        # an identical explicit index. Never reinterpret it as option text.
        if index is None or raw_answer != index:
            return None, "declared_answer_fields_conflict"
    elif raw_answer is not None:
        answer = _exact_key(raw_answer)
        matches = [i for i, option in enumerate(options) if option is not None and _exact_key(option) == answer]
        if len(matches) != 1:
            return None, "declared_answer_not_one_unique_option"
        if index is not None and index != matches[0]:
            return None, "declared_answer_fields_conflict"
        index = matches[0]

    marked = [i for i, raw in enumerate(payload.get("options", []))
              if isinstance(raw, Mapping) and raw.get("is_correct") is True]
    if marked and (len(marked) != 1 or index != marked[0]):
        return None, "declared_answer_fields_conflict"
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
        parsed = _parse_numeric_option(option or "", str(oracle.get("unit", "")))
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
    # The published evidence ledger must not reveal either answer-key index.
    if declared_index == oracle_index:
        return {"kind": kind, "status": "passed"}
    return {
        "kind": kind,
        "status": "failed",
        "blocked_reason": "declared_answer_disagrees_with_deterministic_oracle",
    }


def _numeric_result(kind: str, value: Fraction, unit: str = "") -> dict[str, Any]:
    return {"kind": kind, "expected": value, "unit": unit}


def _parse_number(value: str) -> Fraction:
    return Fraction(value.replace(",", ""))


_UNIT_SUFFIXES = {
    "": r"",
    "percent": r"%|percent",
    "money": r"rs\.?|₹|rupees?",
    "distance": r"km|kilomet(?:er|re)s?",
    "speed": r"km/h|kmph|kph",
    "days": r"days?",
    "seconds": r"s|sec(?:ond)?s?",
    "degrees": r"°|degrees?",
    "jobs": r"jobs?",
}


def _parse_numeric_option(value: str, unit: str) -> Fraction | None:
    text = value.strip().lower()
    if unit == "money":
        text = re.sub(r"^(?:rs\.?|₹)\s*", "", text)
    suffix = _UNIT_SUFFIXES.get(unit, "")
    if suffix:
        text = re.sub(rf"\s*(?:{suffix})$", "", text).strip()
    number = re.fullmatch(_NUMBER, text)
    if number:
        return _parse_number(number.group())
    fraction = re.fullmatch(r"([-+]?\d{1,12})\s*/\s*(\d{1,12})", text)
    if fraction and int(fraction[2]):
        return Fraction(int(fraction[1]), int(fraction[2]))
    return None


def _numeric_oracle(prompt: str) -> dict[str, Any] | None:
    # Full-match grammars deliberately reject additional clauses, unspecified
    # rounding, unknown units, placeholder snippets, and compound tasks.
    if not prompt or len(prompt) > 600:
        return None
    text = " ".join(prompt.lower().replace("–", "-").replace("—", "-").split())
    text = _PREFIX.sub("", text, count=1).rstrip("?.:")
    n = rf"({_NUMBER})"
    money = _CURRENCY + n

    def match(pattern: str):
        return re.fullmatch(pattern, text)

    def result(kind: str, x: Fraction, unit: str = ""):
        return _numeric_result(kind, x, unit)

    def nums(m):
        return tuple(_parse_number(v) for v in m.groups())

    def invalid(reason="operands_out_of_bounds"):
        return {"blocked_reason": reason}

    m = match(rf"(?:what is|calculate|find) {n} *(\+|−|-|×|\*|÷|/|plus|minus|times|multiplied by|divided by) *{n}")
    if m:
        a, b = _parse_number(m[1]), _parse_number(m[3])
        op = m[2]
        if op in {"+", "plus"}:
            return result("arithmetic", a + b)
        if op in {"-", "−", "minus"}:
            return result("arithmetic", a - b)
        if op in {"×", "*", "times", "multiplied by"}:
            return result("arithmetic", a * b)
        return result("arithmetic", a / b) if b else invalid("division_by_zero")

    m = match(rf"(?:what is|calculate|find) {n} *(?:%|percent) of {n}")
    if m:
        a, b = nums(m)
        return result("percentage", a * b / 100)
    m = match(rf"(?:what is|calculate|find) {n} (increased|decreased) by {n} *(?:%|percent)")
    if m:
        a, b = _parse_number(m[1]), _parse_number(m[3])
        return result("percentage", a * (1 + b / 100 if m[2] == "increased" else 1 - b / 100))
    m = match(rf"a price rises from {n} to {n}\. what is the percentage increase")
    if m:
        a, b = nums(m)
        return result("percentage_change", (b - a) * 100 / a, "percent") if 0 < a <= b else invalid()
    m = match(rf"if {n}% of a number is {n}, what is {n}% of (?:the same|the) number")
    if m:
        a, b, c = nums(m)
        return result("inverse_percentage", b * c / a) if a > 0 else invalid()
    m = match(rf"the price of an item is first (increased|decreased) by {n}% and then (increased|decreased) by {n}%\. the net change in price is")
    if m:
        a, b = _parse_number(m[2]), _parse_number(m[4])
        if not (0 <= a <= 100 and 0 <= b <= 100):
            return invalid()
        return result("successive_percentage", 100 * ((1 + (a if m[1] == "increased" else -a) / 100) * (1 + (b if m[3] == "increased" else -b) / 100) - 1), "percent")

    for pattern in (
        rf"a shopkeeper buys an item for {money} and wants a {n}% profit\. what should the selling price be",
        rf"a shopkeeper buys an item for {money} and sells it at {n}% profit\. what is the selling price",
        rf"a shopkeeper buys an article for {money} and sells it at a profit of {n}%\. the selling price is",
    ):
        m = match(pattern)
        if m:
            a, b = nums(m)
            return result("selling_price", a * (1 + b / 100), "money") if a > 0 and b >= 0 else invalid()
    m = match(rf"if the cost price of {n} articles equals the selling price of {n} articles, find the profit percentage")
    if m:
        a, b = nums(m)
        return result("profit_percentage", (a / b - 1) * 100, "percent") if a >= b > 0 and _integer(a, b) else invalid()
    m = match(rf"a shirt marked at {money} is sold with two successive discounts of {n}% and {n}%\. the price paid is")
    if m:
        a, b, c = nums(m)
        return result("successive_discount", a * (1 - b / 100) * (1 - c / 100), "money") if a > 0 and 0 <= b <= 100 and 0 <= c <= 100 else invalid()

    m = match(rf"(?:(?:find the )?(simple|compound) interest on {money} at {n}% (?:per annum )?for {n} years?(?: is)?)")
    if m:
        a, rate, years = tuple(_parse_number(v) for v in m.groups()[1:])
        if a < 0 or rate < 0 or not _integer(years) or not 0 <= years <= 100:
            return invalid()
        if m[1] == "simple":
            return result("simple_interest", a * rate * years / 100, "money")
        # Compound interest requires explicit compounding frequency.
        return invalid("compounding_frequency_not_specified")
    m = match(rf"divide {money} in the ratio {n}:{n}\. (?:what is|find) the (larger|smaller) share")
    if m:
        a,b,c = tuple(_parse_number(v) for v in m.groups()[:3])
        if min(a,b,c) <= 0:
            return invalid()
        return result("ratio", a * (max(b,c) if m[4] == "larger" else min(b,c)) / (b+c), "money")
    m = match(rf"{money} is divided between a and b in the ratio {n}:{n}\. ([ab])'s share is")
    if m:
        a,b,c = tuple(_parse_number(v) for v in m.groups()[:3])
        return result("ratio_share", a * (b if m[4] == "a" else c) / (b+c), "money") if min(a,b,c) > 0 else invalid()

    m = match(r"what is the average of ([-+]?\d{1,12}(?:\.\d{1,8})?(?:, [-+]?\d{1,12}(?:\.\d{1,8})?){1,19})")
    if m:
        values = [_parse_number(v) for v in m[1].split(", ")]
        return result("average", sum(values, Fraction()) / len(values))
    m = match(rf"the average of {n} numbers is {n}\. if one of them, {n}, is replaced by {n}, the new average is")
    if m:
        a,b,c,d = nums(m)
        return result("average_replacement", (a*b-c+d)/a) if a > 0 and _integer(a) else invalid()
    m = match(rf"a does a job in {n} days, b in {n} days\. together, how many jobs in {n} days")
    if m:
        a,b,c = nums(m)
        return result("work_completed", c/a+c/b, "jobs") if min(a,b) > 0 and c >= 0 else invalid()
    for pattern in (
        rf"a finishes a job in {n} days, b in {n} days\. working together, in how many days do they finish one job",
        rf"a can finish a job in {n} days and b can finish it in {n} days\. working together, they finish it in",
        rf"a completes a job in {n} days, b in {n} days\. working together, they finish in",
    ):
        m = match(pattern)
        if m:
            a,b = nums(m)
            return result("combined_work", a*b/(a+b), "days") if min(a,b) > 0 else invalid()
    m = match(rf"a train travels at {n} km/h for {n} hours\. how far does it travel")
    if m:
        a,b = nums(m)
        return result("distance", a*b, "distance") if min(a,b) >= 0 else invalid()
    m = match(rf"a train travels {n} km in {n} hours\. what is its speed in km/h")
    if m:
        a,b = nums(m)
        return result("speed", a/b, "speed") if a >= 0 and b > 0 else invalid()
    m = match(rf"a car goes from p to q at {n} km/h and returns along the same road at {n} km/h\. the average speed for the whole trip is")
    if m:
        a,b = nums(m)
        return result("round_trip_speed", 2*a*b/(a+b), "speed") if min(a,b) > 0 else invalid()
    m = match(rf"two trains of lengths {n} m and {n} m run in opposite directions at {n} km/h and {n} km/h\. they take how many seconds to cross each other completely")
    if m:
        a,b,c,d = nums(m)
        return result("opposite_trains", (a+b)*Fraction(18,5)/(c+d), "seconds") if min(a,b,c,d) > 0 else invalid()
    m = match(rf"how many ways can you choose {n} from {n}")
    if m:
        r,n_total = nums(m)
        return result("counting_combination", Fraction(math.comb(int(n_total),int(r)))) if _integer(r,n_total) and 0 <= r <= n_total <= 100 else invalid()
    m = match(r"(?:what is|find) the (smaller|reflex) angle between the hands of a clock at (\d{1,2}):(\d{2})")
    if m:
        h, mn = int(m[2]), int(m[3])
        if not 1 <= h <= 12 or not 0 <= mn <= 59:
            return invalid("invalid_clock_time")
        a = abs(Fraction((h%12)*30) + Fraction(mn,2) - mn*6)
        a = min(a, 360-a)
        return result("clock_angle", 360-a if m[1] == "reflex" else a, "degrees")
    return None


def _integer(*values: Fraction) -> bool:
    return all(value.denominator == 1 for value in values)


def _exact_key(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value).strip().casefold()
    return _text(value).casefold()
