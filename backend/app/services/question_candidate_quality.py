"""Bounded, deterministic quality checks for recovered question candidates.

This module is deliberately a review-queue producer, not a publisher.  It
checks the shape and completeness of a candidate and records deterministic
signals that a reviewer should inspect.  It never executes candidate code,
asserts that an answer is correct, changes a payload, or grants release
metadata.

The candidate recovery service emits wrapper records with a ``payload`` key;
the public functions also accept a raw normalized payload so focused tooling
can validate one question without loading a bank.
"""

from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
import re
from typing import Any, Iterable, Mapping

from app.services.question_quality import (
    MCQ_TYPES,
    QUESTION_TYPE_SCHEMAS,
    RUBRIC_TYPES,
    validate_structure,
)
from app.services.question_release import digest, normalize_question
from app.services.skill_taxonomy import canonical_domain, canonical_skill_id, is_canonical


SERVICE_VERSION = "question-candidate-quality.v1"
DEFAULT_LIMIT = 1000
MAX_LIMIT = 10000

_EXECUTABLE_TYPES = {"coding", "sql", "debugging"}
_MCQ_TYPES = (set(MCQ_TYPES) - {"behavioral"}) | {"mcq", "aptitude", "logical", "reasoning", "verbal", "pseudocode"}
_KNOWN_TYPES = set(QUESTION_TYPE_SCHEMAS) | _MCQ_TYPES | {"hr", "short_answer"}
_DIFFICULTIES = {"easy", "medium", "hard"}
_OPTION_PLACEHOLDER = re.compile(r"^option\s+(?:[a-j]|[1-9]|10)$", re.IGNORECASE)
_WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9'_-]*")
_VAGUE_PROMPT = re.compile(
    r"\b(best|appropriate|suitable|usually|generally|typically|most likely|proper)\b",
    re.IGNORECASE,
)
_MULTI_ANSWER_PROMPT = re.compile(
    r"\b(select all|select more than one|multiple answers|all that apply)\b",
    re.IGNORECASE,
)
_WEAK_TEXT = re.compile(r"^(?:n/?a|none|tbd|todo|see above|answer(?: is)?|solution)$", re.IGNORECASE)


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _nonempty(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, dict, set)):
        return bool(value)
    return True


def _unwrap(candidate: Mapping[str, Any]) -> tuple[dict[str, Any], Mapping[str, Any]]:
    """Return a copy of the payload and the immutable wrapper metadata."""
    raw_payload = candidate.get("payload")
    if isinstance(raw_payload, Mapping):
        return dict(raw_payload), candidate
    return dict(candidate), candidate


