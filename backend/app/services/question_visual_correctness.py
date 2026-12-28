"""Fail-closed visual correctness evidence for the materialized question bank.

The visual binding service decides whether a question has an execution-backed
trace or a bounded conceptual model. This module is the evidence gate around
that decision. It replays execution-backed requests through the existing
deterministic visualization engines, checks the ordered steps and provenance,
and independently checks that the selected concept and visible input came from
the question payload.

Conceptual models are intentionally a separate lane. They are useful static
explanations, but they are never reported as runtime execution and never pass
the question-bound verification status. This module only emits evidence and a
review queue; it does not mutate content, trust, publication state, or any
database.
"""

from __future__ import annotations

from collections import Counter
import hashlib
import json
import re
from typing import Any, Iterable, Mapping

from app.services.question_release_readiness import (
    EXPECTED_MATERIALIZED_COUNT,
    load_materialized_candidates,
)
from app.services.question_visual_binding import bind_question_visualization
from app.services.question_visualization import build_visualization


SERVICE_VERSION = "question-visual-correctness.v2"
ARTIFACT_VERSION = "question-visual-correctness-artifact.v2"

_NUMBER_RE = re.compile(r"(?<![A-Za-z])[-+]?\d+(?:\.\d+)?(?![A-Za-z])")
_WORD_RE = re.compile(r"[a-z0-9]+")
_SECRET_MARKERS = (
    "answer",
    "correct",
    "expected",
    "hidden",
    "private",
    "solution",
    "testcase",
)
_GENERIC_CONCEPT_WORDS = frozenset(
    {
        "practice", "general", "basic", "basics", "easy", "medium", "hard",
        "learning", "programming", "problem", "problems", "operation",
        "operations", "return", "value", "values", "questions", "question",
        "transform", "solve", "solving", "unknown",
    }
)
_IGNORED_PATTERN_WORDS = frozenset(
    {
        "dsa", "aptitude", "reasoning", "sql", "dbms", "os", "networking",
        "coding", "pseudocode", "computational", "thinking", "select", "model",
        "state", "walkthrough", "invariant", "formula", "ladder", "constraint",
        "map", "relational", "operation", "systems", "system", "evidence",
        "lens", "framework", "flow", "decomposition", "timeline", "packet",
        "machine",
    }
)

