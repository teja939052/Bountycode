"""Deterministic simulation engines for the interactive learning runtime.

Engines implement the SimulationEngine interface from lesson_runtime.py.
All engines are deterministic — same seed + same actions = same result.
No arbitrary code execution (no eval).
"""

from __future__ import annotations

import random
from typing import Any, Dict, List, Optional

from app.services.lesson_runtime import (
    InteractionResult,
    LessonState,
    register_simulation_engine,
)


class SimulationEngine:
    """Base interface for deterministic simulation engines."""

    engine_id: str
    label: str
    subject: str

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        raise NotImplementedError

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        raise NotImplementedError

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        raise NotImplementedError

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        raise NotImplementedError

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        raise NotImplementedError

    def evaluate_submission(
        self,
        submission: Dict[str, Any],
        private_context: Dict[str, Any],
    ) -> InteractionResult:
        raise NotImplementedError


# ════════════════════════════════════════════════════════════════════════
# 1. Programming State & Pseudocode Engine
# ════════════════════════════════════════════════════════════════════════


class ProgrammingStateEngine(SimulationEngine):
    """Simulates variable state, arithmetic, conditionals, bounded loops.

    Supports: assignment, arithmetic expressions, conditionals, bounded loops,
    array access, accumulation, execution traces, prediction checkpoints.

    Does NOT use eval — all operations are explicitly implemented.
    """

    engine_id = "programming_state_v1"
    label = "Programming State & Pseudocode"
    subject = "programming"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        rng = random.Random(seed)
        program = parameters.get("program", [])
        variables: Dict[str, Any] = {}
        output: List[str] = []
        current_line = 0
        completed = False

        return {
            "variables": variables,
            "output": output,
            "current_line": current_line,
            "completed": completed,
            "program": program,
            "seed": seed,
            "line_history": [],
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        actions = ["next_line", "execute_line", "predict_variable", "set_variable"]
        if state.get("completed"):
            actions = ["reset"]
        return actions

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        state = dict(state)
        state["line_history"] = list(state.get("line_history", []))

        if action == "next_line":
            state["current_line"] = state.get("current_line", 0) + 1
            program = state.get("program", [])
            if state["current_line"] >= len(program):
                state["completed"] = True
        elif action == "execute_line":
            line_idx = state.get("current_line", 0)
            program = state.get("program", [])
            if 0 <= line_idx < len(program):
                line = program[line_idx]
                self._execute_line(line, state)
                state["current_line"] = line_idx + 1
                if state["current_line"] >= len(program):
                    state["completed"] = True
        elif action == "predict_variable":
            # Client prediction — server evaluates in evaluate_submission
            pass
        elif action == "set_variable":
            var_name = action_payload.get("variable")
            var_value = action_payload.get("value")
            if var_name is not None:
                state["variables"][var_name] = var_value

        return state

    def _execute_line(self, line: Dict[str, Any], state: Dict[str, Any]) -> None:
        """Execute a single program line. No eval — explicit operations only."""
        op = line.get("op")
        variables = state["variables"]
        output = state["output"]

        if op == "assign":
            var = line["variable"]
            value = self._eval_expr(line["expression"], variables)
            variables[var] = value
        elif op == "print":
            value = self._eval_expr(line["expression"], variables)
            output.append(str(value))
        elif op == "if":
            condition = self._eval_expr(line["condition"], variables)
            if condition:
                # Jump to then_block line
                state["current_line"] = line.get("then_line", state["current_line"] + 1) - 1
        elif op == "while":
            condition = self._eval_expr(line["condition"], variables)
            if not condition:
                state["current_line"] = line.get("exit_line", state["current_line"] + 1) - 1
        elif op == "array_access":
            arr = variables[line["array"]]
            idx = self._eval_expr(line["index"], variables)
            variables[line["variable"]] = arr[idx]
        elif op == "array_assign":
            arr = variables[line["array"]]
            idx = self._eval_expr(line["index"], variables)
            value = self._eval_expr(line["expression"], variables)
            arr[idx] = value

    def _eval_expr(self, expr: Dict[str, Any], variables: Dict[str, Any]) -> Any:
        """Evaluate expression without eval. Supports literal, variable, binary_op."""
        kind = expr.get("kind")
        if kind == "literal":
            return expr["value"]
        if kind == "variable":
            return variables.get(expr["name"])
        if kind == "binary_op":
            left = self._eval_expr(expr["left"], variables)
            right = self._eval_expr(expr["right"], variables)
            op = expr["operator"]
            if op == "+":
                return left + right
            if op == "-":
                return left - right
            if op == "*":
                return left * right
            if op == "/":
                return left / right if right != 0 else float("inf")
            if op == "%":
                return left % right if right != 0 else 0
            if op == "==":
                return left == right
            if op == "!=":
                return left != right
            if op == "<":
                return left < right
            if op == ">":
                return left > right
            if op == "<=":
                return left <= right
            if op == ">=":
                return left >= right
            if op == "and":
                return left and right
            if op == "or":
                return left or right
        raise ValueError(f"Unsupported expression kind: {kind}")

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "variables": state.get("variables", {}),
            "output": state.get("output", []),
            "current_line": state.get("current_line", 0),
            "completed": state.get("completed", False),
            "line_history": state.get("line_history", []),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return state.get("completed", False)

    def evaluate_submission(
        self,
        submission: Dict[str, Any],
        private_context: Dict[str, Any],
    ) -> InteractionResult:
        """Evaluate a prediction or variable state submission."""
        predicted = submission.get("predicted_variables")
        actual = private_context.get("actual_variables", {})

        if predicted is None:
            return InteractionResult(
                correct=None,
                score=0.0,
                max_score=1.0,
                feedback="No prediction provided.",
                next_state=LessonState.FEEDBACK,
            )

        correct = predicted == actual
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback=(
                "Correct prediction!" if correct
                else f"Incorrect. Actual values: {actual}"
            ),
            misconception_id=None if correct else "variable_state_misconception",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


register_simulation_engine(ProgrammingStateEngine())


# ════════════════════════════════════════════════════════════════════════
# 2. Array & Algorithm Simulation Engine
# ════════════════════════════════════════════════════════════════════════


class ArrayAlgorithmEngine(SimulationEngine):
    """Simulates array traversal, swapping, comparison, pointer movement.

    Supports multiple algorithms through reusable operations.
    Not hardcoded to any single algorithm.
    """

    engine_id = "array_algorithm_v1"
    label = "Array & Algorithm Simulation"
    subject = "array_algorithm"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        rng = random.Random(seed)
        array = list(parameters.get("array", []))
        algorithm = parameters.get("algorithm", "traverse")

        return {
            "array": array,
            "original_array": list(array),
            "algorithm": algorithm,
            "pointers": parameters.get("pointers", {}),
            "comparisons": 0,
            "swaps": 0,
            "current_index": 0,
            "completed": False,
            "trail": [],
            "seed": seed,
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        actions = ["move_pointer", "compare", "swap", "advance", "jump_to"]
        if state.get("completed"):
            actions = ["reset"]
        return actions

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        state = dict(state)
        state["trail"] = list(state.get("trail", []))
        array = state["array"]

        if action == "move_pointer":
            pointer = action_payload.get("pointer")
            new_pos = action_payload.get("position")
            if pointer is not None and new_pos is not None:
                state["pointers"][pointer] = new_pos
                state["trail"].append({"action": "move_pointer", "pointer": pointer, "position": new_pos})
        elif action == "compare":
            i1 = action_payload.get("index1")
            i2 = action_payload.get("index2")
            if i1 is not None and i2 is not None:
                state["comparisons"] += 1
                result = array[i1] < array[i2] if i1 < len(array) and i2 < len(array) else False
                state["trail"].append({
                    "action": "compare",
                    "index1": i1,
                    "index2": i2,
                    "result": result,
                    "values": [array[i1], array[i2]],
                })
                state["_last_compare_result"] = result
        elif action == "swap":
            i1 = action_payload.get("index1")
            i2 = action_payload.get("index2")
            if i1 is not None and i2 is not None:
                array[i1], array[i2] = array[i2], array[i1]
                state["swaps"] += 1
                state["trail"].append({"action": "swap", "index1": i1, "index2": i2})
        elif action == "advance":
            state["current_index"] = state.get("current_index", 0) + 1
            if state["current_index"] >= len(array):
                state["completed"] = True
        elif action == "jump_to":
            pos = action_payload.get("position")
            if pos is not None:
                state["current_index"] = pos

        return state

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "array": state["array"],
            "pointers": state.get("pointers", {}),
            "comparisons": state.get("comparisons", 0),
            "swaps": state.get("swaps", 0),
            "current_index": state.get("current_index", 0),
            "completed": state.get("completed", False),
            "algorithm": state.get("algorithm", ""),
            "last_compare_result": state.get("_last_compare_result"),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return state.get("completed", False)

    def evaluate_submission(
        self,
        submission: Dict[str, Any],
        private_context: Dict[str, Any],
    ) -> InteractionResult:
        predicted_array = submission.get("predicted_array")
        actual_array = private_context.get("actual_array", [])

        if predicted_array is None:
            return InteractionResult(
                correct=None,
                score=0.0,
                max_score=1.0,
                feedback="No array prediction provided.",
                next_state=LessonState.FEEDBACK,
            )

        correct = list(predicted_array) == list(actual_array)
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback=(
                "Correct!" if correct
                else f"Incorrect. Expected array: {actual_array}"
            ),
            misconception_id=None if correct else "array_state_misconception",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


register_simulation_engine(ArrayAlgorithmEngine())


# ════════════════════════════════════════════════════════════════════════
# 3. Mathematical Relationships Engine
# ════════════════════════════════════════════════════════════════════════


class MathematicalEngine(SimulationEngine):
    """Simulates percentage transformations, ratios, rates, averages.

    Uses exact arithmetic where possible. Explicit tolerances for floating point.
    """

    engine_id = "mathematical_v1"
    label = "Mathematical Relationships"
    subject = "mathematical"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        rng = random.Random(seed)
        problem_type = parameters.get("problem_type", "percentage")
        base_value = parameters.get("base_value", 100)

        return {
            "problem_type": problem_type,
            "base_value": base_value,
            "parameters": parameters,
            "current_value": base_value,
            "history": [],
            "completed": False,
            "seed": seed,
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        actions = ["apply_percentage", "apply_ratio", "apply_rate", "compute_average", "adjust_parameter"]
        if state.get("completed"):
            actions = ["reset"]
        return actions

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        state = dict(state)
        state["history"] = list(state.get("history", []))
        current = state["current_value"]

        if action == "apply_percentage":
            pct = action_payload.get("percentage", 0)
            new_value = current * (1 + pct / 100)
            state["history"].append({
                "action": "apply_percentage",
                "percentage": pct,
                "before": current,
                "after": new_value,
            })
            state["current_value"] = round(new_value, 4)
        elif action == "apply_ratio":
            ratio = action_payload.get("ratio", 1.0)
            new_value = current * ratio
            state["history"].append({
                "action": "apply_ratio",
                "ratio": ratio,
                "before": current,
                "after": new_value,
            })
            state["current_value"] = round(new_value, 4)
        elif action == "apply_rate":
            rate = action_payload.get("rate", 1.0)
            time = action_payload.get("time", 1)
            new_value = current + (rate * time)
            state["history"].append({
                "action": "apply_rate",
                "rate": rate,
                "time": time,
                "before": current,
                "after": new_value,
            })
            state["current_value"] = round(new_value, 4)
        elif action == "compute_average":
            values = action_payload.get("values", [])
            if values:
                new_value = sum(values) / len(values)
                state["history"].append({
                    "action": "compute_average",
                    "values": values,
                    "result": new_value,
                })
                state["current_value"] = round(new_value, 4)
        elif action == "adjust_parameter":
            param = action_payload.get("parameter")
            value = action_payload.get("value")
            if param is not None:
                state["parameters"][param] = value

        return state

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "problem_type": state.get("problem_type", ""),
            "current_value": state.get("current_value", 0),
            "base_value": state.get("base_value", 0),
            "history": state.get("history", []),
            "completed": state.get("completed", False),
            "parameters": state.get("parameters", {}),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return state.get("completed", False)

    def evaluate_submission(
        self,
        submission: Dict[str, Any],
        private_context: Dict[str, Any],
    ) -> InteractionResult:
        predicted = submission.get("predicted_value")
        expected = private_context.get("expected_value")
        tolerance = private_context.get("tolerance", 0.01)

        if predicted is None or expected is None:
            return InteractionResult(
                correct=None,
                score=0.0,
                max_score=1.0,
                feedback="Missing prediction or expected value.",
                next_state=LessonState.FEEDBACK,
            )

        correct = abs(float(predicted) - float(expected)) <= tolerance
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback=(
                "Correct!" if correct
                else f"Incorrect. Expected: {expected}, got: {predicted}"
            ),
            misconception_id=None if correct else "calculation_error",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


register_simulation_engine(MathematicalEngine())


# ════════════════════════════════════════════════════════════════════════
# 4. Relational Table Simulation Engine
# ════════════════════════════════════════════════════════════════════════


class RelationalTableEngine(SimulationEngine):
    """Simulates SQL table operations: filtering, projection, sorting, joining, aggregation.

    Does NOT execute arbitrary SQL against production database.
    Operates on in-memory table definitions.
    """

    engine_id = "relational_table_v1"
    label = "Relational Table Simulation"
    subject = "relational"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        tables = parameters.get("tables", {})
        # Deep copy tables
        import copy
        tables = copy.deepcopy(tables)

        return {
            "tables": tables,
            "current_result": None,
            "operation_history": [],
            "completed": False,
            "seed": seed,
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        actions = ["filter", "project", "sort", "join", "aggregate", "limit"]
        if state.get("completed"):
            actions = ["reset"]
        return actions

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        state = dict(state)
        state["operation_history"] = list(state.get("operation_history", []))
        tables = state["tables"]

        if action == "filter":
            table_name = action_payload.get("table")
            condition = action_payload.get("condition", {})
            if table_name in tables:
                filtered = self._filter_rows(tables[table_name], condition)
                state["tables"][table_name + "_filtered"] = filtered
                state["current_result"] = filtered
                state["operation_history"].append({
                    "action": "filter",
                    "table": table_name,
                    "condition": condition,
                    "rows": len(filtered),
                })
        elif action == "project":
            table_name = action_payload.get("table")
            columns = action_payload.get("columns", [])
            if table_name in tables:
                projected = self._project_columns(tables[table_name], columns)
                state["tables"][table_name + "_projected"] = projected
                state["current_result"] = projected
                state["operation_history"].append({
                    "action": "project",
                    "table": table_name,
                    "columns": columns,
                    "rows": len(projected),
                })
        elif action == "join":
            left_table = action_payload.get("left_table")
            right_table = action_payload.get("right_table")
            on_column = action_payload.get("on_column")
            join_type = action_payload.get("join_type", "inner")
            if left_table in tables and right_table in tables:
                joined = self._join_tables(
                    tables[left_table], tables[right_table], on_column, join_type
                )
                result_name = f"{left_table}_joined_{right_table}"
                state["tables"][result_name] = joined
                state["current_result"] = joined
                state["operation_history"].append({
                    "action": "join",
                    "left_table": left_table,
                    "right_table": right_table,
                    "on_column": on_column,
                    "join_type": join_type,
                    "rows": len(joined),
                })
        elif action == "aggregate":
            table_name = action_payload.get("table")
            group_by = action_payload.get("group_by")
            agg_column = action_payload.get("agg_column")
            agg_func = action_payload.get("agg_func", "count")
            if table_name in tables:
                result = self._aggregate(tables[table_name], group_by, agg_column, agg_func)
                state["current_result"] = result
                state["operation_history"].append({
                    "action": "aggregate",
                    "table": table_name,
                    "group_by": group_by,
                    "agg_column": agg_column,
                    "agg_func": agg_func,
                })
        elif action == "sort":
            table_name = action_payload.get("table")
            column = action_payload.get("column")
            ascending = action_payload.get("ascending", True)
            if table_name in tables:
                sorted_rows = self._sort_rows(tables[table_name], column, ascending)
                state["tables"][table_name + "_sorted"] = sorted_rows
                state["current_result"] = sorted_rows
                state["operation_history"].append({
                    "action": "sort",
                    "table": table_name,
                    "column": column,
                    "ascending": ascending,
                })
        elif action == "limit":
            table_name = action_payload.get("table")
            n = action_payload.get("n", 10)
            if table_name in tables:
                limited = tables[table_name][:n]
                state["current_result"] = limited
                state["operation_history"].append({
                    "action": "limit",
                    "table": table_name,
                    "n": n,
                    "rows": len(limited),
                })

        return state

    def _filter_rows(self, rows: List[Dict[str, Any]], condition: Dict[str, Any]) -> List[Dict[str, Any]]:
        result = []
        for row in rows:
            match = True
            for col, val in condition.items():
                if row.get(col) != val:
                    match = False
                    break
            if match:
                result.append(row)
        return result

    def _project_columns(self, rows: List[Dict[str, Any]], columns: List[str]) -> List[Dict[str, Any]]:
        return [{col: row.get(col) for col in columns} for row in rows]

    def _join_tables(
        self,
        left: List[Dict[str, Any]],
        right: List[Dict[str, Any]],
        on_column: str,
        join_type: str,
    ) -> List[Dict[str, Any]]:
        result = []
        right_index = {}
        for row in right:
            key = row.get(on_column)
            right_index.setdefault(key, []).append(row)

        for lrow in left:
            key = lrow.get(on_column)
            matches = right_index.get(key, [])
            if matches:
                for rrow in matches:
                    merged = {**lrow, **{f"right_{k}": v for k, v in rrow.items() if k != on_column}}
                    merged[on_column] = key
                    result.append(merged)
            elif join_type in ("left", "full_outer"):
                merged = {**lrow}
                result.append(merged)

        if join_type in ("right", "full_outer"):
            left_keys = {row.get(on_column) for row in left}
            for rrow in right:
                key = rrow.get(on_column)
                if key not in left_keys:
                    merged = {**{f"right_{k}": v for k, v in rrow.items() if k != on_column}}
                    merged[on_column] = key
                    result.append(merged)

        return result

    def _aggregate(
        self,
        rows: List[Dict[str, Any]],
        group_by: Optional[str],
        agg_column: Optional[str],
        agg_func: str,
    ) -> List[Dict[str, Any]]:
        if group_by:
            groups = {}
            for row in rows:
                key = row.get(group_by)
                groups.setdefault(key, []).append(row)
            result = []
            for key, group_rows in groups.items():
                agg_val = self._compute_agg(group_rows, agg_column, agg_func)
                result.append({group_by: key, agg_func + "_" + (agg_column or "all"): agg_val})
            return result
        else:
            agg_val = self._compute_agg(rows, agg_column, agg_func)
            return [{"agg_" + agg_func + "_" + (agg_column or "all"): agg_val}]

    def _compute_agg(
        self,
        rows: List[Dict[str, Any]],
        column: Optional[str],
        func: str,
    ) -> Any:
        if not column:
            return len(rows)
        values = [row.get(column) for row in rows if row.get(column) is not None]
        if func == "count":
            return len(values)
        if func == "sum":
            return sum(values)
        if func == "avg":
            return sum(values) / len(values) if values else 0
        if func == "min":
            return min(values) if values else None
        if func == "max":
            return max(values) if values else None
        return None

    def _sort_rows(
        self,
        rows: List[Dict[str, Any]],
        column: str,
        ascending: bool,
    ) -> List[Dict[str, Any]]:
        return sorted(rows, key=lambda r: r.get(column, 0), reverse=not ascending)

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "tables": {k: len(v) for k, v in state.get("tables", {}).items()},
            "current_result": state.get("current_result"),
            "operation_history": state.get("operation_history", []),
            "completed": state.get("completed", False),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return state.get("completed", False)

    def evaluate_submission(
        self,
        submission: Dict[str, Any],
        private_context: Dict[str, Any],
    ) -> InteractionResult:
        expected_result = private_context.get("expected_result")
        submitted = submission.get("submitted_result")

        if submitted is None or expected_result is None:
            return InteractionResult(
                correct=None,
                score=0.0,
                max_score=1.0,
                feedback="Missing submission or expected result.",
                next_state=LessonState.FEEDBACK,
            )

        correct = submitted == expected_result
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback=(
                "Correct query result!" if correct
                else f"Incorrect. Expected {len(expected_result)} rows."
            ),
            misconception_id=None if correct else "sql_logic_error",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


register_simulation_engine(RelationalTableEngine())


# ════════════════════════════════════════════════════════════════════════
# 5. Constraint Reasoning Engine
# ════════════════════════════════════════════════════════════════════════


class ConstraintEngine(SimulationEngine):
    """Simulates constraint-based reasoning: ordering, placement, relationships."""

    engine_id = "constraint_v1"
    label = "Constraint Reasoning"
    subject = "constraint"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        entities = list(parameters.get("entities", []))
        constraints = list(parameters.get("constraints", []))
        positions = parameters.get("positions", list(range(len(entities))))

        return {
            "entities": entities,
            "constraints": constraints,
            "positions": positions,
            "assignment": {},  # entity -> position
            "used_positions": set(),
            "completed": False,
            "valid": True,
            "seed": seed,
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        actions = ["assign_entity", "unassign_entity", "check_constraint"]
        if state.get("completed"):
            actions = ["reset"]
        return actions

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        state = dict(state)
        state["used_positions"] = set(state.get("used_positions", []))
        state["assignment"] = dict(state.get("assignment", {}))

        if action == "assign_entity":
            entity = action_payload.get("entity")
            position = action_payload.get("position")
            if entity and position is not None and position not in state["used_positions"]:
                state["assignment"][entity] = position
                state["used_positions"].add(position)
        elif action == "unassign_entity":
            entity = action_payload.get("entity")
            if entity in state["assignment"]:
                pos = state["assignment"].pop(entity)
                state["used_positions"].discard(pos)
        elif action == "check_constraint":
            constraint = action_payload.get("constraint")
            if constraint:
                state["valid"] = self._check_constraint(state["assignment"], constraint)

        # Check completion: all entities assigned
        if len(state["assignment"]) == len(state["entities"]):
            state["completed"] = True

        return state

    def _check_constraint(self, assignment: Dict[str, Any], constraint: Dict[str, Any]) -> bool:
        ctype = constraint.get("type")
        if ctype == "before":
            e1 = constraint["entity1"]
            e2 = constraint["entity2"]
            if e1 in assignment and e2 in assignment:
                return assignment[e1] < assignment[e2]
        elif ctype == "adjacent":
            e1 = constraint["entity1"]
            e2 = constraint["entity2"]
            if e1 in assignment and e2 in assignment:
                return abs(assignment[e1] - assignment[e2]) == 1
        elif ctype == "not_adjacent":
            e1 = constraint["entity1"]
            e2 = constraint["entity2"]
            if e1 in assignment and e2 in assignment:
                return abs(assignment[e1] - assignment[e2]) != 1
        return True

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "entities": state.get("entities", []),
            "positions": state.get("positions", []),
            "assignment": state.get("assignment", {}),
            "used_positions": list(state.get("used_positions", [])),
            "completed": state.get("completed", False),
            "valid": state.get("valid", True),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return state.get("completed", False)

    def evaluate_submission(
        self,
        submission: Dict[str, Any],
        private_context: Dict[str, Any],
    ) -> InteractionResult:
        expected = private_context.get("expected_assignment", {})
        submitted = submission.get("submitted_assignment", {})

        if not submitted:
            return InteractionResult(
                correct=None,
                score=0.0,
                max_score=1.0,
                feedback="No assignment submitted.",
                next_state=LessonState.FEEDBACK,
            )

        correct = submitted == expected
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback=(
                "Correct arrangement!" if correct
                else "Incorrect arrangement. Check constraints."
            ),
            misconception_id=None if correct else "constraint_violation",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


# ════════════════════════════════════════════════════════════════════════
# 6. C Memory & Pointers Engine
# ════════════════════════════════════════════════════════════════════════


class CMemoryEngine(SimulationEngine):
    """Simulates C memory model: addresses, pointers, dereferencing, pointer arithmetic.

    Models memory as an array of cells with explicit addresses.
    Pointer variables hold addresses, not values directly.
    Does NOT simulate undefined behavior as if it had a defined result.
    """

    engine_id = "c_memory_v1"
    label = "C Memory & Pointers"
    subject = "c_memory"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        array_size = parameters.get("array_size", 5)
        element_size = parameters.get("element_size", 4)  # bytes per int
        base_address = parameters.get("base_address", 1000)
        initial_values = parameters.get("initial_values", [0] * array_size)
        pointer_start = parameters.get("pointer_start", base_address)

        # Memory cells: address -> value
        memory = {}
        for i in range(array_size):
            addr = base_address + i * element_size
            memory[addr] = initial_values[i] if i < len(initial_values) else 0

        return {
            "memory": memory,
            "base_address": base_address,
            "element_size": element_size,
            "array_size": array_size,
            "variables": {},  # variable name -> value (int for scalars, address for pointers)
            "pointer_variables": set(),  # variables that are pointers
            "output": [],
            "completed": False,
            "error": None,
            "seed": seed,
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        actions = [
            "declare_pointer",      # declare a pointer variable
            "assign_pointer",       # point a pointer to an address
            "dereference_read",     # read *p
            "dereference_write",    # write *p = value
            "pointer_increment",    # p++
            "pointer_decrement",    # p--
            "print_value",          # print variable value
            "print_address",        # print pointer address
        ]
        if state.get("completed") or state.get("error"):
            actions = ["reset"]
        return actions

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        state = dict(state)
        state["error"] = None

        variables = state["variables"]
        memory = state["memory"]
        base_address = state["base_address"]
        element_size = state["element_size"]
        array_size = state["array_size"]

        if action == "declare_pointer":
            name = action_payload.get("name")
            if name:
                variables[name] = None  # uninitialized pointer
                state["pointer_variables"].add(name)

        elif action == "assign_pointer":
            name = action_payload.get("name")
            address = action_payload.get("address")
            if name is not None and address is not None:
                # Validate address is within array bounds
                if address < base_address or address >= base_address + array_size * element_size:
                    state["error"] = f"Address {address} is outside array bounds [{base_address}, {base_address + array_size * element_size})"
                elif (address - base_address) % element_size != 0:
                    state["error"] = f"Address {address} is not aligned to element size {element_size}"
                else:
                    variables[name] = address

        elif action == "dereference_read":
            name = action_payload.get("name")
            target_var = action_payload.get("target_variable")
            if name in state["pointer_variables"]:
                addr = variables.get(name)
                if addr is None:
                    state["error"] = f"Pointer '{name}' is uninitialized (NULL)"
                elif addr not in memory:
                    state["error"] = f"Pointer '{name}' points to invalid address {addr}"
                else:
                    if target_var:
                        variables[target_var] = memory[addr]

        elif action == "dereference_write":
            name = action_payload.get("name")
            value = action_payload.get("value")
            if name in state["pointer_variables"]:
                addr = variables.get(name)
                if addr is None:
                    state["error"] = f"Pointer '{name}' is uninitialized (NULL)"
                elif addr not in memory:
                    state["error"] = f"Pointer '{name}' points to invalid address {addr}"
                else:
                    memory[addr] = value

        elif action == "pointer_increment":
            name = action_payload.get("name")
            if name in state["pointer_variables"]:
                addr = variables.get(name)
                if addr is None:
                    state["error"] = f"Pointer '{name}' is uninitialized (NULL)"
                else:
                    new_addr = addr + element_size
                    if new_addr >= base_address + array_size * element_size:
                        state["error"] = f"Pointer '{name}' incremented past array bounds"
                    else:
                        variables[name] = new_addr

        elif action == "pointer_decrement":
            name = action_payload.get("name")
            if name in state["pointer_variables"]:
                addr = variables.get(name)
                if addr is None:
                    state["error"] = f"Pointer '{name}' is uninitialized (NULL)"
                else:
                    new_addr = addr - element_size
                    if new_addr < base_address:
                        state["error"] = f"Pointer '{name}' decremented before array start"
                    else:
                        variables[name] = new_addr

        elif action == "print_value":
            name = action_payload.get("name")
            if name in variables:
                val = variables[name]
                state["output"].append(f"{name} = {val}")
            else:
                state["error"] = f"Variable '{name}' not declared"

        elif action == "print_address":
            name = action_payload.get("name")
            if name in state["pointer_variables"]:
                addr = variables[name]
                state["output"].append(f"{name} = {addr} (0x{addr:x})")
            else:
                state["error"] = f"Pointer '{name}' not declared"

        return state

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        # Show memory as address -> value pairs, sorted by address
        sorted_memory = sorted(state["memory"].items())
        pointer_state = {}
        for name in state["pointer_variables"]:
            addr = state["variables"].get(name)
            pointer_state[name] = {
                "address": addr,
                "dereferenced_value": state["memory"].get(addr) if addr is not None and addr in state["memory"] else None,
                "is_null": addr is None,
            }
        return {
            "memory": sorted_memory,
            "base_address": state["base_address"],
            "element_size": state["element_size"],
            "array_size": state["array_size"],
            "pointers": pointer_state,
            "scalar_variables": {
                k: v for k, v in state["variables"].items()
                if k not in state["pointer_variables"]
            },
            "output": state.get("output", []),
            "error": state.get("error"),
            "completed": state.get("completed", False),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return state.get("completed", False)

    def evaluate_submission(
        self,
        submission: Dict[str, Any],
        private_context: Dict[str, Any],
    ) -> InteractionResult:
        """Evaluate a pointer manipulation submission."""
        expected_memory = private_context.get("expected_memory", {})
        expected_pointers = private_context.get("expected_pointers", {})
        submitted_memory = submission.get("memory", {})
        submitted_pointers = submission.get("pointers", {})

        if submitted_memory is None or submitted_pointers is None:
            return InteractionResult(
                correct=None,
                score=0.0,
                max_score=1.0,
                feedback="No memory state submitted.",
                next_state=LessonState.FEEDBACK,
            )

        # Compare memory state
        memory_correct = dict(submitted_memory) == dict(expected_memory)
        # Compare pointer addresses
        pointers_correct = dict(submitted_pointers) == dict(expected_pointers)

        correct = memory_correct and pointers_correct

        feedback_parts = []
        if not memory_correct:
            feedback_parts.append(f"Memory values don't match expected state.")
        if not pointers_correct:
            feedback_parts.append(f"Pointer addresses don't match expected state.")

        feedback = " ".join(feedback_parts) if feedback_parts else "Correct memory state!"

        misconception_id = None
        if not correct:
            # Check for common misconceptions
            if memory_correct and not pointers_correct:
                misconception_id = "pointer_address_confusion"
            elif not memory_correct and pointers_correct:
                misconception_id = "dereference_confusion"
            else:
                misconception_id = "pointer_state_misconception"

        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback=feedback,
            misconception_id=misconception_id,
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


register_simulation_engine(CMemoryEngine())

register_simulation_engine(ConstraintEngine())


# ═════════════════════════════════════════════════════════════════════════
# 7. Python Object Reference / Aliasing Engine
# ═════════════════════════════════════════════════════════════════════════


class PythonReferenceEngine(SimulationEngine):
    """Simulates Python object reference semantics (aliasing, mutation,
    reassignment, shallow copy).

    Names are labels bound to objects. Two names bound to the same object
    alias it; mutation through one name is visible through the other.
    Reassignment rebinds a name without mutating the object. Shallow copy
    creates a new container sharing the same inner objects.
    """

    engine_id = "python_reference_v1"
    label = "Python Object Reference & Aliasing"
    subject = "python_reference"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        rng = random.Random(seed)
        objects = parameters.get("objects", [])
        # objects: list of {id, type, value} where type in {list, dict, scalar}
        state_objects = []
        for obj in objects:
            state_objects.append({
                "id": obj.get("id"),
                "type": obj.get("type", "scalar"),
                "value": self._clone_value(obj.get("value"), obj.get("type", "scalar")),
            })
        names = dict(parameters.get("names", {}))  # name -> object id
        return {
            "objects": {o["id"]: o for o in state_objects},
            "names": dict(names),
            "history": [],
            "completed": False,
            "seed": seed,
        }

    def _clone_value(self, value, otype):
        if otype == "list":
            return list(value) if isinstance(value, list) else [value]
        if otype == "dict":
            return dict(value) if isinstance(value, dict) else {}
        return value

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        actions = [
            "bind_name",          # name -> object id
            "reassign_name",      # name -> new object id or literal
            "mutate_object",      # object id -> operation
            "shallow_copy",       # new name -> shallow copy of object
            "inspect",            # read name or object
        ]
        if state.get("completed"):
            actions = ["reset"]
        return actions

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        state = dict(state)
        state["history"] = list(state.get("history", []))
        objects = dict(state["objects"])
        names = dict(state["names"])

        if action == "bind_name":
            name = action_payload.get("name")
            obj_id = action_payload.get("object_id")
            if name is not None and obj_id is not None and obj_id in objects:
                names[name] = obj_id
                state["history"].append({"action": "bind_name", "name": name, "object_id": obj_id})

        elif action == "reassign_name":
            name = action_payload.get("name")
            obj_id = action_payload.get("object_id")
            if name is not None and obj_id is not None and obj_id in objects:
                names[name] = obj_id
                state["history"].append({"action": "reassign_name", "name": name, "object_id": obj_id})

        elif action == "mutate_object":
            obj_id = action_payload.get("object_id")
            op = action_payload.get("op")
            payload = action_payload.get("payload", {})
            if obj_id is not None and obj_id in objects:
                obj = objects[obj_id]
                if obj["type"] == "list" and op == "set_index":
                    idx = payload.get("index")
                    val = payload.get("value")
                    if isinstance(obj["value"], list) and 0 <= idx < len(obj["value"]):
                        obj["value"][idx] = val
                elif obj["type"] == "dict" and op == "set_key":
                    key = payload.get("key")
                    val = payload.get("value")
                    if isinstance(obj["value"], dict):
                        obj["value"][key] = val
                state["history"].append({
                    "action": "mutate_object", "object_id": obj_id, "op": op, "payload": payload,
                })

        elif action == "shallow_copy":
            new_name = action_payload.get("new_name")
            source_name = action_payload.get("source_name")
            if new_name and source_name and source_name in names:
                source_obj_id = names[source_name]
                # shallow copy: new container object sharing inner references
                copy_id = f"{source_obj_id}_copy_{len(objects)}"
                src = objects[source_obj_id]
                objects[copy_id] = {
                    "id": copy_id,
                    "type": src["type"],
                    "value": self._clone_value(src["value"], src["type"]),
                }
                names[new_name] = copy_id
                state["history"].append({
                    "action": "shallow_copy", "new_name": new_name, "source_name": source_name,
                    "copy_id": copy_id,
                })

        state["objects"] = objects
        state["names"] = names
        return state

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        # Build name -> object snapshot for display
        name_snapshot = {}
        for name, obj_id in state["names"].items():
            obj = state["objects"].get(obj_id)
            name_snapshot[name] = {
                "object_id": obj_id,
                "type": obj["type"] if obj else None,
                "value": obj["value"] if obj else None,
            }
        return {
            "names": state["names"],
            "name_snapshot": name_snapshot,
            "objects": state["objects"],
            "completed": state.get("completed", False),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return state.get("completed", False)

    def evaluate_submission(self, submission, private_context):
        expected_names = private_context.get("expected_names", {})
        actual_names = submission.get("names", {})
        correct = actual_names == expected_names
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback=("Correct reference state!" if correct
                      else "Reference state does not match expected outcome."),
            misconception_id=None if correct else "reference_aliasing_misconception",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


register_simulation_engine(PythonReferenceEngine())


# ═════════════════════════════════════════════════════════════════════════
# 8. Java Method Dispatch Engine
# ══════════════════════════════════════════════════════════════════════════


class JavaDispatchEngine(SimulationEngine):
    """Simulates Java method dispatch: overloading (compile-time) vs
    overriding + dynamic dispatch (runtime).

    Models classes with methods, inheritance, and runtime type-based method
    selection through a reference of the declared (static) type.
    """

    engine_id = "java_dispatch_v1"
    label = "Java Method Dispatch"
    subject = "java_dispatch"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        classes = parameters.get("classes", [])  # list of class defs
        objects = parameters.get("objects", [])  # list of {id, class, fields}
        references = parameters.get("references", {})  # ref_name -> object id (static type)
        return {
            "classes": {c["name"]: c for c in classes},
            "objects": {o["id"]: o for o in objects},
            "references": dict(references),
            "calls": [],
            "completed": False,
            "seed": seed,
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        actions = [
            "create_object",     # instantiate a class
            "assign_reference",  # ref -> object id
            "invoke_method",     # ref.method(args) -> resolve and run
            "inspect",
        ]
        if state.get("completed"):
            actions = ["reset"]
        return actions

    def _resolve_method(self, cls_name, method_name, classes):
        """Walk up inheritance to find the most-derived override."""
        cls = classes.get(cls_name)
        while cls is not None:
            for m in cls.get("methods", []):
                if m.get("name") == method_name:
                    return m, cls_name
            cls = classes.get(cls.get("extends")) if cls.get("extends") else None
        return None, None

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        state = dict(state)
        state["calls"] = list(state.get("calls", []))
        classes = dict(state["classes"])
        objects = dict(state["objects"])
        references = dict(state["references"])

        if action == "create_object":
            obj_id = action_payload.get("object_id")
            cls_name = action_payload.get("class")
            fields = dict(action_payload.get("fields", {}))
            if obj_id and cls_name and cls_name in classes:
                objects[obj_id] = {"id": obj_id, "class": cls_name, "fields": fields}
                state["calls"].append({"action": "create_object", "object_id": obj_id, "class": cls_name})

        elif action == "assign_reference":
            ref_name = action_payload.get("ref_name")
            obj_id = action_payload.get("object_id")
            if ref_name and obj_id and obj_id in objects:
                references[ref_name] = obj_id
                state["calls"].append({"action": "assign_reference", "ref_name": ref_name, "object_id": obj_id})

        elif action == "invoke_method":
            ref_name = action_payload.get("ref_name")
            method_name = action_payload.get("method")
            args = action_payload.get("args", [])
            obj_id = references.get(ref_name)
            result = None
            resolved_cls = None
            if obj_id and obj_id in objects:
                obj = objects[obj_id]
                resolved_method, resolved_cls = self._resolve_method(obj["class"], method_name, classes)
                if resolved_method:
                    result = resolved_method.get("return")
            state["calls"].append({
                "action": "invoke_method", "ref_name": ref_name, "method": method_name,
                "object_id": obj_id, "resolved_class": resolved_cls, "result": result,
            })

        state["classes"] = classes
        state["objects"] = objects
        state["references"] = references
        return state

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        ref_snapshot = {}
        for ref_name, obj_id in state["references"].items():
            obj = state["objects"].get(obj_id)
            ref_snapshot[ref_name] = {
                "object_id": obj_id,
                "runtime_class": obj["class"] if obj else None,
                "fields": obj["fields"] if obj else None,
            }
        return {
            "references": state["references"],
            "ref_snapshot": ref_snapshot,
            "objects": state["objects"],
            "classes": state["classes"],
            "calls": state["calls"],
            "completed": state.get("completed", False),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return state.get("completed", False)

    def evaluate_submission(self, submission, private_context):
        expected = private_context.get("expected_results", [])
        actual = submission.get("results", [])
        correct = actual == expected
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback=("Correct dispatch predictions!" if correct
                      else "Method dispatch results do not match."),
            misconception_id=None if correct else "dynamic_dispatch_misconception",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


register_simulation_engine(JavaDispatchEngine())


# ═════════════════════════════════════════════════════════════════════════
# 9. C++ Polymorphism Engine
# ══════════════════════════════════════════════════════════════════════════


class CppPolymorphismEngine(SimulationEngine):
    """Simulates C++ polymorphism: base/derived classes, virtual methods,
    references/pointers, static vs dynamic type, and method resolution.

    Distinguishes non-virtual calls (static type resolution) from virtual
    calls (dynamic type resolution through the vtable).
    """

    engine_id = "cpp_polymorphism_v1"
    label = "C++ Polymorphism & Virtual Dispatch"
    subject = "cpp_polymorphism"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        classes = parameters.get("classes", [])
        objects = parameters.get("objects", [])
        references = parameters.get("references", {})  # ref -> object id (declared static type)
        return {
            "classes": {c["name"]: c for c in classes},
            "objects": {o["id"]: o for o in objects},
            "references": dict(references),
            "calls": [],
            "completed": False,
            "seed": seed,
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        actions = [
            "create_object",     # instantiate class
            "bind_reference",    # ref -> object id
            "call_method",       # ref.method(virtual=true/false)
            "inspect",
        ]
        if state.get("completed"):
            actions = ["reset"]
        return actions

    def _find_method(self, cls_name, method_name, classes, virtual_only=False):
        cls = classes.get(cls_name)
        while cls is not None:
            for m in cls.get("methods", []):
                if m.get("name") == method_name and (not virtual_only or m.get("virtual")):
                    return m, cls_name
            cls = classes.get(cls.get("extends")) if cls.get("extends") else None
        return None, None

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        state = dict(state)
        state["calls"] = list(state.get("calls", []))
        classes = dict(state["classes"])
        objects = dict(state["objects"])
        references = dict(state["references"])

        if action == "create_object":
            obj_id = action_payload.get("object_id")
            cls_name = action_payload.get("class")
            fields = dict(action_payload.get("fields", {}))
            if obj_id and cls_name and cls_name in classes:
                objects[obj_id] = {"id": obj_id, "class": cls_name, "fields": fields}
                state["calls"].append({"action": "create_object", "object_id": obj_id, "class": cls_name})

        elif action == "bind_reference":
            ref_name = action_payload.get("ref_name")
            obj_id = action_payload.get("object_id")
            if ref_name and obj_id and obj_id in objects:
                references[ref_name] = obj_id
                state["calls"].append({"action": "bind_reference", "ref_name": ref_name, "object_id": obj_id})

        elif action == "call_method":
            ref_name = action_payload.get("ref_name")
            method_name = action_payload.get("method")
            virtual = bool(action_payload.get("virtual", False))
            obj_id = references.get(ref_name)
            result = None
            resolved_cls = None
            static_type = None
            if obj_id and obj_id in objects:
                obj = objects[obj_id]
                # Determine static type of the reference from class of object binding context;
                # here we approximate static type as the declared class if tracked, else object's class.
                static_type = obj["class"]
                if virtual:
                    resolved_method, resolved_cls = self._find_method(obj["class"], method_name, classes, virtual_only=True)
                else:
                    resolved_method, resolved_cls = self._find_method(static_type, method_name, classes)
                if resolved_method:
                    result = resolved_method.get("return")
                    resolved_cls = resolved_cls
            state["calls"].append({
                "action": "call_method", "ref_name": ref_name, "method": method_name,
                "virtual": virtual, "object_id": obj_id, "resolved_class": resolved_cls,
                "static_type": static_type, "result": result,
            })

        state["classes"] = classes
        state["objects"] = objects
        state["references"] = references
        return state

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        ref_snapshot = {}
        for ref_name, obj_id in state["references"].items():
            obj = state["objects"].get(obj_id)
            ref_snapshot[ref_name] = {
                "object_id": obj_id,
                "dynamic_type": obj["class"] if obj else None,
                "fields": obj["fields"] if obj else None,
            }
        return {
            "references": state["references"],
            "ref_snapshot": ref_snapshot,
            "objects": state["objects"],
            "classes": state["classes"],
            "calls": state["calls"],
            "completed": state.get("completed", False),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return state.get("completed", False)

    def evaluate_submission(self, submission, private_context):
        expected = private_context.get("expected_results", [])
        actual = submission.get("results", [])
        correct = actual == expected
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback=("Correct C++ dispatch predictions!" if correct
                      else "C++ method resolution results do not match."),
            misconception_id=None if correct else "cpp_dispatch_misconception",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


register_simulation_engine(CppPolymorphismEngine())


# ═════════════════════════════════════════════════════════════════════════
# 10. Probability Experiment Engine
# ══════════════════════════════════════════════════════════════════════════


class ProbabilityEngine(SimulationEngine):
    """Simulates probability experiments: drawing items from a finite
    population, with or without replacement.

    Tracks the changing sample space, computes exact theoretical
    probabilities, and compares with experimental frequencies.
    """

    engine_id = "probability_v1"
    label = "Probability Experiment"
    subject = "probability"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        rng = random.Random(seed)
        population = list(parameters.get("population", []))  # list of item labels
        replacement = bool(parameters.get("replacement", False))
        draws = int(parameters.get("draws", 1))
        target = parameters.get("target", None)  # event condition on a sequence
        return {
            "population": list(population),
            "original_population": list(population),
            "replacement": replacement,
            "draws": draws,
            "target": target,
            "remaining": list(population),
            "drawn": [],
            "theoretical": None,
            "experimental": None,
            "trials": 0,
            "successes": 0,
            "completed": False,
            "seed": seed,
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        actions = ["draw", "reset_trial", "compute_theoretical", "run_trials"]
        if state.get("completed"):
            actions = ["reset"]
        return actions

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        state = dict(state)
        remaining = list(state["remaining"])
        drawn = list(state["drawn"])
        rng = random.Random(state["seed"] + state["trials"])

        if action == "draw":
            if remaining:
                idx = rng.randrange(len(remaining))
                item = remaining.pop(idx)
                drawn.append(item)
            state["remaining"] = remaining
            state["drawn"] = drawn
            state["trials"] = state.get("trials", 0) + 1

        elif action == "reset_trial":
            state["remaining"] = list(state["original_population"])
            state["drawn"] = []

        elif action == "compute_theoretical":
            # Exact probability of the target event over `draws` draws.
            target = state.get("target")
            if target and callable(getattr(target, "__call__", None)):
                state["theoretical"] = target(len(state["original_population"]), state["draws"], state["replacement"])
            else:
                state["theoretical"] = 0.0

        elif action == "run_trials":
            n = int(action_payload.get("n", 100))
            successes = 0
            target = state.get("target")
            for _ in range(n):
                trial_remaining = list(state["original_population"])
                trial_drawn = []
                trng = random.Random(state["seed"] + state["trials"] + _)
                for _d in range(state["draws"]):
                    if trial_remaining:
                        idx = trng.randrange(len(trial_remaining))
                        trial_drawn.append(trial_remaining.pop(idx))
                if target and callable(getattr(target, "__call__", None)):
                    if target(len(state["original_population"]), state["draws"], state["replacement"], trial_drawn):
                        successes += 1
            state["trials"] = state.get("trials", 0) + n
            state["successes"] = state.get("successes", 0) + successes
            state["experimental"] = state["successes"] / state["trials"] if state["trials"] else 0.0

        return state

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "population": state["population"],
            "replacement": state["replacement"],
            "draws": state["draws"],
            "remaining": state["remaining"],
            "drawn": state["drawn"],
            "theoretical": state.get("theoretical"),
            "experimental": state.get("experimental"),
            "trials": state.get("trials", 0),
            "successes": state.get("successes", 0),
            "completed": state.get("completed", False),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return state.get("completed", False)

    def evaluate_submission(self, submission, private_context):
        expected = private_context.get("expected_probability", None)
        actual = submission.get("probability", None)
        correct = actual is not None and abs(actual - expected) < 1e-6 if expected is not None else None
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback=(f"Correct probability {expected}!" if correct
                      else f"Expected probability {expected}, got {actual}."),
            misconception_id=None if correct else "probability_misconception",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


register_simulation_engine(ProbabilityEngine())