def _issue(code: str, severity: str, detail: str, *, field: str | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {"code": code, "severity": severity, "detail": detail}
    if field:
        result["field"] = field
    return result


def _candidate_identity(payload: Mapping[str, Any], wrapper: Mapping[str, Any]) -> tuple[str, str]:
    candidate_id = wrapper.get("candidate_id") or payload.get("candidate_id") or payload.get("id")
    candidate_id = str(candidate_id or "unknown")
    fingerprint = wrapper.get("fingerprint") or payload.get("content_fingerprint")
    if not isinstance(fingerprint, str) or not fingerprint:
        try:
            fingerprint = digest(dict(payload))
        except (TypeError, ValueError):
            fingerprint = sha256(
                json.dumps(dict(payload), sort_keys=True, default=str, separators=(",", ":"))
                .encode("utf-8")
            ).hexdigest()
    return candidate_id, fingerprint


def _case_sources(payload: Mapping[str, Any], *, hidden: bool) -> tuple[list[Any], list[dict[str, Any]]]:
    """Return cases and alias conflicts without reconciling conflicting data."""
    primary_name = "hidden_test_cases" if hidden else "test_cases"
    legacy_name = "hidden_testcases" if hidden else "testcases"
    primary = payload.get(primary_name)
    legacy = payload.get(legacy_name)
    issues: list[dict[str, Any]] = []
    if primary is not None and legacy is not None and primary != legacy:
        issues.append(_issue(
            "conflicting_case_aliases",
            "error",
            f"{primary_name} and {legacy_name} contain different case sets",
            field=primary_name,
        ))
    cases = primary if primary is not None else legacy
    if cases is None:
        return [], issues
    if not isinstance(cases, list):
        issues.append(_issue("invalid_case_collection", "error", f"{primary_name} must be a list", field=primary_name))
        return [], issues
    return cases, issues


def _validate_cases(payload: Mapping[str, Any], *, hidden: bool) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    cases, issues = _case_sources(payload, hidden=hidden)
    field = "hidden_test_cases" if hidden else "test_cases"
    checked: list[dict[str, Any]] = []
    expected_keys = ("expected", "expected_output") if hidden else ("expected", "expected_output", "output")
    for index, case in enumerate(cases):
        if not isinstance(case, Mapping):
            issues.append(_issue("invalid_hidden_case" if hidden else "invalid_test_case", "error", f"case {index} is not an object", field=field))
            continue
        if "input" not in case or case.get("input") is None:
            issues.append(_issue("missing_case_input", "error", f"case {index} has no input", field=field))
        present_expected = [key for key in expected_keys if key in case]
        if not present_expected:
            issues.append(_issue("missing_expected_output", "error", f"case {index} has no expected output", field=field))
        if "expected" in case and "expected_output" in case and case["expected"] != case["expected_output"]:
            issues.append(_issue("conflicting_expected_output", "error", f"case {index} has conflicting expected values", field=field))
        checked.append({"index": index, "has_input": "input" in case and case.get("input") is not None, "expected_keys": present_expected})
    return checked, issues


def _option_values(options: Any) -> tuple[list[str], list[dict[str, Any]], dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    evidence: dict[str, Any] = {"count": 0, "duplicate_text": False, "placeholder_text": False}
    if not isinstance(options, list):
        return [], [_issue("invalid_options", "error", "options must be an ordered list of choices", field="options")], evidence
    evidence["count"] = len(options)
    if not 2 <= len(options) <= 10:
        issues.append(_issue("invalid_options", "error", "options must contain between 2 and 10 choices", field="options"))
    values: list[str] = []
    marked = 0
    for index, option in enumerate(options):
        if isinstance(option, str):
            value = option.strip()
        elif isinstance(option, Mapping):
            value = str(option.get("text") or "").strip()
            if "is_correct" in option and type(option["is_correct"]) is not bool:
                issues.append(_issue("invalid_options", "error", f"option {index} has a non-boolean is_correct marker", field="options"))
            if option.get("is_correct") is True:
                marked += 1
        else:
            value = ""
        if not value:
            issues.append(_issue("invalid_options", "error", f"option {index} has no text", field="options"))
        values.append(value)
    normalized = [value.casefold() for value in values if value]
    if len(normalized) != len(set(normalized)):
        evidence["duplicate_text"] = True
        issues.append(_issue("invalid_options", "error", "options contain duplicate text", field="options"))
    if values and all(_OPTION_PLACEHOLDER.fullmatch(value) for value in values):
        evidence["placeholder_text"] = True
        issues.append(_issue("invalid_options", "error", "options are placeholder labels", field="options"))
    if marked > 1:
        issues.append(_issue("ambiguous_answer_key", "error", "more than one option is marked correct", field="options"))
    evidence["marked_correct_count"] = marked
    return values, issues, evidence


def _validate_answer_key(payload: Mapping[str, Any], options: list[str], option_issues: list[dict[str, Any]]) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    if not options:
        issues.append(_issue("missing_answer_key", "error", "an answer key cannot be checked without valid options", field="correct_index"))
        return issues
    keys: list[int] = []
    correct_index = payload.get("correct_index")
    if correct_index is not None:
        if type(correct_index) is not int or not 0 <= correct_index < len(options):
            issues.append(_issue("invalid_answer_key", "error", "correct_index is outside the option range", field="correct_index"))
        else:
            keys.append(correct_index)
    answer = payload.get("correct_answer")
    if isinstance(answer, str) and answer.strip():
        matches = [index for index, value in enumerate(options) if value == answer.strip()]
        if len(matches) != 1:
            issues.append(_issue("invalid_answer_key", "error", "correct_answer does not identify exactly one option", field="correct_answer"))
        else:
            keys.append(matches[0])
    elif answer is not None and type(answer) is not int:
        issues.append(_issue("invalid_answer_key", "error", "correct_answer must be option text or an integer paired with correct_index", field="correct_answer"))
    elif type(answer) is int and (correct_index is None or answer != correct_index):
        issues.append(_issue("ambiguous_answer_key", "error", "integer correct_answer conflicts with correct_index", field="correct_answer"))
    if not keys:
        issues.append(_issue("missing_answer_key", "error", "no answer key identifies an option", field="correct_answer"))
    elif len(set(keys)) != 1:
        issues.append(_issue("ambiguous_answer_key", "error", "correct_index and correct_answer identify different options", field="correct_answer"))
    return issues


def _explanation_and_hints(payload: Mapping[str, Any], qtype: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    solution = payload.get("solution")
    solution_explanation = solution.get("explanation") if isinstance(solution, Mapping) else None
    explanation = payload.get("explanation") or solution_explanation
    explanation_required = qtype not in {"coding", "sql", "debugging"}
    if not _text(explanation):
        issues.append(_issue("missing_explanation", "error" if explanation_required else "warning", "no learner-facing explanation is present", field="explanation"))
    else:
        words = _WORD.findall(str(explanation))
        if len(words) < 8 or _WEAK_TEXT.fullmatch(str(explanation).strip()):
            issues.append(_issue("weak_explanation", "warning", "explanation is too short or generic for independent review", field="explanation"))

    raw_hints = payload.get("hints")
    hints: list[str] = []
    if not isinstance(raw_hints, list) or not raw_hints:
        issues.append(_issue("weak_hints", "warning", "progressive hints are missing", field="hints"))
    else:
        for index, hint in enumerate(raw_hints):
            if isinstance(hint, str):
                text = hint.strip()
            elif isinstance(hint, Mapping):
                text = str(hint.get("text") or hint.get("hint") or hint.get("explanation") or "").strip()
            else:
                text = ""
            if not text:
                issues.append(_issue("weak_hints", "warning", f"hint {index} has no instructional text", field="hints"))
            hints.append(text)
        usable = [hint.casefold() for hint in hints if hint]
        if len(usable) < 2:
            issues.append(_issue("weak_hints", "warning", "fewer than two progressive hints are available", field="hints"))
        if len(usable) != len(set(usable)):
            issues.append(_issue("weak_hints", "warning", "hints repeat instead of progressing", field="hints"))
        answer = payload.get("correct_answer")
        if isinstance(answer, str) and answer.strip() and any(hint.casefold() == answer.strip().casefold() for hint in hints):
            issues.append(_issue("premature_answer_disclosure", "warning", "a hint directly reveals the answer text", field="hints"))
        code = solution.get("code") if isinstance(solution, Mapping) else solution if isinstance(solution, str) else ""
        if isinstance(code, str) and len(code.strip()) >= 40 and any(code.strip() in hint for hint in hints):
            issues.append(_issue("premature_answer_disclosure", "warning", "a hint embeds the reference solution", field="hints"))
    return issues, {"explanation_present": _text(explanation), "hint_count": len(hints), "progressive_hint_count": len(set(h.casefold() for h in hints if h))}


def _mapping_check(payload: Mapping[str, Any], wrapper: Mapping[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    mapping = wrapper.get("mapping") if isinstance(wrapper.get("mapping"), Mapping) else payload.get("mapping")
    mapping = mapping if isinstance(mapping, Mapping) else {}
    raw_skill = wrapper.get("canonical_skill_id") or mapping.get("canonical_skill_id") or payload.get("skill_id") or payload.get("skill")
    canonical = canonical_skill_id(str(raw_skill)) if raw_skill else None
    issues: list[dict[str, Any]] = []
    if not canonical or not is_canonical(canonical):
        issues.append(_issue("invalid_skill_mapping", "error", "candidate has no canonical skill taxonomy identifier", field="canonical_skill_id"))
    raw_domain = mapping.get("domain") or wrapper.get("domain")
    derived_domain = canonical_domain(canonical) if canonical else None
    if raw_domain and derived_domain and str(raw_domain) != derived_domain:
        issues.append(_issue("invalid_skill_mapping", "error", "mapped domain conflicts with canonical skill domain", field="domain"))
    result = {
        "canonical_skill_id": canonical,
        "canonical_domain": derived_domain,
        "concept_id_present": _nonempty(mapping.get("concept_id") or wrapper.get("concept_id") or payload.get("concept_id")),
        "pattern_present": _nonempty(mapping.get("pattern") or wrapper.get("pattern") or payload.get("pattern")),
        "lesson_present": _nonempty(mapping.get("lesson_slug") or wrapper.get("lesson_slug")),
        "assessment_family_present": _nonempty(mapping.get("assessment_family") or wrapper.get("assessment_family")),
    }
    for key, label in (("concept_id_present", "concept_id"), ("pattern_present", "pattern"), ("lesson_present", "lesson_slug"), ("assessment_family_present", "assessment_family")):
        if not result[key]:
            issues.append(_issue("missing_mapping", "warning", f"{label} mapping is missing", field=label))
    return result, issues


def _ambiguity_check(payload: Mapping[str, Any], qtype: str, answer_key_issues: list[dict[str, Any]]) -> list[dict[str, Any]]:
    prompt = str(payload.get("question") or payload.get("prompt") or payload.get("text") or "").strip()
    issues: list[dict[str, Any]] = []
    if prompt and _VAGUE_PROMPT.search(prompt):
        issues.append(_issue("ambiguity_review", "warning", "prompt uses a context-dependent qualifier that needs reviewer confirmation", field="question"))
    if qtype in _MCQ_TYPES and _MULTI_ANSWER_PROMPT.search(prompt) and not any(issue["code"] == "ambiguous_answer_key" for issue in answer_key_issues):
        issues.append(_issue("ambiguity_review", "warning", "prompt suggests multiple answers but the payload uses a single-answer format", field="question"))
    return issues


def _stable_unique(issues: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    for issue in issues:
        key = (str(issue.get("code")), str(issue.get("field")), str(issue.get("detail")))
        if key not in seen:
            seen.add(key)
            result.append(issue)
    return result


def validate_candidate(candidate: Mapping[str, Any]) -> dict[str, Any]:
    """Validate one candidate without mutation, execution, or promotion."""
    if not isinstance(candidate, Mapping):
        raise TypeError("candidate must be a mapping")
    payload, wrapper = _unwrap(candidate)
    qtype = str(payload.get("type") or payload.get("question_type") or "").strip().lower()
    candidate_id, fingerprint = _candidate_identity(payload, wrapper)
    issues: list[dict[str, Any]] = []

    if qtype not in _KNOWN_TYPES:
        issues.append(_issue("unsupported_question_type", "error", f"unsupported question type: {qtype or 'missing'}", field="type"))
    structure = validate_structure(payload)
    if not _text(payload.get("question") or payload.get("prompt") or payload.get("text")):
        issues.append(_issue("missing_problem_statement", "error", "problem statement is missing", field="question"))

    if qtype in _MCQ_TYPES:
        options, option_issues, option_evidence = _option_values(payload.get("options"))
        issues.extend(option_issues)
        answer_key_issues = _validate_answer_key(payload, options, option_issues)
        issues.extend(answer_key_issues)
    else:
        options, option_evidence, answer_key_issues = [], {}, []

    visible_cases, visible_case_issues = _validate_cases(payload, hidden=False)
    hidden_cases, hidden_case_issues = _validate_cases(payload, hidden=True)
    if qtype in _EXECUTABLE_TYPES:
        if qtype in {"coding", "sql"} and not hidden_cases:
            issues.append(_issue("missing_hidden_test_cases", "error", "coding and SQL candidates require hidden test cases", field="hidden_test_cases"))
        if not visible_cases and not hidden_cases:
            issues.append(_issue("missing_test_cases", "error", "no executable test cases are present", field="test_cases"))
        issues.extend(visible_case_issues)
        issues.extend(hidden_case_issues)
    elif hidden_case_issues:
        # Hidden cases on non-executable questions are not silently ignored.
        issues.extend(hidden_case_issues)

    if qtype in {"coding", "sql", "system_design"} and not _nonempty(payload.get("constraints")):
        issues.append(_issue("missing_constraints", "error" if qtype == "system_design" else "warning", "explicit constraints are missing", field="constraints"))
    if not _text(payload.get("difficulty")) or str(payload.get("difficulty")).lower() not in _DIFFICULTIES:
        issues.append(_issue("missing_or_invalid_difficulty", "warning", "difficulty must be easy, medium, or hard", field="difficulty"))
    minutes = wrapper.get("estimated_minutes", payload.get("estimated_minutes"))
    if type(minutes) is not int or not 1 <= minutes <= 120:
        issues.append(_issue("missing_estimated_time", "warning", "estimated solving time is missing or outside 1–120 minutes", field="estimated_minutes"))

    explanation_issues, explanation_evidence = _explanation_and_hints(payload, qtype)
    issues.extend(explanation_issues)
    issues.extend(_ambiguity_check(payload, qtype, answer_key_issues))
    mapping, mapping_issues = _mapping_check(payload, wrapper)
    issues.extend(mapping_issues)

    try:
        normalize_question(payload)
        release_schema = {"passed": True, "error": None}
    except (TypeError, ValueError) as exc:
        release_schema = {"passed": False, "error": str(exc)}
        issues.append(_issue("release_schema_invalid", "error", str(exc)))

    issues = _stable_unique(issues)
    blocking = [issue for issue in issues if issue["severity"] == "error"]
    structural = {
        "passed": not blocking,
        "status": "PASS" if not blocking else "INCOMPLETE",
        "quality_structure": structure,
        "release_schema": release_schema,
        "issues": issues,
        "visible_cases_checked": len(visible_cases),
        "hidden_cases_checked": len(hidden_cases),
        "option_evidence": option_evidence,
        "explanation_evidence": explanation_evidence,
    }
    correctness = {
        "status": "NOT_EVALUATED",
        "claim": "none",
        "answer_key_shape_checked": qtype in _MCQ_TYPES,
        "execution_performed": False,
        "independent_solver_evidence": False,
        "human_review_required": True,
        "reason": "structure checks do not establish answer, explanation, or reference-solution correctness",
    }
    queue_priority = "BLOCKING" if blocking else "REVIEW"
    reason_codes = [issue["code"] for issue in issues]
    if "correctness_not_claimed" not in reason_codes:
        reason_codes.append("correctness_not_claimed")
    queue_record = {
        "queue_id": f"question-quality:{candidate_id}:{fingerprint[:16]}",
        "candidate_id": candidate_id,
        "content_fingerprint": fingerprint,
        "status": "OPEN",
        "priority": queue_priority,
        "reason_codes": reason_codes,
        "required_actions": ["independent_correctness_verification", "human_quality_review"],
        "trust_status": "UNVERIFIED",
        "serving_status": "QUARANTINED",
        "promotion_allowed": False,
    }
    return {
        "service_version": SERVICE_VERSION,
        "candidate_id": candidate_id,
        "content_fingerprint": fingerprint,
        "question_type": qtype,
        "structural": structural,
        "correctness": correctness,
        "mapping": mapping,
        "issues": issues,
        "review_queue_record": queue_record,
        "release": {
            "release_eligible": False,
            "promotion_allowed": False,
            "trust_status": "UNVERIFIED",
            "serving_status": "QUARANTINED",
            "reason": "quality validator never promotes candidates",
        },
    }

def validate_candidates(candidates: Iterable[Mapping[str, Any]], *, limit: int = DEFAULT_LIMIT) -> dict[str, Any]:
    """Validate at most ``limit`` candidates in input order.

    The bound is intentional: callers can run deterministic review-queue
    batches without loading or mutating the generated bank.  No result from
    this function is a release decision.
    """
    if type(limit) is not int or not 1 <= limit <= MAX_LIMIT:
        raise ValueError(f"limit must be an integer between 1 and {MAX_LIMIT}")
    records: list[dict[str, Any]] = []
    queue: list[dict[str, Any]] = []
    issue_counts: Counter[str] = Counter()
    truncated = False
    iterator = iter(candidates)
    for _ in range(limit):
        try:
            candidate = next(iterator)
        except StopIteration:
            break
        result = validate_candidate(candidate)
        records.append(result)
        queue.append(result["review_queue_record"])
        issue_counts.update(issue["code"] for issue in result["issues"])
    else:
        try:
            next(iterator)
            truncated = True
        except StopIteration:
            pass
    return {
        "service_version": SERVICE_VERSION,
        "deterministic": True,
        "processed": len(records),
        "limit": limit,
        "truncated": truncated,
        "records": records,
        "review_queue": queue,
        "summary": {
            "processed": len(records),
            "structurally_complete": sum(1 for record in records if record["structural"]["passed"]),
            "structurally_incomplete": sum(1 for record in records if not record["structural"]["passed"]),
            "review_queue_records": len(queue),
            "promotion_allowed": 0,
            "release_eligible": 0,
            "issue_counts": dict(sorted(issue_counts.items())),
        },
        "correctness_policy": "NOT_EVALUATED; independent solver/compiler evidence and human review are required",
        "promotion_policy": "UNVERIFIED + QUARANTINED; this service cannot promote",
    }