# Lexical anchors never choose an engine; the canonical binding and
# build_visualization call remain authoritative for that.
_PATTERN_ANCHORS: dict[str, tuple[str, ...]] = {
    "dsa.two_pointers": ("two pointer", "two sum", "two-sum", "pair sum", "k-sum", "number of pairs", "subarray product", "move zeroes", "merge sorted array", "4sum", "remove element", "sort colors", "sort array by parity", "reverse the array", "pair sums"),
    "dsa.two_pointers_story": ("two pointer", "two sum", "two-sum", "pair sum", "k-sum", "number of pairs", "subarray product", "move zeroes", "merge sorted array", "4sum", "remove element", "sort colors", "sort array by parity", "reverse the array", "pair sums"),
    "dsa.sliding_window": ("sliding window", "fixed window", "longest subarray", "window", "substring", "anagram", "minimum window", "palindromic substring", "repeated substring"),
    "dsa.sliding_window_story": ("sliding window", "fixed window", "longest subarray", "window", "substring", "anagram", "minimum window", "palindromic substring", "repeated substring"),
    "dsa.prefix_sum": ("prefix sum", "range sum", "subarray sum"),
    "dsa.kadane": ("kadane", "maximum subarray"),
    "dsa.binary_search": ("binary search", "lower bound", "search in sorted"),
    "dsa.linear_search": ("linear search", "index of", "return the index", "if absent"),
    "dsa.bit_manipulation": ("bit manipulation", "bitwise", "set bit", "count bits", "xor"),
    "dsa.bitwise_xor": ("xor", "bitwise", " ^ "),
    "dsa.power_of_two": ("power of two", "power of 2"),
    "dsa.primality": ("is prime", "prime number", "primality"),
    "dsa.number_palindrome": ("palindrome", "same forwards", "same forward"),
    "dsa.dp.coin_change": ("coin change", "minimum coins"),
    "dsa.dp.knapsack": ("knapsack", "0/1 knapsack", "0_1 knapsack"),
    "dsa.dp.lis": ("longest increasing subsequence", "lis"),
    "dsa.dp.fibonacci": ("fibonacci", "previous two", "sum of the previous"),
    "dsa.dp.stairs": ("climbing stairs", "climb stairs", "stairs"),
    "dsa.graphs.bfs": ("breadth first", "bfs"),
    "dsa.graphs.dfs": ("depth first", "dfs"),
    "dsa.trees.traversal": ("tree traversal", "inorder", "preorder", "postorder"),
    "dsa.trees.bst_insert": ("binary search tree", "bst", "validate binary search tree", "tree"),
    "aptitude.interest": ("simple interest", "interest"),
    "aptitude.compound_interest": ("compound interest"),
    "aptitude.percent_of": ("% of", "percentage of", "percent of"),
    "aptitude.percent_change": ("percentage increase", "percentage decrease", "percentage change", "percent change"),
    "aptitude.profit_loss_amount": ("profit", "selling price", "cost price"),
    "aptitude.profit_loss": ("profit", "loss"),
    "aptitude.average": ("average", "averages"),
    "aptitude.average_of": ("average of", "average"),
    "aptitude.time_work": ("time and work", "time & work", "combined work", "finish a work", "can do a work", "days"),
    "aptitude.speed_distance": ("speed and distance", "speed & distance", "relative speed", "train travels"),
    "aptitude.distance": ("speed", "km/h", "distance", "travels at"),
    "aptitude.ratio": ("ratio", "proportion"),
    "aptitude.ratio_larger_share": ("larger share", "smaller share"),
    "aptitude.probability": ("probability"),
    "aptitude.discount": ("discount", "marked price"),
    "aptitude.reverse_percent": ("reverse percentage", "original price"),
    "aptitude.remainder": ("remainder", "dividend"),
    "aptitude.divisibility": ("divisibility", "divisible"),
    "reasoning.clock": ("angle between", "clock hands"),
    "reasoning.set_union": ("union", "only a", "only b"),
    "reasoning.code_shift": ("alphabet shift", "letter position"),
    "reasoning.seating": ("seating", "sit in a row"),
    "reasoning.series": ("number series", "arithmetic series"),
    "reasoning.direction_sense": ("direction", "displacement"),
    "reasoning.ranking": ("rank", "ranking"),
    "reasoning.syllogisms": ("syllogism", "all a are b"),
    "reasoning.syllogism_story": ("syllogism", "all a", "all b", "conclusion"),
    "reasoning.pattern_story": ("series", "analogy", "pattern", "code"),
    "reasoning.constraint_map": ("constraint", "clue", "arrangement", "logic"),
    "reasoning.seating_story": ("seating", "arrangement", "sit in a row", "circular"),
    "reasoning.direction_story": ("direction", "north", "south", "east", "west"),
    "reasoning.ranking_story": ("rank", "ranking", "position"),
    "reasoning.set_story": ("union", "intersection", "only a", "venn"),
    "dsa.graph_story": ("graph", "bfs", "dfs", "dijkstra", "shortest path", "topological", "union find"),
    "dsa.tree_story": ("tree", "bst", "binary tree", "traversal", "inorder", "preorder", "postorder", "heap"),
    "dsa.stack_queue_story": ("stack", "queue", "push", "pop", "enqueue", "dequeue", "monotonic"),
    "dsa.recursion_story": ("recursion", "recursive", "backtracking", "call stack"),
    "dsa.recursion.call_stack": ("recursion", "recursive", "backtracking", "call stack", "invert binary tree"),
    "dsa.dynamic_programming_story": ("dynamic programming", "knapsack", "fibonacci", "coin change", "climbing stairs", "memo", "rob", "adjacent houses"),
    "dsa.greedy_story": ("greedy", "interval", "activity selection", "minimum spanning"),
    "dsa.binary_search_story": ("binary search", "lower bound", "search in sorted"),
    "dsa.sorting_story": ("sort", "sorting", "merge sort", "quick sort", "selection sort", "bubble sort"),
    "dsa.string_story": ("string", "substring", "palindrome", "trie", "pattern matching"),
    "dsa.bit_story": ("bit", "32-bit", "xor", "binary", "overflow signed 32-bit"),
    "dsa.invariant_walkthrough": ("array", "algorithm", "invariant", "data structure", "complexity"),
    "aptitude.percent_story": ("percent", "percentage", "profit", "loss", "discount"),
    "aptitude.ratio_story": ("ratio", "proportion", "partnership"),
    "aptitude.average_story": ("average", "mean"),
    "aptitude.speed_story": ("speed", "distance", "train", "average speed"),
    "aptitude.work_story": ("time and work", "work", "pipes", "efficiency"),
    "aptitude.interest_story": ("interest", "principal", "compound"),
    "aptitude.probability_story": ("probability", "permutation", "combination", "counting"),
    "aptitude.number_story": ("number system", "remainder", "divisibility", "hcf", "lcm", "prime"),
    "aptitude.series_story": ("series", "sequence", "progression", "next number"),
    "aptitude.constraint_story": ("clock", "calendar", "age", "mixture", "alligation", "equation"),
    "sql.join_story": ("join", "relation", "foreign key", "inner join", "left join"),
    "sql.aggregate_story": ("group by", "having", "aggregate", "count", "sum", "avg", "how many", "each department", "employees"),
    "sql.window_story": ("window", "over(", "rank", "row number", "partition"),
    "verbal.vocabulary_story": ("synonym", "antonym", "vocabulary", "meaning", "diligent", "significant", "important", "fill", "blank", "sentence"),
    "verbal.grammar_story": ("grammar", "sentence", "agreement", "tense", "error", "fill"),
    "verbal.comprehension_story": ("passage", "comprehension", "inference", "according to", "paragraph"),
    "verbal.evidence_ladder": ("verbal", "sentence", "word", "meaning", "inference"),
    "dsa.hashing_story": ("hash", "frequency", "distinct", "anagram", "lookup", "count"),
    "dbms.state_story": ("transaction", "isolation", "commit", "rollback", "deadlock", "lock", "index", "normalization", "bank transfer", "crashes before adding", "atomicity"),
    "pseudocode.loop_story": ("loop", "iteration", "for", "while", "nested", "factorial"),
    "pseudocode.branch_story": ("if", "else", "boolean", "condition", "logic"),
    "pseudocode.output_story": ("output", "return value", "code snippet", "function", "programming logic", "swap two numbers", "sum of digits", "even or odd"),
    "pseudocode.array_scan_story": ("array problem", "minimum element", "maximum element", "duplicate element"),
    "dsa.matrix_story": ("rotate image", "matrix"),
    "sql.query_story": ("sql query", "employee table", "second highest salary", "department and salary"),
    "aptitude.power_story": ("unit digit", "last digit", "power"),
    "pseudocode.state_machine": ("loop", "iteration", "output", "code snippet", "if", "condition"),
    "sql.joins.row_match": ("join", "inner join", "left join"),
    "sql.select.filter": ("where", "filter rows"),
    "sql.group_by.having": ("group by", "having"),
    "sql.select.distinct": ("distinct"),
    "sql.select.offset": ("offset", "limit"),
    "sql.joins.cross": ("cross join", "cartesian product"),
}


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _payload(candidate: Mapping[str, Any]) -> Mapping[str, Any]:
    return _mapping(candidate.get("payload"))


