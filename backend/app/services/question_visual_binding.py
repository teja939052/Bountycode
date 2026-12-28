"""Bind deterministic visual traces to real question examples.

Engine registration is not evidence that a question has a usable visual
solution.  This module resolves the explicit/recovered pattern, extracts only
published visible inputs, executes the selected deterministic engine, and
returns a fail-closed binding.  It never invents inputs, reads hidden tests, or
uses prose to manufacture an expected result.
"""

from __future__ import annotations

import ast
import re
from typing import Any, Mapping

from app.services.question_visualization import (
    VisualizationError,
    build_visualization,
    resolve_engine,
)
from app.services.question_visual_experience import build_question_visual_experience


_ARRAY_RE = re.compile(r"(?:nums?|arr(?:ay)?|values?|coins?|items?|bursts?)\s*=\s*\[([^\]]+)\]", re.I)
_ASSIGNMENT_RE = re.compile(
    r"\b(?P<name>target|goal|sum|k|amount|n|stairs|left|right|limit|base|rate|up|down|first_ratio|second_ratio|value_per_part|outer|inner|increment|days_a|days_b|address|page_size|prefix|packet_kilobits|link_kilobits_per_ms|propagation_ms|payload_bytes|max_payload|transmit_ms|round_trip_ms|frames|page_1|page_2|page_3|burst_1|burst_2|burst_3|quantum|minimum_salary|department|salary_offset|rows|offset|first_id|second_id|first_term|second_term|original|increase|dividend|divisor|hundreds|tens|ones|capital_a|months_a|capital_b|months_b|objects|slots|hour|only_a|only_b|gap|letter|shift|mask|bit_index|a|b|c|d)\s*[:=]\s*(?P<value>-?\d+)",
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
        payload.get("sub_topic"),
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
    add("dsa.bitwise_xor", "xor")
    if "^" in text and "unit digit" not in text and "power" not in text:
        add("dsa.bitwise_xor", "^")
    add("dsa.bit_manipulation", "bit manipulation", "bitwise", "set bit", "count bits")
    add("dsa.power_of_two", "power of two", "power of 2")
    add("dsa.primality", "is prime", "prime number", "primality")
    add("dsa.number_palindrome", "palindrome", "same forwards and backwards", "same forward and backward")
    add("aptitude.power_story", "unit digit", "last digit", "power")
    add("dsa.linear_search", "linear search", "return the index", "index of", "if absent")
    add("dsa.dp.coin_change", "coin change", "minimum coins")
    add("dsa.dp.knapsack", "knapsack", "0/1 knapsack", "0_1 knapsack")
    add("dsa.dp.lis", "longest increasing subsequence", "lis")
    add("dsa.dp.fibonacci", "fibonacci", "previous two", "each term is the sum of the previous")
    add("dsa.dp.stairs", "climbing stairs", "climb stairs")
    add("dsa.bitmask", "bitmask", "bit mask")
    add("dsa.frequency", "frequency count", "most frequent")
    add("dsa.distinct", "distinct count", "count distinct")
    add("dsa.graphs.bfs", "breadth first", "bfs")
    add("dsa.graphs.dfs", "depth first", "dfs")
    add("dsa.graphs.dijkstra", "dijkstra", "shortest path")
    add("dsa.graphs.topological", "topological")
    add("dsa.graphs.dsu", "union find", "disjoint set")
    add("dsa.trees.bst_insert", "binary search tree", "bst")
    add("dsa.trees.heap_insert", "heap", "priority queue")
    add("dsa.trees.traversal", "tree traversal", "inorder", "preorder", "postorder")
    add("dsa.trees.traversal", "invert binary tree", "validate binary search tree", "binary tree")
    add("dsa.trees.level_count", "perfect binary tree", "tree height", "tree depth")
    add("dsa.linked_list.reverse", "reverse linked list", "linked list reversal")
    add("dsa.greedy.intervals", "interval scheduling", "activity selection")
    add("pseudocode.loops", "for loop", "while loop", "factorial")
    add("pseudocode.output_story", "swap two numbers", "sum of digits", "even or odd")
    add("sql.query_story", "sql query", "employee table", "second highest salary")
    add("aptitude.interest", "simple interest", "interest")
    add("aptitude.compound_interest", "compound interest")
    add("aptitude.percent_of", "% of", "percentage of", "percent of")
    add("aptitude.percent_change", "percentage increase", "percentage decrease", "percentage change", "percent increase", "percent decrease", "percent change")
    if "profit" in text and "discount" not in text and (
        "cost price" in text or "selling price" in text or "profit percentage" in text
    ):
        add("aptitude.profit_loss_amount", "profit")
    elif "profit" in text and "loss" in text and "discount" not in text:
        add("aptitude.profit_loss", "profit")
    add("aptitude.average", "average", "averages")
    add("aptitude.time_work", "time and work", "time & work", "combined work", "can do a work", "finish a work", "completes a job", "does a job")
    add("aptitude.speed_distance", "speed and distance", "speed & distance", "relative speed", "opposite directions", "train travels")
    add("aptitude.ratio", "ratio", "proportion")
    add("aptitude.probability", "probability")
    add("aptitude.combinatorics", "combination", "permutation")
    add("aptitude.number_system.hcf", "hcf", "greatest common divisor")
    add("aptitude.number_system.lcm", "lcm", "least common multiple")
    add("aptitude.discount", "discount")
    add("aptitude.reverse_percent", "reverse percentage", "original price")
    add("aptitude.remainder", "remainder", "dividend")
    add("aptitude.divisibility", "divisibility by 9", "divisible by 9")
    add("aptitude.partnership", "partnership")
    add("aptitude.combinations_ordered", "permutation", "ordered arrangement")
    add("aptitude.arithmetic_progression", "arithmetic progression", "arithmetic series")
    add("reasoning.clock", "angle between", "clock hands")
    add("reasoning.set_union", "union", "only a", "only b")
    add("reasoning.code_shift", "alphabet shift", "letter position")
    add("reasoning.seating", "seating gaps", "people sit in a row")
    add("reasoning.series", "number series", "arithmetic series")
    add("reasoning.direction_sense", "direction", "displacement")
    add("reasoning.ranking", "rank", "ranking")
    add("reasoning.syllogisms", "syllogism", "all a are b")
    add("sql.joins.row_match", "join", "inner join", "left join")
    add("sql.select.filter", "where", "filter rows")
    add("sql.group_by.having", "group by", "having")
    add("sql.select.distinct", "distinct")
    add("sql.select.offset", "offset", "limit")
    add("sql.joins.cross", "cross join", "cartesian product")
    add("sql.set.union_all", "union all")
    add("dbms.isolation.read_committed", "read committed", "lost update")
    add("os.scheduling.fcfs", "first come first served", "fcfs")
    add("os.scheduling.round_robin", "round robin", "time quantum")
    add("os.memory.page_number", "page number", "virtual page")
    add("os.memory.page_offset", "page offset")
    add("networking.subnetting", "subnet", "ipv4")
    add("networking.packet_segmentation", "packet segmentation", "maximum payload")
    add("networking.bandwidth", "bandwidth")
    add("networking.stop_wait", "stop-and-wait", "stop and wait")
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


def _literal(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    try:
        return ast.literal_eval(value.strip())
    except (SyntaxError, ValueError):
        return None


def _integer_list(value: Any) -> list[int] | None:
    if not isinstance(value, list) or not value or len(value) > 32:
        return None
    if any(type(item) is not int for item in value):
        return None
    return list(value)


def _level_order_tree(value: Any) -> dict[str, Any] | None:
    """Convert an explicit level-order tree into the existing tree DTO."""

    values = _literal(value)
    if not isinstance(values, list) or not 1 <= len(values) <= 32:
        return None
    if any(item is not None and type(item) is not int for item in values) or values[0] is None:
        return None
    nodes: list[dict[str, Any] | None] = [
        None if item is None else {"value": item, "left": None, "right": None}
        for item in values
    ]
    for index, node in enumerate(nodes):
        if node is None:
            continue
        left = 2 * index + 1
        right = left + 1
        if left < len(nodes):
            node["left"] = nodes[left]
        if right < len(nodes):
            node["right"] = nodes[right]
    return nodes[0]


def _graph_mapping(value: Any) -> dict[str, list[str]] | None:
    parsed = _literal(value)
    if not isinstance(parsed, Mapping) or not parsed:
        return None
    graph: dict[str, list[str]] = {}
    for node, neighbors in parsed.items():
        node_key = str(node)
        if not isinstance(neighbors, list):
            return None
        graph[node_key] = [str(neighbor) for neighbor in neighbors]
    if any(neighbor not in graph for neighbors in graph.values() for neighbor in neighbors):
        return None
    return graph


def _tuple_rows(value: Any) -> list[tuple[Any, ...]] | None:
    parsed = _literal(value)
    if not isinstance(parsed, list) or not parsed or len(parsed) > 16:
        return None
    rows: list[tuple[Any, ...]] = []
    for row in parsed:
        if not isinstance(row, (list, tuple)) or not 1 <= len(row) <= 8:
            return None
        if any(type(item) not in (type(None), int, str) for item in row):
            return None
        rows.append(tuple(row))
    return rows


def _input_from_text(raw: str, allowed: set[str], *, allow_literal: bool = False, allow_scalar: bool = False) -> dict[str, Any] | None:
    text = _text(raw)
    if not text:
        return None
    if allow_literal:
        parsed = _literal(text)
        if isinstance(parsed, Mapping):
            values = {str(key): value for key, value in parsed.items() if str(key) in allowed}
            if values:
                if "graph" in allowed and "graph" in values:
                    graph = _graph_mapping(values["graph"])
                    if graph is None:
                        return None
                    values["graph"] = graph
                return values
        if "array" in allowed:
            values = _integer_list(parsed)
            if values is not None:
                return {"array": values}
    if allow_scalar and re.fullmatch(r"\s*-?\d+\s*", text):
        value = int(text)
        if "stairs" in allowed:
            return {"stairs": value}
        if "n" in allowed:
            return {"n": value}
    result: dict[str, Any] = {}
    array_match = _ARRAY_RE.search(text)
    if array_match and "array" in allowed:
        values = _numbers(array_match.group(1))
        if values:
            result["array"] = values
    if {"burst_1", "burst_2", "burst_3"}.issubset(allowed):
        burst_match = re.search(r"bursts?\s*=\s*\[([^\]]+)\]", text, re.I)
        if burst_match:
            values = _numbers(burst_match.group(1))
            if len(values) == 3:
                result.update({f"burst_{index}": value for index, value in enumerate(values, 1)})
    for match in _ASSIGNMENT_RE.finditer(text):
        name = match.group("name").lower()
        if name == "sum":
            name = "target"
        if name == "k" and "target" in allowed and "k" not in allowed:
            name = "target"
        if name == "n" and "stairs" in allowed and "stairs" not in allowed:
            name = "stairs"
        if name == "stairs" and "n" in allowed and "n" not in allowed:
            name = "n"
        if name in allowed and name not in result:
            result[name] = int(match.group("value"))
    if "target" in allowed and "target" not in result:
        match = re.search(r"\b(?:target|goal|sum(?:s? to)?)\s*(?:is|=|of|:)?\s*(-?\d+)", text, re.I)
        if match:
            result["target"] = int(match.group(1))
    if {"left", "right"}.issubset(allowed):
        match = re.search(r"\b(\d+)\s*\^\s*(\d+)\b", text)
        if match:
            result["left"] = int(match.group(1))
            result["right"] = int(match.group(2))
    if "n" in allowed and ("power of two" in text or "power of 2" in text):
        match = re.search(r"\b(?:number|value|integer|n)\s*(?:is|=|:)?\s*(\d+)\b", text, re.I)
        if not match:
            match = re.search(r"\b(\d+)\s+is\s+(?:a\s+)?power\s+of\s+(?:two|2)\b", text, re.I)
        if match:
            result["n"] = int(match.group(1))
    if "n" in allowed and ("is prime" in text or "palindrome" in text or "same forwards" in text or "same forward" in text):
        match = re.search(r"\b(?:number|value|integer)?\s*(\d+)\s+(?:is|reads|returns?)\b", text, re.I)
        if match:
            result["n"] = int(match.group(1))
    if "n" in allowed and "term" in text and ("fibonacci" in text or "previous two" in text or "sum of the previous" in text):
        match = re.search(r"\bterm\s+(\d+)\b", text, re.I)
        if match:
            result["n"] = int(match.group(1))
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
                    if "graph" in values:
                        graph = _graph_mapping(values["graph"])
                        if graph is None:
                            continue
                        values["graph"] = graph
                    return values, f"payload.{field}[{index}].input"
            if "tree" in allowed:
                root_match = re.search(r"\broot\s*=\s*(\[[^\n]+\])", _text(raw), re.I)
                if root_match:
                    tree = _level_order_tree(root_match.group(1))
                    order_match = re.search(r"\b(preorder|inorder|postorder)\b", _question_text(payload))
                    if tree is not None and order_match and "order" in allowed:
                        return {
                            "tree": tree,
                            "order": order_match.group(1),
                        }, f"payload.{field}[{index}].input"
            if "processes" in allowed:
                process_source = raw
                process_match = re.search(r"processes?\s*[:=]\s*(\[[^\n]+\])", _text(raw), re.I)
                if process_match:
                    process_source = process_match.group(1)
                parsed_processes = _tuple_rows(process_source)
                if parsed_processes and "quantum" in allowed:
                    quantum = _input_from_text(_text(raw), {"quantum"}, allow_literal=False)
                    if quantum and len(parsed_processes) <= 20:
                        return {
                            "processes": [list(row_values) for row_values in parsed_processes],
                            "quantum": quantum["quantum"],
                        }, f"payload.{field}[{index}].input"
            if allowed == {"array"} and re.fullmatch(r"\s*-?\d+\s*", _text(raw)) and "bit" in _question_text(payload):
                return {"array": [int(_text(raw))]}, f"payload.{field}[{index}].input"
            if "n" in allowed and ("fibonacci" in _question_text(payload) or "previous two" in _question_text(payload)):
                parsed_sequence = _literal(raw)
                if isinstance(parsed_sequence, list) and parsed_sequence and type(parsed_sequence[0]) is int:
                    return {"n": parsed_sequence[0]}, f"payload.{field}[{index}].input"
            if allowed == {"a", "b", "c", "d"}:
                values = _integer_list(raw)
                if values is not None and len(values) == 4:
                    return {name: value for name, value in zip(("a", "b", "c", "d"), values)}, f"payload.{field}[{index}].input"
            if {"array", "target"}.issubset(allowed):
                parsed_pair = _literal(raw)
                if (
                    isinstance(parsed_pair, list)
                    and len(parsed_pair) == 2
                    and _integer_list(parsed_pair[0]) is not None
                    and type(parsed_pair[1]) is int
                ):
                    return {
                        "array": _integer_list(parsed_pair[0]),
                        "target": parsed_pair[1],
                    }, f"payload.{field}[{index}].input"
            parsed = _input_from_text(_text(raw), allowed, allow_literal=True, allow_scalar=True)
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
        proportion = re.search(
            r"(\d+)\s*%\s*of\s+(?:a|the)\s+(?:number|value)\s+is\s+(\d+).*?\b(?:what\s+is|find)\s+(\d+)\s*%",
            statement,
            re.I,
        )
        if proportion:
            known_percent, known_part, requested_percent = (int(value) for value in proportion.groups())
            if known_percent and (known_part * 100) % known_percent == 0:
                return {
                    "base": (known_part * 100) // known_percent,
                    "percent": requested_percent,
                }, "payload.visible_statement.normalized_units"
    if {"original", "final"}.issubset(allowed):
        change = re.search(
            r"(?:rises?|increases?|falls?|decreases?)\s+from\s+(?:rs\.?|₹)?\s*([\d,]+)\s+to\s+(?:rs\.?|₹)?\s*([\d,]+)",
            statement,
            re.I,
        )
        if change:
            return {
                "original": int(change.group(1).replace(",", "")),
                "final": int(change.group(2).replace(",", "")),
            }, "payload.visible_statement"
    if "first_ratio" in allowed and "second_ratio" in allowed and "total" in allowed:
        ratio = re.search(r"(\d+)\s*[:/]\s*(\d+)", statement)
        total = re.search(r"(?:divide|total|sum|amount)\D+(\d+)", statement, re.I)
        if not total:
            total = re.search(r"(?:rs\.?|₹)\s*([\d,]+).*?\b(?:ratio|between)\b", statement, re.I)
        if ratio and total:
            return {
                "first_ratio": int(ratio.group(1)),
                "second_ratio": int(ratio.group(2)),
                "total": int(total.group(1).replace(",", "")),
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
    if {"days_a", "days_b"}.issubset(allowed):
        match = re.search(
            r"(?:a|person\s*a)\s+(?:can\s+)?(?:do|finish|complete|completes|does).*?\b(\d+)\s+days?.*?(?:b|person\s*b)\s+(?:can\s+)?(?:do|finish|complete|completes|does|in).*?\b(\d+)\s+days?",
            statement,
            re.I,
        )
        if match:
            return {"days_a": int(match.group(1)), "days_b": int(match.group(2))}, "payload.visible_statement"
        match = re.search(
            r"(?:a|person\s*a)\b.*?\b(\d+)\s+days?.*?(?:b|person\s*b)\s+(?:takes?|needs?|works?)\s+(\d+)\s+days?",
            statement,
            re.I,
        )
        if match:
            return {"days_a": int(match.group(1)), "days_b": int(match.group(2))}, "payload.visible_statement"
    if "base" in allowed and "rate" in allowed and "profit" in statement.lower():
        match = re.search(
            r"(?:buys?|purchases?|cost\s+price)\b.*?\b(?:for|is|=)\s*(?:rs\.?|₹)?\s*([\d,]+).*?(\d+)\s*%\s*profit",
            statement,
            re.I,
        )
        if match:
            return {
                "base": int(match.group(1).replace(",", "")),
                "rate": int(match.group(2)),
            }, "payload.visible_statement"
    if "base" in allowed and "up" in allowed and "down" in allowed and numbers:
        percentages = percent_values
        if len(percentages) >= 2:
            return {"base": numbers[0], "up": percentages[0], "down": percentages[1]}, "payload.visible_statement"
    if "first_ratio" in allowed and "second_ratio" in allowed and "value_per_part" in allowed:
        ratio = re.search(r"(\d+)\s*[:/]\s*(\d+)", statement)
        total = re.search(r"(?:total|sum|divid(?:e|ed)|amount)\D+(\d+)", statement, re.I)
        if not total:
            total = re.search(r"(?:rs\.?|₹)\s*([\d,]+).*?\b(?:ratio|between)\b", statement, re.I)
        if ratio and total:
            first, second = int(ratio.group(1)), int(ratio.group(2))
            amount = int(total.group(1).replace(",", ""))
            parts = first + second
            if parts and amount % parts == 0:
                return {"first_ratio": first, "second_ratio": second, "value_per_part": amount // parts}, "payload.visible_statement"
    if "a" in allowed and "b" in allowed:
        match = re.search(r"\b(?:hcf|gcd|lcm)\b\D+(\d+)\D+(\d+)", statement, re.I)
        if match:
            return {"a": int(match.group(1)), "b": int(match.group(2))}, "payload.visible_statement"
    if "base" in allowed and "rate" in allowed and "discount" in statement.lower():
        match = re.search(r"(?:marked price|price)\D+(?:rs\.?|₹)?\s*([\d,]+).*?(\d+)\s*%\s*discount", statement, re.I)
        if match:
            base = int(match.group(1).replace(",", ""))
            if base % 100 == 0:
                base //= 100
            return {"base": base, "rate": int(match.group(2))}, "payload.visible_statement.normalized_units"
    if "dividend" in allowed and "divisor" in allowed:
        match = re.search(r"(\d+)\s+(?:divided|divide)\s+by\s+(\d+)", statement, re.I)
        if match:
            return {"dividend": int(match.group(1)), "divisor": int(match.group(2))}, "payload.visible_statement"
    if {"hundreds", "tens", "ones"}.issubset(allowed):
        match = re.search(r"\b(\d)(\d)(\d)\b", statement)
        if match and ("divisib" in statement.lower() or "multiple of 9" in statement.lower()):
            return {
                "hundreds": int(match.group(1)),
                "tens": int(match.group(2)),
                "ones": int(match.group(3)),
            }, "payload.visible_statement"
    if {"first", "difference", "terms"}.issubset(allowed):
        sequence_match = re.search(r"(?:arithmetic\s+(?:sequence|series)|series)\D*((?:-?\d+\s*,\s*){2,}-?\d+)", statement, re.I)
        if sequence_match:
            sequence = _numbers(sequence_match.group(1))
            differences = [b - a for a, b in zip(sequence, sequence[1:])]
            if len(sequence) >= 3 and len(set(differences)) == 1 and 3 <= len(sequence) <= 8:
                return {
                    "first": sequence[0],
                    "difference": differences[0],
                    "terms": len(sequence),
                }, "payload.visible_statement"
    if {"first", "multiplier", "term"}.issubset(allowed):
        sequence_match = re.search(r"(?:geometric\s+(?:sequence|series)|series)\D*((?:\d+\s*,\s*){2,}\d+)", statement, re.I)
        if sequence_match:
            sequence = _numbers(sequence_match.group(1))
            if len(sequence) >= 2 and sequence[0] and sequence[1] % sequence[0] == 0:
                multiplier = sequence[1] // sequence[0]
                if all(value == sequence[0] * multiplier**index for index, value in enumerate(sequence)):
                    return {
                        "first": sequence[0],
                        "multiplier": multiplier,
                        "term": len(sequence),
                    }, "payload.visible_statement"
    if {"east", "north", "west"}.issubset(allowed):
        matches = {
            direction: re.search(rf"(\d+)\s*(?:km\s*)?{direction}\b", statement, re.I)
            for direction in ("east", "north", "west")
        }
        if all(match for match in matches.values()):
            return {direction: int(match.group(1)) for direction, match in matches.items()}, "payload.visible_statement"
    if {"ahead", "behind"}.issubset(allowed):
        ahead = re.search(r"(\d+)\s+(?:people|persons)\s+ahead", statement, re.I)
        behind = re.search(r"(\d+)\s+(?:people|persons)\s+behind", statement, re.I)
        if ahead and behind:
            return {"ahead": int(ahead.group(1)), "behind": int(behind.group(1))}, "payload.visible_statement"
    return None, None


def bind_question_visualization(candidate: Mapping[str, Any]) -> dict[str, Any]:
    """Build and verify a trace bound to a candidate's visible inputs."""

    payload = candidate.get("payload") if isinstance(candidate.get("payload"), Mapping) else {}
    # Visible high-signal semantics outrank stale imported tags. Explicit
    # patterns remain the fallback when the prompt does not identify a safer
    # concept.
    inferred = _inferred_patterns(candidate, payload)
    # Visible high-signal semantics outrank stale imported tags. Explicit
    # patterns remain the fallback when the prompt is not specific enough.
    patterns = inferred or _pattern_values(candidate, payload)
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
    conceptual = build_question_visual_experience(candidate, reasons=reasons)
    if conceptual is not None:
        return conceptual
    return {
        "status": "unavailable",
        "available": False,
        "pattern": patterns[0] if patterns else None,
        "reason": "; ".join(reasons[:4]) or "no explicit or safely inferred concept pattern",
    }


__all__ = ["bind_question_visualization"]
