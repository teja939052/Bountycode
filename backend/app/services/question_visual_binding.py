"""Bind deterministic visual traces to real question examples.

Engine registration is not evidence that a question has a usable visual
solution.  This module resolves the explicit/recovered pattern, extracts only
published visible inputs, executes the selected deterministic engine, and
returns a fail-closed binding.  It never invents inputs, reads hidden tests, or
uses prose to manufacture an expected result.
"""

from __future__ import annotations

import re
from typing import Any, Mapping

from app.services.question_visualization import (
    VisualizationError,
    build_visualization,
    resolve_engine,
)


_ARRAY_RE = re.compile(r"(?:nums?|arr(?:ay)?|values?)\s*=\s*\[([^\]]+)\]", re.I)
_ASSIGNMENT_RE = re.compile(
    r"\b(?P<name>target|goal|sum|k|left|right|limit|base|up|down|first_ratio|second_ratio|value_per_part|outer|inner|increment)\s*[:=]\s*(?P<value>-?\d+)",
    re.I,
)


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _pattern_values(candidate: Mapping[str, Any], payload: Mapping[str, Any]) -> list[str]:
    mapping = candidate.get("mapping") if isinstance(candidate.get("mapping"), Mapping) else {}
    values = (
        candidate.get("visualization_pattern"),
        mapping.get("visualization_pattern"),
        candidate.get("pattern"),
        mapping.get("pattern"),
        payload.get("visualization_pattern"),
        candidate.get("canonical_skill_id"),
        mapping.get("canonical_skill_id"),
    )
    return [_text(value) for value in values if _text(value)]


def _question_text(payload: Mapping[str, Any]) -> str:
    return " ".join(
        _text(payload.get(key))
        for key in ("title", "question_title", "question", "description", "problem_statement")
    ).lower()


def _inferred_patterns(candidate: Mapping[str, Any], payload: Mapping[str, Any]) -> list[str]:
    """Return only high-signal, deterministic semantic refinements.

    Broad tags such as ``dsa.arrays`` are not enough by themselves.  A
    refinement is emitted only when the question's own title/body contains a
    distinctive concept phrase.
    """

    text = _question_text(payload)
    broad = " ".join(_pattern_values(candidate, payload)).lower().replace("-", "_")
    patterns: list[str] = []

    def add(pattern: str, *needles: str) -> None:
        if any(needle in text for needle in needles) and pattern not in patterns:
            patterns.append(pattern)

    add("dsa.two_pointers", "two sum", "two-sum", "k-sum", "pair sum", "number of pairs")
    add("dsa.sliding_window", "sliding window", "fixed window", "longest subarray", "maximum subarray of size")
    add("dsa.prefix_sum", "prefix sum", "range sum", "subarray sum")
    add("dsa.kadane", "kadane", "maximum subarray")
    add("dsa.binary_search", "binary search", "lower bound", "search in sorted")
    add("dsa.bit_manipulation", "bit manipulation", "bitwise", "set bit", "count bits", "xor")
    add("dsa.dp.coin_change", "coin change", "minimum coins")
    add("dsa.dp.knapsack", "knapsack", "0/1 knapsack", "0_1 knapsack")
    add("dsa.dp.lis", "longest increasing subsequence", "lis")
    add("dsa.dp.fibonacci", "fibonacci")
    add("dsa.graphs.bfs", "breadth first", "bfs")
    add("dsa.graphs.dfs", "depth first", "dfs")
    add("dsa.graphs.dijkstra", "dijkstra", "shortest path")
    add("dsa.graphs.topological", "topological")
    add("dsa.graphs.dsu", "union find", "disjoint set")
    add("dsa.trees.bst_insert", "binary search tree", "bst")
    add("dsa.trees.heap_insert", "heap", "priority queue")
    add("dsa.trees.traversal", "tree traversal", "inorder", "preorder", "postorder")
    add("dsa.linked_list.reverse", "reverse linked list", "linked list reversal")
    add("dsa.greedy.intervals", "interval scheduling", "activity selection")
    add("aptitude.interest", "simple interest", "interest")
    add("aptitude.compound_interest", "compound interest")
    add("aptitude.percent_of", "% of", "percentage of", "percent of")
    if "profit" in text and "loss" not in text and "discount" not in text:
        add("aptitude.profit_loss", "profit")
    add("aptitude.average", "average", "averages")
    add("aptitude.time_work", "time and work", "time & work", "combined work")
    add("aptitude.speed_distance", "speed and distance", "speed & distance", "average speed", "trains")
    add("aptitude.ratio", "ratio", "proportion")
    add("aptitude.probability", "probability")
    add("aptitude.combinatorics", "combination", "permutation")
    add("aptitude.number_system.hcf", "hcf", "greatest common divisor")
    add("aptitude.number_system.lcm", "lcm", "least common multiple")
    add("reasoning.series", "number series", "arithmetic series")
    add("reasoning.direction_sense", "direction", "displacement")
    add("reasoning.ranking", "rank", "ranking")
    add("reasoning.syllogisms", "syllogism", "all a are b")
    add("sql.joins.row_match", "join", "inner join", "left join")
    add("sql.select.filter", "where", "filter rows")
    add("sql.group_by.having", "group by", "having")
    add("sql.select.distinct", "distinct")
    add("aptitude.ratio_larger_share", "larger share", "smaller share")
    add("aptitude.average_of", "average of")
    add("aptitude.distance", "travels at", "distance =", "distance travelled")

    # The domain gates the inference. A random word in a question from another
    # subject must not change its canonical concept. The explicit broad tag
    # itself may be only ``arrays`` or ``practice`` after recovery.
    if str(candidate.get("domain") or "") not in {
        "dsa", "coding", "aptitude", "reasoning", "sql", "cs_fundamentals", "pseudocode",
        "computational_thinking",
    }:
        return []
    return patterns