def _stable_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False, default=str)


def _digest(value: Mapping[str, Any]) -> str:
    return hashlib.sha256(_stable_json(dict(value)).encode("utf-8")).hexdigest()


def _question_text(candidate: Mapping[str, Any]) -> str:
    payload = _payload(candidate)
    return " ".join(
        _text(payload.get(key))
        for key in ("title", "question_title", "question", "description", "problem_statement", "statement")
    ).casefold()


def _visible_concept_text(candidate: Mapping[str, Any]) -> str:
    payload = _payload(candidate)
    mapping = _mapping(candidate.get("mapping"))
    values: list[str] = [_question_text(candidate)]
    for source in (candidate, mapping, payload):
        for key in (
            "domain", "topic", "sub_topic", "pattern", "visualization_pattern",
            "canonical_skill_id", "skill", "skill_id", "subject",
        ):
            value = source.get(key)
            if isinstance(value, str):
                values.append(value.casefold())
    return " ".join(values)


def _numbers(text: str) -> set[float]:
    values: set[float] = set()
    for raw in _NUMBER_RE.findall(text):
        try:
            values.add(float(raw))
        except ValueError:
            continue
    return values


def _flatten_numbers(value: Any) -> list[float]:
    if isinstance(value, bool):
        return []
    if isinstance(value, (int, float)):
        return [float(value)]
    if isinstance(value, list):
        result: list[float] = []
        for item in value:
            result.extend(_flatten_numbers(item))
        return result
    if isinstance(value, Mapping):
        result: list[float] = []
        for item in value.values():
            result.extend(_flatten_numbers(item))
        return result
    return []


def _flatten_strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value.casefold()]
    if isinstance(value, list):
        result: list[str] = []
        for item in value:
            result.extend(_flatten_strings(item))
        return result
    if isinstance(value, Mapping):
        result: list[str] = []
        for item in value.values():
            result.extend(_flatten_strings(item))
        return result
    return []


def _pattern_label(binding: Mapping[str, Any], candidate: Mapping[str, Any]) -> str:
    mapping = _mapping(candidate.get("mapping"))
    payload = _payload(candidate)
    for value in (
        binding.get("canonical_topic"), binding.get("pattern"),
        candidate.get("visualization_pattern"), mapping.get("visualization_pattern"),
        mapping.get("pattern"), payload.get("visualization_pattern"),
        payload.get("pattern"),
    ):
        label = _text(value)
        if label:
            return label
    return ""


def _meaningful_words(value: str, *, ignored: frozenset[str] = _IGNORED_PATTERN_WORDS) -> list[str]:
    return [word for word in _WORD_RE.findall(value.casefold()) if word not in ignored]


def _pattern_grounded(binding: Mapping[str, Any], candidate: Mapping[str, Any]) -> tuple[bool, str]:
    label = _pattern_label(binding, candidate)
    visible = _visible_concept_text(candidate)
    if not label:
        return False, "missing_visual_pattern"

    canonical = label.casefold().replace("-", "_")
    anchors = _PATTERN_ANCHORS.get(canonical, ())
    if any(anchor.casefold() in visible for anchor in anchors):
        return True, "lexical_anchor"

    words = _meaningful_words(label)
    if words and all(word in visible for word in words):
        return True, "canonical_pattern_words"

    # Conceptual models have a generic experience id. Their concept_ref is the
    # question-specific signal, not the generic name of the teaching model.
    concept_ref = _text(binding.get("concept_ref"))
    concept_words = _meaningful_words(concept_ref, ignored=_GENERIC_CONCEPT_WORDS)
    if concept_words and all(word in visible for word in concept_words):
        return True, "payload_concept_reference"
    return False, "pattern_not_supported_by_question"