def _numbers(value: str) -> list[int]:
    try:
        return [int(item.strip()) for item in value.split(",") if item.strip()]
    except ValueError:
        return []


def _input_from_text(raw: str, allowed: set[str]) -> dict[str, Any] | None:
    text = _text(raw)
    if not text:
        return None
    result: dict[str, Any] = {}
    array_match = _ARRAY_RE.search(text)
    if array_match and "array" in allowed:
        values = _numbers(array_match.group(1))
        if values:
            result["array"] = values
    for match in _ASSIGNMENT_RE.finditer(text):
        name = match.group("name").lower()
        if name == "sum":
            name = "target"
        if name == "k" and "target" in allowed and "k" not in allowed:
            name = "target"
        if name in allowed and name not in result:
            result[name] = int(match.group("value"))
    if "target" in allowed and "target" not in result:
        match = re.search(r"\b(?:target|goal|sum(?:s? to)?)\s*(?:is|=|of|:)?\s*(-?\d+)", text, re.I)
        if match:
            result["target"] = int(match.group(1))
    return result or None


def _visible_inputs(payload: Mapping[str, Any], allowed: set[str]) -> tuple[dict[str, Any] | None, str | None]:
    explicit = payload.get("visualization_input")
    if isinstance(explicit, Mapping):
        values = {str(key): value for key, value in explicit.items() if str(key) in allowed}
        if values:
            return values, "payload.visualization_input"

    for field in ("examples", "test_cases", "testcases"):
        rows = payload.get(field)
        if not isinstance(rows, list):
            continue
        for index, row in enumerate(rows):
            if not isinstance(row, Mapping) or row.get("hidden") is True:
                continue
            raw = row.get("input")
            if isinstance(raw, Mapping):
                values = {str(key): value for key, value in raw.items() if str(key) in allowed}
                if values:
                    return values, f"payload.{field}[{index}].input"
            parsed = _input_from_text(_text(raw), allowed)
            if parsed:
                return parsed, f"payload.{field}[{index}].input"

    parsed = _input_from_text(
        " ".join(_text(payload.get(key)) for key in ("title", "question", "description")),
        allowed,
    )
    if parsed:
        return parsed, "payload.visible_statement"

    # Placement MCQs often publish the numbers in a sentence rather than a
    # structured example. Convert only well-defined authored units into the
    # bounded model's declared units; never use a model default.
    statement = " ".join(_text(payload.get(key)) for key in ("title", "question", "description"))
    numbers = [int(value) for value in re.findall(r"(?<![A-Za-z])\d+(?![A-Za-z])", statement)]
    percent_values = [int(value) for value in re.findall(r"(\d+)\s*%", statement)]
    amount_match = re.search(r"(?:rs\.?|₹|\bon\b|\bprincipal\b)\s*([\d,]+)", statement, re.I)
    if "base" in allowed and "rate" in allowed and amount_match and percent_values:
        base = int(amount_match.group(1).replace(",", ""))
        if base >= 100 and base % 100 == 0:
            base //= 100
        return {"base": base, "rate": percent_values[0]}, "payload.visible_statement.normalized_units"
    interest_match = re.search(
        r"(?:interest\s+on|principal\s+(?:of|=)?)\s*([\d,]+).*?(\d+)\s*%.*?(\d+)\s*years?",
        statement,
        re.I,
    )
    if "principal" in allowed and "rate" in allowed and "years" in allowed and interest_match:
        principal = int(interest_match.group(1).replace(",", ""))
        if principal >= 100 and principal % 100 == 0:
            principal //= 100
        return {
            "principal": principal,
            "rate": int(interest_match.group(2)),
            "years": int(interest_match.group(3)),
        }, "payload.visible_statement.normalized_units"
    if "base" in allowed and "percent" in allowed and numbers:
        match = re.search(r"(\d+)\s*%\s*(?:of|on)\s*(\d+)", statement, re.I)
        if match:
            return {"base": int(match.group(2)), "percent": int(match.group(1))}, "payload.visible_statement"
    if "first_ratio" in allowed and "second_ratio" in allowed and "total" in allowed:
        ratio = re.search(r"(\d+)\s*[:/]\s*(\d+)", statement)
        total = re.search(r"(?:divide|total|sum|amount)\D+(\d+)", statement, re.I)
        if ratio and total:
            return {
                "first_ratio": int(ratio.group(1)),
                "second_ratio": int(ratio.group(2)),
                "total": int(total.group(1)),
            }, "payload.visible_statement"
    if allowed == {"array"} and "average of" in statement.lower():
        tail = statement.lower().split("average of", 1)[1]
        values = [int(value) for value in re.findall(r"(?<![A-Za-z])\d+(?![A-Za-z])", tail)]
        if values:
            return {"array": values[:10]}, "payload.visible_statement"
    if "speed" in allowed and "hours" in allowed:
        match = re.search(r"(?:at|speed\s*(?:is|=)?)\s*(\d+)\s*km\s*/?\s*h\D+for\s*(\d+)\s*hours?", statement, re.I)
        if match:
            return {"speed": int(match.group(1)), "hours": int(match.group(2))}, "payload.visible_statement"
    if "base" in allowed and "up" in allowed and "down" in allowed and numbers:
        percentages = percent_values
        if len(percentages) >= 2:
            return {"base": numbers[0], "up": percentages[0], "down": percentages[1]}, "payload.visible_statement"
    if "first_ratio" in allowed and "second_ratio" in allowed and "value_per_part" in allowed:
        ratio = re.search(r"(\d+)\s*[:/]\s*(\d+)", statement)
        total = re.search(r"(?:total|sum|divid(?:e|ed)|amount)\D+(\d+)", statement, re.I)
        if ratio and total:
            first, second, amount = int(ratio.group(1)), int(ratio.group(2)), int(total.group(1))
            parts = first + second
            if parts and amount % parts == 0:
                return {"first_ratio": first, "second_ratio": second, "value_per_part": amount // parts}, "payload.visible_statement"
    if "base" in allowed and "rate" in allowed and len(numbers) >= 2:
        base = numbers[0]
        if base >= 100 and base % 100 == 0:
            base //= 100
        return {"base": base, "rate": numbers[1]}, "payload.visible_statement.normalized_units"
    if "principal" in allowed and "rate" in allowed and "years" in allowed and len(numbers) >= 3:
        principal = numbers[0]
        if principal >= 100 and principal % 100 == 0:
            principal //= 100
        values = {"principal": principal, "rate": numbers[1], "years": numbers[2]}
        if all(key in allowed for key in values):
            return values, "payload.visible_statement.normalized_units"
    if "days_a" in allowed and "days_b" in allowed and len(numbers) >= 2:
        return {"days_a": numbers[0], "days_b": numbers[1]}, "payload.visible_statement"
    if "speed_a" in allowed and "speed_b" in allowed and "hours" in allowed and len(numbers) >= 3:
        return {"speed_a": numbers[0], "speed_b": numbers[1], "hours": numbers[2]}, "payload.visible_statement"
    if "group_a" in allowed and "group_b" in allowed and "mean_a" in allowed and "mean_b" in allowed and len(numbers) >= 4:
        group = numbers[-4:]
        return {"group_a": group[0], "group_b": group[1], "mean_a": group[2], "mean_b": group[3]}, "payload.visible_statement"
    if "red" in allowed and "blue" in allowed and len(numbers) >= 2:
        return {"red": numbers[0], "blue": numbers[1]}, "payload.visible_statement"
    if allowed == {"array"} and numbers:
        return {"array": numbers[:10]}, "payload.visible_statement"
    return None, None


def bind_question_visualization(candidate: Mapping[str, Any]) -> dict[str, Any]:
    """Build and verify a trace bound to a candidate's visible inputs."""

    payload = candidate.get("payload") if isinstance(candidate.get("payload"), Mapping) else {}
    patterns = _pattern_values(candidate, payload) + _inferred_patterns(candidate, payload)
    seen: set[str] = set()
    reasons: list[str] = []
    for pattern in patterns:
        if pattern in seen:
            continue
        seen.add(pattern)
        try:
            spec = resolve_engine(None, pattern)
        except VisualizationError:
            reasons.append(f"unregistered:{pattern}")
            continue
        inputs, source = _visible_inputs(payload, set(spec.allowed_inputs))
        if inputs is None:
            reasons.append(f"no_visible_inputs:{spec.canonical_topic}")
            continue
        try:
            trace = build_visualization({
                "pattern": spec.canonical_topic,
                "input_data": inputs,
                "speed": 1.0,
                "playback": {"mode": "manual", "start_step": 0, "loop": False},
            })
        except VisualizationError as exc:
            reasons.append(f"invalid_visible_inputs:{spec.canonical_topic}:{exc.message}")
            continue
        return {
            "status": "available",
            "available": True,
            "pattern": pattern,
            "canonical_topic": trace.canonical_topic,
            "engine": trace.engine,
            "adapter": spec.adapter,
            "trace_kind": spec.trace_kind,
            "input_source": source,
            "request": {
                "pattern": spec.canonical_topic,
                "input_data": inputs,
                "speed": 1.0,
                "playback": {"mode": "manual", "start_step": 0, "loop": False},
            },
            "step_count": len(trace.steps),
            "provenance": trace.provenance,
        }
    return {
        "status": "unavailable",
        "available": False,
        "pattern": patterns[0] if patterns else None,
        "reason": "; ".join(reasons[:4]) or "no explicit or safely inferred concept pattern",
    }


__all__ = ["bind_question_visualization"]