def _contains_value(container: Any, needle: Any) -> bool:
    """Return whether a parsed visible input contains a request value."""

    if isinstance(needle, Mapping):
        if not isinstance(container, Mapping):
            return False
        return all(key in container and _contains_value(container[key], value) for key, value in needle.items())
    if isinstance(needle, list):
        if not isinstance(container, list) or len(needle) > len(container):
            return False
        return all(_contains_value(left, right) for left, right in zip(container, needle))
    if isinstance(needle, bool):
        return isinstance(container, bool) and container == needle
    return container == needle


def _raw_visible_input(candidate: Mapping[str, Any], source: str) -> Any:
    payload = _payload(candidate)
    if source == "payload.visualization_input":
        return payload.get("visualization_input")
    match = re.fullmatch(r"payload\.(examples|test_cases|testcases)\[(\d+)\]\.input", source)
    if match:
        rows = payload.get(match.group(1))
        if isinstance(rows, list) and int(match.group(2)) < len(rows) and isinstance(rows[int(match.group(2))], Mapping):
            return rows[int(match.group(2))].get("input")
    if source.startswith("payload.visible_statement"):
        return _question_text(candidate)
    return None


def _derived_numeric(value: float, input_data: Mapping[str, Any], raw_text: str, source: str) -> bool:
    visible = _numbers(raw_text)
    if source.endswith("normalized_units"):
        if value * 100 in visible or value * 1000 in visible:
            return True
    # Ratio engines expose value_per_part, while the authored statement often
    # publishes only the total and the two ratio terms.  Derive the part only
    # when the exact multiplication is recoverable from those visible values.
    if "value_per_part" in input_data:
        ratios = re.findall(r"(\d+)\s*[:/]\s*(\d+)", raw_text)
        for left, right in ratios:
            if value * (int(left) + int(right)) in visible:
                return True
    if not source.endswith("normalized_units"):
        return False
    # Re-check the percentage adapter's derived base from a stated
    # percentage/part pair rather than trusting the returned value by name.
    if "base" in input_data:
        percentages = [int(x) for x in re.findall(r"(\d+)\s*%", raw_text)]
        whole_numbers = sorted(int(x) for x in visible if x.is_integer())
        for known_percent in percentages:
            for known_part in whole_numbers:
                if known_percent and value * known_percent == known_part * 100:
                    return True
    if "value_per_part" in input_data:
        ratios = re.findall(r"(\d+)\s*[:/]\s*(\d+)", raw_text)
        whole_numbers = [int(x) for x in visible if x.is_integer()]
        for left, right in ratios:
            if value * (int(left) + int(right)) in whole_numbers:
                return True
    return False


def _input_grounding(binding: Mapping[str, Any], candidate: Mapping[str, Any]) -> dict[str, Any]:
    request = _mapping(binding.get("request"))
    input_data = request.get("input_data")
    source = _text(binding.get("input_source"))
    if input_data is None:
        return {
            "status": "concept_only", "grounded": False, "source": source or None,
            "missing_values": [], "method": "no_runtime_input",
        }
    if not source or source == "bounded_concept_model":
        return {
            "status": "mismatch", "grounded": False, "source": source or None,
            "missing_values": ["input_source"], "method": "unrecognized_input_source",
        }

    raw = _raw_visible_input(candidate, source)
    if raw is None:
        return {
            "status": "mismatch", "grounded": False, "source": source,
            "missing_values": ["visible_payload_input"], "method": "source_not_found",
        }
    if isinstance(raw, Mapping) and isinstance(input_data, Mapping):
        grounded = _contains_value(raw, input_data)
        status = "question_bound" if grounded else "mismatch"
        return {
            "status": status, "grounded": grounded,
            "source": source, "missing_values": [] if grounded else ["structured_input"],
            "method": "structured_visible_input",
        }

    raw_text = raw if isinstance(raw, str) else _stable_json(raw)
    question_text = _question_text(candidate)
    visible_numbers = _numbers(raw_text)
    missing: list[str] = []
    for value in _flatten_numbers(input_data):
        if value not in visible_numbers and not _derived_numeric(value, _mapping(input_data), raw_text, source):
            missing.append(str(value))
    if isinstance(input_data, (str, list, Mapping)):
        for value in _flatten_strings(input_data):
            normalized_value = value.casefold().replace("_", " ").replace("-", " ")
            normalized_question = question_text.replace("_", " ").replace("-", " ")
            if (
                value not in raw_text.casefold()
                and value not in _flatten_strings(raw)
                and normalized_value not in normalized_question
            ):
                if not re.fullmatch(r"[-+]?\d+(?:\.\d+)?", value):
                    missing.append(value)
    missing = sorted(set(missing))
    grounded = not missing
    status = "question_bound_normalized_units" if grounded and source.endswith("normalized_units") else (
        "question_bound" if grounded else "mismatch"
    )
    return {
        "status": status, "grounded": grounded,
        "source": source, "missing_values": missing,
        "method": "visible_statement_or_literal_input",
    }


def _contains_secret(value: Any) -> bool:
    if isinstance(value, Mapping):
        for key, nested in value.items():
            normalized = str(key).casefold().replace("_", "").replace("-", "")
            if normalized in {"answerkeyincluded", "privatetestsincluded"} and nested is False:
                continue
            if any(marker in normalized for marker in _SECRET_MARKERS):
                return True
            if _contains_secret(nested):
                return True
    elif isinstance(value, list):
        return any(_contains_secret(item) for item in value)
    return False


def _as_dict(value: Any) -> dict[str, Any]:
    if isinstance(value, Mapping):
        return dict(value)
    model_dump = getattr(value, "model_dump", None)
    if callable(model_dump):
        result = model_dump()
        return dict(result) if isinstance(result, Mapping) else {}
    return {}


def _valid_steps(steps: Any, *, conceptual: bool) -> tuple[bool, str | None, int]:
    if not isinstance(steps, list) or not steps:
        return False, "steps_empty", 0
    for expected, step in enumerate(steps, start=1):
        if not isinstance(step, Mapping) or not step:
            return False, "step_not_object", len(steps)
        if step.get("step") != expected:
            return False, "step_order_invalid", len(steps)
        if conceptual:
            if not all(_text(step.get(key)) for key in ("kind", "message", "focus")):
                return False, "concept_step_incomplete", len(steps)
            if step.get("state") != "conceptual_model":
                return False, "concept_step_state_invalid", len(steps)
    return True, None, len(steps)


def _runtime_trace(binding: Mapping[str, Any]) -> tuple[dict[str, Any] | None, str | None, bool]:
    request = _mapping(binding.get("request"))
    if not request or not isinstance(request.get("input_data"), Mapping):
        return None, "runtime_request_missing", True
    try:
        first = _as_dict(build_visualization(dict(request)))
        second = _as_dict(build_visualization(dict(request)))
    except Exception:
        # Never replace a failed engine call with a fabricated trace.
        return None, "engine_replay_failed", True
    deterministic = _stable_json(first) == _stable_json(second)
    if not deterministic:
        return None, "engine_replay_changed", False
    valid, reason, count = _valid_steps(first.get("steps"), conceptual=False)
    if not valid:
        return first, reason, deterministic
    if isinstance(binding.get("step_count"), int) and binding["step_count"] != count:
        return first, "binding_step_count_mismatch", deterministic
    if _text(binding.get("canonical_topic")) and binding.get("canonical_topic") != first.get("canonical_topic"):
        return first, "binding_pattern_mismatch", deterministic
    if _text(binding.get("engine")) and binding.get("engine") != first.get("engine"):
        return first, "binding_engine_mismatch", deterministic
    provenance = _mapping(first.get("provenance"))
    if provenance.get("execution_verified") is not True:
        return first, "runtime_execution_not_verified", deterministic
    if provenance.get("runtime_state_inferred") is True:
        return first, "runtime_state_inferred", deterministic
    if not _text(provenance.get("source")).startswith("app.services."):
        return first, "engine_provenance_missing", deterministic
    return first, None, deterministic


def _conceptual_trace(binding: Mapping[str, Any]) -> tuple[bool, str | None, int]:
    if binding.get("status") != "conceptual" or binding.get("visualization_kind") != "conceptual_model":
        return False, "conceptual_lane_missing", 0
    if binding.get("execution_trace_available") is not False:
        return False, "conceptual_execution_flag_invalid", 0
    provenance = _mapping(binding.get("provenance"))
    if provenance.get("execution_verified") is not False or provenance.get("runtime_state_inferred") is True:
        return False, "conceptual_provenance_invalid", 0
    valid, reason, count = _valid_steps(binding.get("steps"), conceptual=True)
    return valid, reason, count


def evaluate_visual(candidate: Mapping[str, Any]) -> dict[str, Any]:
    """Evaluate one candidate without returning its payload or trace."""

    payload = _payload(candidate)
    content_sha256 = _digest(payload)
    first = bind_question_visualization(candidate)
    second = bind_question_visualization(candidate)
    binding = dict(first) if isinstance(first, Mapping) else {}
    deterministic_binding = _stable_json(first) == _stable_json(second)
    provenance = _mapping(binding.get("provenance"))
    grounding = _input_grounding(binding, candidate)
    pattern_grounded, pattern_method = _pattern_grounded(binding, candidate)
    available = binding.get("available") is True
    no_secret = not _contains_secret(binding)

    trace_class = "none"
    step_count = binding.get("step_count") if isinstance(binding.get("step_count"), int) else 0
    reason: str | None = None
    status = "VISUAL_UNAVAILABLE"

    if not deterministic_binding:
        status = "VISUAL_NON_DETERMINISTIC"
        reason = "binding_changed_on_repeat"
    elif not available:
        status = "VISUAL_UNAVAILABLE"
        reason = "visual_binding_unavailable"
    elif not no_secret:
        status = "VISUAL_SECRET_CHANNEL"
        reason = "visual_contains_answer_or_private_test_marker"
    elif binding.get("status") == "conceptual":
        valid, reason, step_count = _conceptual_trace(binding)
        if valid and pattern_grounded:
            status = "CONCEPT_EXPLANATION_REVIEW"
            trace_class = "concept_explanation"
            reason = None
        elif not valid:
            status = "VISUAL_INVALID_STEPS"
        else:
            status = "VISUAL_PATTERN_UNGROUNDED"
            reason = "pattern_not_supported_by_question"
    else:
        trace, trace_reason, deterministic_trace = _runtime_trace(binding)
        step_count = len(trace.get("steps", [])) if isinstance(trace, Mapping) else 0
        if not deterministic_trace:
            status = "VISUAL_NON_DETERMINISTIC"
            reason = trace_reason or "engine_replay_changed"
        elif trace_reason:
            status = "VISUAL_EMPTY_STEPS" if trace_reason == "steps_empty" else "VISUAL_ENGINE_INVALID"
            reason = trace_reason
        elif not pattern_grounded:
            status = "VISUAL_PATTERN_UNGROUNDED"
            reason = "pattern_not_supported_by_question"
        elif not grounding["grounded"]:
            status = "VISUAL_INPUT_MISMATCH"
            reason = "visual_input_not_found_in_question"
        else:
            status = "QUESTION_BOUND_VERIFIED"
            trace_class = "runtime_verified"

    if status == "CONCEPT_EXPLANATION_REVIEW":
        trace_class = "concept_explanation"
    if status not in {"QUESTION_BOUND_VERIFIED", "CONCEPT_EXPLANATION_REVIEW"}:
        trace_class = "none"

    return {
        "candidate_id": candidate.get("candidate_id"),
        "question_id": payload.get("id"),
        "domain": candidate.get("domain"),
        "content_sha256": content_sha256,
        "status": status,
        "trace_class": trace_class,
        "engine": binding.get("engine") or binding.get("adapter"),
        "experience_id": binding.get("experience_id") or binding.get("canonical_topic"),
        "pattern": _pattern_label(binding, candidate) or None,
        "step_count": step_count,
        "deterministic": deterministic_binding,
        "pattern_grounded": pattern_grounded,
        "pattern_grounding_method": pattern_method,
        "input_grounding": grounding,
        "execution_verified": trace_class == "runtime_verified" and provenance.get("execution_verified") is True,
        "private_channel_safe": no_secret,
        "reason": reason,
        "source_evidence": {
            "record_sha256": candidate.get("record_sha256"),
            "source_payload_sha256": candidate.get("source_payload_sha256"),
            "source_bank_path": candidate.get("source_bank_path"),
        },
    }


def verify_candidates(candidates: Iterable[Mapping[str, Any]], *, content: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Verify candidates and return a versioned evidence packet plus review queue."""

    records = [evaluate_visual(candidate) for candidate in candidates]
    status_counts = Counter(record["status"] for record in records)
    trace_counts = Counter(record["trace_class"] for record in records)
    domain_counts = Counter(str(record.get("domain") or "unknown") for record in records)
    queue = [
        {
            "candidate_id": record["candidate_id"],
            "question_id": record["question_id"],
            "domain": record["domain"],
            "content_sha256": record["content_sha256"],
            "status": record["status"],
            "reason": record["reason"],
        }
        for record in records
        if record["status"] != "QUESTION_BOUND_VERIFIED"
    ]
    return {
        "artifact_version": ARTIFACT_VERSION,
        "service_version": SERVICE_VERSION,
        "policy": {
            "database_accessed": False,
            "llm_used": False,
            "payloads_emitted": False,
            "answers_emitted": False,
            "private_tests_emitted": False,
            "trust_transition_performed": False,
            "promotion_allowed": False,
        },
        "content": dict(content or {}),
        "summary": {
            "processed": len(records),
            "expected": EXPECTED_MATERIALIZED_COUNT if content is not None else None,
            "exact_count_match": content is None or len(records) == EXPECTED_MATERIALIZED_COUNT,
            "status_counts": dict(sorted(status_counts.items())),
            "trace_class_counts": dict(sorted(trace_counts.items())),
            "domain_counts": dict(sorted(domain_counts.items())),
            "question_bound_verified": status_counts.get("QUESTION_BOUND_VERIFIED", 0),
            "runtime_verified": trace_counts.get("runtime_verified", 0),
            "concept_explanation_review": status_counts.get("CONCEPT_EXPLANATION_REVIEW", 0),
            "review_queue": len(queue),
            "review_queue_status_counts": dict(sorted(Counter(item["status"] for item in queue).items())),
        },
        "records": records,
        "review_queue": queue,
    }


def verify_materialized_bank(root: str | None = None) -> dict[str, Any]:
    """Verify exactly the committed 10,000-question materialized bank."""

    bank, candidates = load_materialized_candidates(root)
    if len(candidates) != EXPECTED_MATERIALIZED_COUNT:
        raise ValueError(f"expected {EXPECTED_MATERIALIZED_COUNT} candidates, got {len(candidates)}")
    content = {
        "bank_version": bank.get("bank_version"),
        "manifest_path": bank.get("manifest_path"),
        "manifest_sha256": bank.get("manifest_sha256"),
        "materialized_count": len(candidates),
        "file_evidence": bank.get("file_evidence", {}),
    }
    return verify_candidates(candidates, content=content)


__all__ = [
    "ARTIFACT_VERSION",
    "SERVICE_VERSION",
    "evaluate_visual",
    "verify_candidates",
    "verify_materialized_bank",
]
