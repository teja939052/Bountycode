"""Simulation engines for the four-language interactive learning architecture.

These engines provide deterministic state transitions for lesson interactions.
All engines implement the SimulationEngine interface from lesson_runtime.py:

    initialize(parameters, seed) -> state
    allowed_actions(state) -> [actions]
    transition(state, action, payload) -> new_state
    public_view(state) -> public view (never leaks private data)
    completion_condition(state) -> bool
    evaluate_submission(submission, private_context) -> InteractionResult

Engines are registered in lesson_runtime.py's SIMULATION_ENGINES registry
so the Lesson Runtime can route steps to the correct engine.
"""

from __future__ import annotations

import random
import copy
from typing import Any, Dict, List, Optional

from app.services.lesson_runtime import (
    SimulationEngine,
    InteractionResult,
    LessonState,
    register_simulation_engine,
)


# ═════════════════════════════════════════════════════════════════════════════
# 1. programming_state_v1 — Variable state simulation engine
# ═════════════════════════════════════════════════════════════════════════════
# Supports: assignment, arithmetic, conditionals, loops, array access.
# Used by: all four languages for basic variable state lessons.


class ProgrammingStateEngine(SimulationEngine):
    engine_id = "programming_state_v1"
    label = "Programming State"
    subject = "programming_state"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        rng = random.Random(seed)
        program = parameters.get("program", [])
        variables: Dict[str, Any] = {}
        output: List[str] = []
        current_line = 0
        completed = False
        error: Optional[str] = None

        return {
            "program": program,
            "variables": variables,
            "output": output,
            "current_line": current_line,
            "completed": completed,
            "error": error,
            "seed": seed,
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        if state.get("completed") or state.get("error"):
            return ["reset"]
        return ["step_forward", "step_backward", "predict_variable", "reset"]

    def _eval_expression(self, expr: Dict[str, Any], variables: Dict[str, Any]) -> Any:
        """Evaluate an expression against current variable state."""
        kind = expr.get("kind")
        if kind == "literal":
            return expr.get("value")
        if kind == "variable":
            return variables.get(expr.get("name"))
        if kind == "binary":
            left = self._eval_expression(expr.get("left", {}), variables)
            right = self._eval_expression(expr.get("right", {}), variables)
            op = expr.get("operator")
            if op == "+":
                return left + right
            if op == "-":
                return left - right
            if op == "*":
                return left * right
            if op == "/":
                return left / right if right != 0 else None
            if op == "%":
                return left % right if right != 0 else None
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
        if kind == "array_access":
            arr = variables.get(expr.get("array"), [])
            idx = self._eval_expression(expr.get("index", {}), variables)
            if isinstance(idx, int) and 0 <= idx < len(arr):
                return arr[idx]
            return None
        return None

    def _execute_instruction(self, state: Dict[str, Any], instruction: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single instruction and return the new state."""
        new_state = dict(state)
        new_state["variables"] = dict(state.get("variables", {}))
        new_state["output"] = list(state.get("output", []))

        op = instruction.get("op")

        if op == "assign":
            var_name = instruction.get("variable")
            value = self._eval_expression(instruction.get("expression", {}), new_state["variables"])
            new_state["variables"][var_name] = value

        elif op == "print":
            var_name = instruction.get("variable")
            if var_name:
                new_state["output"].append(str(new_state["variables"].get(var_name)))
            else:
                expr = instruction.get("expression", {})
                value = self._eval_expression(expr, new_state["variables"])
                new_state["output"].append(str(value))

        elif op == "array_assign":
            arr_name = instruction.get("array")
            idx_expr = instruction.get("index", {})
            val_expr = instruction.get("value", {})
            arr = new_state["variables"].get(arr_name, [])
            idx = self._eval_expression(idx_expr, new_state["variables"])
            value = self._eval_expression(val_expr, new_state["variables"])
            if isinstance(idx, int) and 0 <= idx < len(arr):
                arr[idx] = value
            new_state["variables"][arr_name] = arr

        elif op == "error":
            new_state["error"] = instruction.get("message", "Runtime error")

        return new_state

    def transition(self, state: Dict[str, Any], action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        new_state = dict(state)
        new_state["variables"] = dict(state.get("variables", {}))
        new_state["output"] = list(state.get("output", []))

        if action == "step_forward":
            current_line = state.get("current_line", 0)
            program = state.get("program", [])
            if current_line < len(program):
                instruction = program[current_line]
                new_state = self._execute_instruction(new_state, instruction)
                new_state["current_line"] = current_line + 1
            if new_state.get("current_line", 0) >= len(program):
                new_state["completed"] = True
        elif action == "step_backward":
            new_state["current_line"] = max(0, state.get("current_line", 0) - 1)
            # Rewind: re-execute from start up to current_line - 1
            new_state["variables"] = {}
            new_state["output"] = []
            program = state.get("program", [])
            for i in range(new_state["current_line"]):
                new_state = self._execute_instruction(new_state, program[i])
        elif action == "reset":
            new_state["current_line"] = 0
            new_state["variables"] = {}
            new_state["output"] = []
            new_state["completed"] = False
            new_state["error"] = None
        elif action == "predict_variable":
            # Client submits a prediction; engine validates in evaluate_submission
            pass

        return new_state

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        # Public view exposes variable names and values but not expected answers
        return {
            "current_line": state.get("current_line", 0),
            "variables": state.get("variables", {}),
            "output": state.get("output", []),
            "completed": state.get("completed", False),
            "error": state.get("error"),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return bool(state.get("completed"))

    def evaluate_submission(
        self,
        submission: Dict[str, Any],
        private_context: Dict[str, Any],
    ) -> InteractionResult:
        predicted = submission.get("predicted_variables") or submission.get("predicted_value")
        expected = private_context.get("expected_answer")

        if predicted is None or expected is None:
            return InteractionResult(
                correct=None,
                score=0.0,
                max_score=1.0,
                feedback="No prediction to evaluate.",
                next_state=LessonState.FEEDBACK,
            )

        correct = str(predicted).strip() == str(expected).strip()
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback="Correct prediction." if correct else f"Not quite. Expected: {expected}",
            misconception_id=None if correct else "prediction_mismatch",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


# The canonical programming_state_v1 registration lives in lesson_runtime.ProgramMachineEngine.
# Keep the legacy class importable for old direct callers, but never overwrite the bounded runtime.

# ═════════════════════════════════════════════════════════════════════════════
# 2. c_memory_v1 — C memory & pointer simulation engine
# ═════════════════════════════════════════════════════════════════════════════
# Supports: addresses, dereferencing, pointer arithmetic, NULL pointers, bounds.


class CMemoryEngine(SimulationEngine):
    engine_id = "c_memory_v1"
    label = "C Memory"
    subject = "c_memory"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        rng = random.Random(seed)
        base_address = parameters.get("base_address", 1000)
        element_size = parameters.get("element_size", 4)
        array_values = parameters.get("array_values", [10, 20, 30, 40, 50])

        memory_cells = []
        for i, v in enumerate(array_values):
            memory_cells.append({
                "address": base_address + i * element_size,
                "value": v,
                "index": i,
            })

        pointers: Dict[str, Dict[str, Any]] = {}
        if parameters.get("initial_pointers"):
            for name, target_index in parameters["initial_pointers"].items():
                if 0 <= target_index < len(memory_cells):
                    pointers[name] = {
                        "address": memory_cells[target_index]["address"],
                        "value": memory_cells[target_index]["value"],
                        "points_to_index": target_index,
                    }

        return {
            "memory_cells": memory_cells,
            "pointers": pointers,
            "base_address": base_address,
            "element_size": element_size,
            "error": None,
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        if state.get("error"):
            return ["reset"]
        return [
            "move_pointer",
            "dereference",
            "pointer_arithmetic",
            "assign_through_pointer",
            "inspect",
            "reset",
        ]

    def transition(self, state: Dict[str, Any], action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        new_state = dict(state)
        new_state["memory_cells"] = [dict(c) for c in state.get("memory_cells", [])]
        new_state["pointers"] = {k: dict(v) for k, v in state.get("pointers", {}).items()}

        if action == "move_pointer":
            pointer_name = payload.get("pointer")
            target_index = payload.get("index")
            if pointer_name and target_index is not None:
                cells = new_state["memory_cells"]
                if 0 <= target_index < len(cells):
                    new_state["pointers"][pointer_name] = {
                        "address": cells[target_index]["address"],
                        "value": cells[target_index]["value"],
                        "points_to_index": target_index,
                    }
                else:
                    new_state["error"] = "Pointer out of bounds."

        elif action == "dereference":
            pointer_name = payload.get("pointer")
            if pointer_name in new_state["pointers"]:
                ptr = new_state["pointers"][pointer_name]
                ptr["value"] = cells_value(ptr.get("points_to_index"), new_state["memory_cells"])

        elif action == "assign_through_pointer":
            pointer_name = payload.get("pointer")
            value = payload.get("value")
            if pointer_name in new_state["pointers"]:
                ptr = new_state["pointers"][pointer_name]
                idx = ptr.get("points_to_index")
                if idx is not None and 0 <= idx < len(new_state["memory_cells"]):
                    new_state["memory_cells"][idx]["value"] = value
                    ptr["value"] = value

        elif action == "reset":
            new_state["pointers"] = {}
            new_state["error"] = None

        return new_state

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "memory_cells": state.get("memory_cells", []),
            "pointers": state.get("pointers", {}),
            "base_address": state.get("base_address"),
            "element_size": state.get("element_size"),
            "error": state.get("error"),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return bool(state.get("error")) is False and len(state.get("pointers", {})) > 0

    def evaluate_submission(
        self,
        submission: Dict[str, Any],
        private_context: Dict[str, Any],
    ) -> InteractionResult:
        # Evaluate pointer/dereference predictions
        predicted_value = submission.get("predicted_value")
        expected = private_context.get("expected_value")

        if predicted_value is None or expected is None:
            return InteractionResult(
                correct=None,
                score=0.0,
                max_score=1.0,
                feedback="No value to evaluate.",
                next_state=LessonState.FEEDBACK,
            )

        correct = str(predicted_value).strip() == str(expected).strip()
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback="Correct." if correct else f"Not quite. Expected: {expected}",
            misconception_id=None if correct else "pointer_misunderstanding",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


def cells_value(index: Optional[int], cells: List[Dict[str, Any]]) -> Optional[Any]:
    if index is None:
        return None
    for c in cells:
        if c.get("index") == index:
            return c.get("value")
    return None


register_simulation_engine(CMemoryEngine())

# ═════════════════════════════════════════════════════════════════════════════
# 3. python_reference_v1 — Python object reference simulation engine
# ═════════════════════════════════════════════════════════════════════════════
# Supports: name binding, aliasing, mutation vs reassignment, copy semantics.


class PythonReferenceEngine(SimulationEngine):
    engine_id = "python_reference_v1"
    label = "Python Reference"
    subject = "python_references"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        rng = random.Random(seed)
        objects: Dict[str, Dict[str, Any]] = {}
        for obj in parameters.get("objects", []):
            objects[obj["id"]] = {
                "id": obj["id"],
                "type": obj.get("type", "object"),
                "value": obj.get("value"),
                "ref_count": 0,
            }

        names: Dict[str, str] = {}
        for name, obj_id in parameters.get("names", {}).items():
            names[name] = obj_id
            if obj_id in objects:
                objects[obj_id]["ref_count"] += 1

        return {
            "objects": objects,
            "names": names,
            "error": None,
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        if state.get("error"):
            return ["reset"]
        return [
            "bind_name",
            "mutate_object",
            "inspect",
            "reassign_name",
            "copy_object",
            "reset",
        ]

    def transition(self, state: Dict[str, Any], action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        new_state = dict(state)
        new_state["objects"] = {k: dict(v) for k, v in state.get("objects", {}).items()}
        new_state["names"] = dict(state.get("names", {}))

        if action == "bind_name":
            name = payload.get("name")
            obj_id = payload.get("object_id")
            if name and obj_id:
                # Remove old binding ref count
                old_obj = new_state["names"].get(name)
                if old_obj and old_obj in new_state["objects"]:
                    new_state["objects"][old_obj]["ref_count"] -= 1
                new_state["names"][name] = obj_id
                if obj_id in new_state["objects"]:
                    new_state["objects"][obj_id]["ref_count"] += 1

        elif action == "mutate_object":
            obj_id = payload.get("object_id")
            new_value = payload.get("value")
            if obj_id in new_state["objects"]:
                new_state["objects"][obj_id]["value"] = new_value

        elif action == "reassign_name":
            name = payload.get("name")
            new_obj_id = payload.get("object_id")
            old_obj = new_state["names"].get(name)
            if old_obj and old_obj in new_state["objects"]:
                new_state["objects"][old_obj]["ref_count"] -= 1
            new_state["names"][name] = new_obj_id
            if new_obj_id and new_obj_id in new_state["objects"]:
                new_state["objects"][new_obj_id]["ref_count"] += 1

        elif action == "copy_object":
            # Create a shallow copy of an object
            source_id = payload.get("object_id")
            new_id = payload.get("new_object_id")
            if source_id in new_state["objects"]:
                source = new_state["objects"][source_id]
                new_state["objects"][new_id] = {
                    "id": new_id,
                    "type": source.get("type"),
                    "value": list(source.get("value")) if isinstance(source.get("value"), list) else source.get("value"),
                    "ref_count": 0,
                }

        elif action == "reset":
            new_state["names"] = {}
            new_state["objects"] = {}
            new_state["error"] = None

        return new_state

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        # Public view: names -> object summaries (without exposing internal object ids)
        name_views = {}
        for name, obj_id in state.get("names", {}).items():
            obj = state.get("objects", {}).get(obj_id, {})
            name_views[name] = {
                "type": obj.get("type"),
                "value": obj.get("value"),
            }
        return {
            "names": name_views,
            "object_count": len(state.get("objects", {})),
            "error": state.get("error"),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return bool(state.get("error")) is False

    def evaluate_submission(
        self,
        submission: Dict[str, Any],
        private_context: Dict[str, Any],
    ) -> InteractionResult:
        predicted = submission.get("predicted_value")
        expected = private_context.get("expected_value")

        if predicted is None or expected is None:
            return InteractionResult(
                correct=None,
                score=0.0,
                max_score=1.0,
                feedback="No prediction to evaluate.",
                next_state=LessonState.FEEDBACK,
            )

        correct = str(predicted).strip() == str(expected).strip()
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback="Correct." if correct else f"Not quite. Expected: {expected}",
            misconception_id=None if correct else "aliasing_misconception",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


register_simulation_engine(PythonReferenceEngine())

# ═════════════════════════════════════════════════════════════════════════════
# ═════════════════════════════════════════════════════════════════════════════
# 4. java_reference_v1 — Java primitive values and object references
# ═════════════════════════════════════════════════════════════════════════════
# Models Java assignment semantics explicitly: primitive assignment copies a
# value, object assignment copies a reference, and field mutation changes the
# shared heap object. It accepts the older stack/heap package shape as well as
# the normalized variables/objects/references shape.

class JavaReferenceEngine(SimulationEngine):
    engine_id = "java_reference_v1"
    label = "Java Object References"
    subject = "java_object_references"

    _PRIMITIVES = {"boolean", "byte", "short", "char", "int", "long", "float", "double"}

    def _initial_state(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        objects: Dict[str, Dict[str, Any]] = {}
        references: Dict[str, Optional[str]] = {}
        primitives: Dict[str, Dict[str, Any]] = {}
        order: List[str] = []

        for item in parameters.get("objects", []):
            if not isinstance(item, dict):
                continue
            object_id = item.get("id")
            if not isinstance(object_id, str) or not object_id.strip():
                continue
            objects[object_id] = {
                "id": object_id,
                "class": item.get("class") or item.get("type") or "Object",
                "fields": dict(item.get("fields") or {}),
                "address": item.get("address") or object_id,
            }

        # Older lesson packages encode heap objects by display name/address and
        # stack references as "ref → address". Preserve this authoring format.
        address_to_id: Dict[str, str] = {}
        for index, item in enumerate(parameters.get("heap", [])):
            if not isinstance(item, dict):
                continue
            address = str(item.get("address") or f"heap:{index + 1}")
            object_id = item.get("id") or item.get("name") or address
            object_id = str(object_id)
            if object_id not in objects:
                objects[object_id] = {
                    "id": object_id,
                    "class": item.get("class") or item.get("type") or str(item.get("name") or "Object").split("#", 1)[0],
                    "fields": dict(item.get("fields") or ({"value": item["value"]} if "value" in item else {})),
                    "address": address,
                }
            address_to_id[address] = object_id
            address_to_id[object_id] = object_id

        raw_variables = parameters.get("variables", [])
        if isinstance(raw_variables, dict):
            raw_variables = [{"name": name, **(value if isinstance(value, dict) else {"value": value})} for name, value in raw_variables.items()]
        if isinstance(raw_variables, list):
            for item in raw_variables:
                if not isinstance(item, dict) or not isinstance(item.get("name"), str):
                    continue
                name = item["name"]
                if name not in order:
                    order.append(name)
                kind = str(item.get("kind") or "").lower()
                type_name = str(item.get("type") or "")
                value = item.get("value")
                object_id = item.get("object_id")
                if object_id is None and kind == "reference":
                    object_id = value
                if object_id is not None:
                    references[name] = str(object_id) if str(object_id) in objects else None
                elif type_name.lower() in self._PRIMITIVES or kind == "primitive":
                    primitives[name] = {"type": type_name or "int", "value": value}
                else:
                    # Unknown Java type is an object reference, never a copied
                    # primitive; malformed targets remain visibly unbound.
                    references[name] = str(value) if value is not None and str(value) in objects else None

        raw_references = parameters.get("references", {})
        if isinstance(raw_references, dict):
            for name, target in raw_references.items():
                if not isinstance(name, str):
                    continue
                if name not in order:
                    order.append(name)
                references[name] = str(target) if target is not None and str(target) in objects else None

        for item in parameters.get("stack", []):
            if not isinstance(item, dict) or not isinstance(item.get("name"), str):
                continue
            name = item["name"]
            if name not in order:
                order.append(name)
            value = item.get("value")
            kind = str(item.get("kind") or "").lower()
            type_name = str(item.get("type") or "")
            object_id = item.get("object_id") or item.get("reference")
            if object_id is None and isinstance(value, str) and value.startswith("ref → "):
                address = value.removeprefix("ref → ").split(" ", 1)[0].strip()
                object_id = address_to_id.get(address)
            if object_id is not None or kind == "reference" or value is None and type_name not in self._PRIMITIVES:
                references[name] = str(object_id) if object_id is not None and str(object_id) in objects else None
                primitives.pop(name, None)
            else:
                if isinstance(value, str) and value.endswith(" (primitive)"):
                    value = value.removesuffix(" (primitive)")
                    try:
                        value = int(value)
                    except ValueError:
                        pass
                primitives[name] = {"type": type_name or "int", "value": value}
                references.pop(name, None)

        for name, target in references.items():
            if target is not None and target not in objects:
                references[name] = None

        return {
            "objects": objects,
            "references": references,
            "primitives": primitives,
            "variable_order": order,
            "completed": False,
            "interaction_count": 0,
            "last_action": None,
            "error": None,
        }

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        import copy
        state = self._initial_state(parameters)
        state["initial_state"] = copy.deepcopy(state)
        return state

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        if state.get("error"):
            return ["reset"]
        actions = [
            "inspect",
            "assign_primitive",
            "alias_reference",
            "reassign_reference",
            "mutate_object",
            "copy_object",
            "reset",
        ]
        if state.get("interaction_count", 0) > 0:
            actions.append("complete")
        return actions

    def transition(self, state: Dict[str, Any], action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        import copy
        if action not in self.allowed_actions(state):
            result = copy.deepcopy(state)
            result["error"] = "This Java reference action is not available in the current state."
            return result
        new_state = copy.deepcopy(state)
        if action == "reset":
            restored = copy.deepcopy(state.get("initial_state") or {})
            restored["initial_state"] = copy.deepcopy(state.get("initial_state") or {})
            return restored
        if action == "inspect":
            new_state["last_action"] = "inspect"
            return new_state
        if action == "complete":
            new_state["completed"] = True
            new_state["last_action"] = "complete"
            return new_state

        objects = new_state["objects"]
        references = new_state["references"]
        primitives = new_state["primitives"]
        if action == "assign_primitive":
            name = payload.get("variable")
            if not isinstance(name, str) or name not in primitives or "value" not in payload:
                new_state["error"] = "Assign a value to an existing Java primitive variable."
                return new_state
            primitives[name]["value"] = payload["value"]
        elif action == "alias_reference":
            source = payload.get("source")
            target = payload.get("target")
            object_id = references.get(source) if isinstance(source, str) else None
            if not isinstance(target, str) or not target.strip() or object_id is None:
                new_state["error"] = "Choose a bound object reference and a valid target variable."
                return new_state
            if target in primitives:
                new_state["error"] = "A primitive variable cannot be overwritten by an object reference."
                return new_state
            references[target] = object_id
            if target not in new_state["variable_order"]:
                new_state["variable_order"].append(target)
        elif action == "reassign_reference":
            name = payload.get("variable")
            object_id = payload.get("object_id")
            if not isinstance(name, str) or name not in references:
                new_state["error"] = "Reassign an existing Java object reference."
                return new_state
            if object_id is not None and (not isinstance(object_id, str) or object_id not in objects):
                new_state["error"] = "The selected object does not exist in the heap."
                return new_state
            references[name] = object_id
        elif action == "mutate_object":
            object_id = payload.get("object_id")
            field = payload.get("field")
            if not isinstance(object_id, str) or object_id not in objects or not isinstance(field, str) or not field.strip() or "value" not in payload:
                new_state["error"] = "Choose a heap object, field, and replacement value."
                return new_state
            objects[object_id]["fields"][field] = payload["value"]
        elif action == "copy_object":
            source_id = payload.get("source_id")
            new_id = payload.get("new_id")
            target = payload.get("target")
            if (
                not isinstance(source_id, str)
                or source_id not in objects
                or not isinstance(new_id, str)
                or not new_id.strip()
                or new_id in objects
                or target is not None and (not isinstance(target, str) or target in primitives)
            ):
                new_state["error"] = "Copy requires an existing source, unique object id, and valid object-reference target."
                return new_state
            source = objects[source_id]
            objects[new_id] = {
                "id": new_id,
                "class": source["class"],
                "fields": copy.deepcopy(source["fields"]),
                "address": payload.get("address") or f"heap:{len(objects) + 1}",
            }
            if target is not None:
                references[target] = new_id
                if target not in new_state["variable_order"]:
                    new_state["variable_order"].append(target)
        new_state["interaction_count"] += 1
        new_state["last_action"] = action
        return new_state

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        objects = state.get("objects", {})
        references = state.get("references", {})
        primitives = state.get("primitives", {})
        stack = []
        for name in state.get("variable_order", []):
            if name in primitives:
                item = primitives[name]
                stack.append({"name": name, "kind": "primitive", "type": item.get("type"), "value": item.get("value"), "address": f"frame:{name}"})
            elif name in references:
                object_id = references[name]
                target = objects.get(object_id) if object_id else None
                stack.append({"name": name, "kind": "reference", "type": target.get("class") if target else "Object", "value": f"ref → {target.get('address')}" if target else "null", "object_id": object_id, "address": f"frame:{name}"})
        heap = []
        for object_id, obj in objects.items():
            referenced_by = [name for name, target in references.items() if target == object_id]
            heap.append({"id": object_id, "name": object_id, "class": obj.get("class"), "fields": copy.deepcopy(obj.get("fields", {})), "value": obj.get("fields", {}).get("value"), "address": obj.get("address"), "referencedBy": referenced_by})
        return {
            "stack": stack,
            "heap": heap,
            "references": dict(references),
            "primitives": copy.deepcopy(primitives),
            "objects": copy.deepcopy(objects),
            "completed": bool(state.get("completed")),
            "can_complete": state.get("interaction_count", 0) > 0,
            "last_action": state.get("last_action"),
            "error": state.get("error"),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return bool(state.get("completed")) and not bool(state.get("error"))

    def evaluate_submission(self, submission: Dict[str, Any], private_context: Dict[str, Any]) -> InteractionResult:
        predicted = submission.get("predicted_references")
        expected = private_context.get("expected_references")
        if not isinstance(predicted, dict) or not isinstance(expected, dict):
            return InteractionResult(correct=None, score=0.0, max_score=1.0, feedback="No reference prediction to evaluate.", next_state=LessonState.FEEDBACK)
        normalized_predicted = {str(name): value for name, value in predicted.items()}
        normalized_expected = {str(name): value for name, value in expected.items()}
        correct = normalized_predicted == normalized_expected
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback="Correct reference graph." if correct else "Compare each variable's target object; reference assignment does not clone the object.",
            misconception_id=None if correct else str(private_context.get("misconception_id") or "java_reference_aliasing"),
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


register_simulation_engine(JavaReferenceEngine())


# 5. java_dispatch_v1 — Java method dispatch simulation engine
# ═════════════════════════════════════════════════════════════════════════════
# Supports: method overloading, overriding, dynamic dispatch, constructor chaining.


class JavaDispatchEngine(SimulationEngine):
    engine_id = "java_dispatch_v1"
    label = "Java Method Dispatch"
    subject = "java_dispatch"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        classes = parameters.get("classes", [])
        objects = parameters.get("objects", [])

        class_map = {}
        for cls in classes:
            class_map[cls["name"]] = {
                "name": cls["name"],
                "super": cls.get("super"),
                "methods": {m["name"]: m for m in cls.get("methods", [])},
                "constructors": cls.get("constructors", []),
            }

        object_map = {}
        for obj in objects:
            object_map[obj["id"]] = {
                "id": obj["id"],
                "class": obj["class"],
                "fields": obj.get("fields", {}),
            }

        return {
            "classes": class_map,
            "objects": object_map,
            "last_dispatch": None,
            "completed": False,
            "error": None,
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        if state.get("error"):
            return ["reset"]
        actions = ["invoke_method", "inspect_object", "inspect_class", "reset"]
        if (state.get("last_dispatch") or {}).get("resolved") is True:
            actions.append("complete")
        return actions

    def transition(self, state: Dict[str, Any], action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        new_state = dict(state)

        if action == "invoke_method":
            obj_id = payload.get("object_id")
            method_name = payload.get("method_name")
            if obj_id in new_state["objects"]:
                obj = new_state["objects"][obj_id]
                cls_name = obj["class"]
                cls = new_state["classes"].get(cls_name)
                # Dynamic dispatch: walk up the class hierarchy
                resolved_method = None
                current_cls = cls
                while current_cls:
                    if method_name in current_cls.get("methods", {}):
                        resolved_method = current_cls["methods"][method_name]
                        break
                    super_name = current_cls.get("super")
                    if super_name:
                        current_cls = new_state["classes"].get(super_name)
                    else:
                        break
                new_state["last_dispatch"] = {
                    "object_id": obj_id,
                    "object_class": cls_name,
                    "method": method_name,
                    "resolved_in": resolved_method.get("class") if resolved_method else None,
                    "resolved": resolved_method is not None,
                }

        elif action == "complete":
            if (new_state.get("last_dispatch") or {}).get("resolved") is True:
                new_state["completed"] = True

        elif action == "reset":
            new_state["last_dispatch"] = None
            new_state["completed"] = False
            new_state["error"] = None

        return new_state

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "classes": {k: {"name": v["name"], "super": v.get("super"), "method_names": list(v.get("methods", {}).keys())} for k, v in state.get("classes", {}).items()},
            "objects": {k: {"id": v["id"], "class": v["class"]} for k, v in state.get("objects", {}).items()},
            "last_dispatch": state.get("last_dispatch"),
            "completed": bool(state.get("completed")),
            "can_complete": (state.get("last_dispatch") or {}).get("resolved") is True,
            "error": state.get("error"),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return bool(state.get("completed")) and (state.get("last_dispatch") or {}).get("resolved") is True and not bool(state.get("error"))

    def evaluate_submission(
        self,
        submission: Dict[str, Any],
        private_context: Dict[str, Any],
    ) -> InteractionResult:
        predicted_class = submission.get("predicted_class")
        expected_class = private_context.get("expected_class")

        if predicted_class is None or expected_class is None:
            return InteractionResult(
                correct=None,
                score=0.0,
                max_score=1.0,
                feedback="No dispatch prediction to evaluate.",
                next_state=LessonState.FEEDBACK,
            )

        correct = str(predicted_class).strip() == str(expected_class).strip()
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback="Correct dispatch." if correct else f"Not quite. Method resolves in {expected_class}",
            misconception_id=None if correct else "dispatch_misunderstanding",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


register_simulation_engine(JavaDispatchEngine())

# ═════════════════════════════════════════════════════════════════════════════
# 5. cpp_polymorphism_v1 — C++ polymorphism simulation engine
# ═════════════════════════════════════════════════════════════════════════════
# Supports: virtual methods, dynamic dispatch, vtable, object slicing.


class CppPolymorphismEngine(SimulationEngine):
    engine_id = "cpp_polymorphism_v1"
    label = "C++ Polymorphism"
    subject = "cpp_polymorphism"

    @staticmethod
    def _ancestry(classes: Dict[str, Any], start: str) -> List[str]:
        """Bounded single-inheritance chain; reject cycles and unknown classes."""
        chain = []
        current = start
        while current is not None:
            if current not in classes or current in chain:
                raise ValueError("invalid C++ inheritance chain")
            chain.append(current)
            current = classes[current]["base"]
        return chain

    @staticmethod
    def _methods(raw: Any, owner: str) -> Dict[str, Any]:
        """Normalize authored list or legacy name->descriptor mapping."""
        if isinstance(raw, dict):
            values = []
            for name, method in raw.items():
                if not isinstance(method, dict) or method.get("name", name) != name:
                    raise ValueError("invalid C++ method descriptor")
                values.append({**method, "name": name})
        elif isinstance(raw, list):
            values = raw
        else:
            raise ValueError("invalid C++ method collection")
        if len(values) > 64:
            raise ValueError("too many C++ methods")
        result = {}
        for method in values:
            if not isinstance(method, dict):
                raise ValueError("invalid C++ method descriptor")
            name = method.get("name")
            if not isinstance(name, str) or not name or name in result or method.get("class", owner) != owner:
                raise ValueError("invalid or duplicate C++ method")
            result[name] = {**method, "class": owner}
        return result

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        from copy import deepcopy

        classes = parameters.get("classes")
        objects = parameters.get("objects")
        if not isinstance(classes, list) or not 1 <= len(classes) <= 32:
            raise ValueError("C++ lab requires bounded authored classes")
        if not isinstance(objects, list) or not 1 <= len(objects) <= 32:
            raise ValueError("C++ lab requires bounded authored objects")
        class_map = {}
        for cls in classes:
            if not isinstance(cls, dict):
                raise ValueError("invalid C++ class descriptor")
            name = cls.get("name")
            if not isinstance(name, str) or not name or name in class_map:
                raise ValueError("invalid or duplicate C++ class")
            base = cls.get("base", cls.get("extends"))
            if base is not None and not isinstance(base, str):
                raise ValueError("invalid C++ base class")
            if "methods" in cls:
                if not isinstance(cls["methods"], list) or any(
                    not isinstance(method, dict) or type(method.get("virtual")) is not bool
                    for method in cls["methods"]
                ):
                    raise ValueError("legacy C++ methods require explicit virtual flags")
                virtual_methods = [method for method in cls["methods"] if method["virtual"]]
                non_virtual_methods = [method for method in cls["methods"] if not method["virtual"]]
            else:
                virtual_methods = cls.get("virtual_methods", [])
                non_virtual_methods = cls.get("non_virtual_methods", [])
            virtual = self._methods(virtual_methods, name)
            non_virtual = self._methods(non_virtual_methods, name)
            if virtual.keys() & non_virtual.keys():
                raise ValueError("ambiguous C++ method")
            class_map[name] = {
                "name": name, "base": base,
                "virtual_methods": deepcopy(virtual),
                "non_virtual_methods": deepcopy(non_virtual),
            }
        for name in class_map:
            self._ancestry(class_map, name)

        object_map = {}
        for obj in objects:
            if not isinstance(obj, dict):
                raise ValueError("invalid C++ object descriptor")
            object_id = obj.get("id")
            static_type = obj.get("static_type")
            dynamic_type = obj.get("dynamic_type", obj.get("class", static_type))
            if not isinstance(object_id, str) or not object_id or object_id in object_map:
                raise ValueError("invalid or duplicate C++ object")
            if not isinstance(static_type, str) or not isinstance(dynamic_type, str):
                raise ValueError("C++ object requires explicit static and dynamic types")
            if static_type not in self._ancestry(class_map, dynamic_type):
                raise ValueError("C++ reference cannot bind unrelated types")
            object_map[object_id] = {
                "id": object_id, "static_type": static_type,
                "dynamic_type": dynamic_type, "fields": deepcopy(obj.get("fields", {})),
            }
        references = parameters.get("references", {})
        if not isinstance(references, dict) or len(references) > 32 or any(
            not isinstance(name, str) or not name or not isinstance(target, str) or target not in object_map
            for name, target in references.items()
        ):
            raise ValueError("invalid C++ reference bindings")
        return {
            "classes": class_map,
            "objects": object_map,
            "references": dict(references),
            "reference_types": {name: object_map[target]["static_type"] for name, target in references.items()},
            "initial_references": dict(references),
            "last_call": None,
            "error": None,
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        if state.get("error"):
            return ["reset"]
        actions = ["call_method", "call_virtual", "call_non_virtual", "inspect", "reset"]
        if state.get("references"):
            actions.append("bind_reference")
        return actions

    def _declaration(self, classes: Dict[str, Any], chain: List[str], method_name: str):
        """Resolve a named method. This teaching IR does not model overloads."""
        for name in chain:
            cls = classes[name]
            if method_name in cls["virtual_methods"]:
                return cls["virtual_methods"][method_name], True
            if method_name in cls["non_virtual_methods"]:
                declared_virtual = any(
                    method_name in classes[base]["virtual_methods"]
                    for base in self._ancestry(classes, name)[1:]
                )
                return cls["non_virtual_methods"][method_name], declared_virtual
        return None, False

    def transition(self, state: Dict[str, Any], action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        from copy import deepcopy

        new_state = deepcopy(state)
        classes = new_state["classes"]
        objects = new_state["objects"]
        ref_name = payload.get("reference_name")
        object_id = payload.get("object_id")
        if action == "reset":
            new_state["references"] = dict(new_state.get("initial_references", {}))
            new_state["last_call"] = None
            new_state["error"] = None
            return new_state
        if action == "inspect":
            return new_state
        if action == "bind_reference":
            if not isinstance(ref_name, str) or ref_name not in new_state["reference_types"]:
                raise ValueError("select an authored reference")
            if not isinstance(object_id, str) or object_id not in objects:
                raise ValueError("select an authored object")
            static = new_state["reference_types"][ref_name]
            if static not in self._ancestry(classes, objects[object_id]["dynamic_type"]):
                raise ValueError("C++ reference cannot bind unrelated types")
            new_state["references"][ref_name] = object_id
            new_state["last_call"] = None
            return new_state

        if action not in {"call_method", "call_virtual", "call_non_virtual"}:
            raise ValueError("unsupported C++ dispatch lab action")
        if ref_name is not None:
            if not isinstance(ref_name, str) or ref_name not in new_state["references"]:
                raise ValueError("select an authored reference")
            bound = new_state["references"][ref_name]
            if object_id is not None and object_id != bound:
                raise ValueError("reference target mismatch")
            object_id = bound
        if not isinstance(object_id, str) or object_id not in objects:
            raise ValueError("select an authored object")
        obj = objects[object_id]
        static = new_state["reference_types"][ref_name] if ref_name is not None else obj["static_type"]
        dynamic = obj["dynamic_type"]
        method_name = payload.get("method_name")
        if not isinstance(method_name, str) or not method_name:
            raise ValueError("select an authored method")
        declared, virtual = self._declaration(classes, self._ancestry(classes, static), method_name)
        if declared is None:
            raise ValueError("method is not declared on the static type")
        if (action == "call_virtual" and not virtual) or (action == "call_non_virtual" and virtual):
            raise ValueError("call kind does not match static method declaration")
        resolved = declared
        if virtual:
            resolved, _ = self._declaration(classes, self._ancestry(classes, dynamic), method_name)
        new_state["last_call"] = {
            "object_id": object_id,
            "static_type": static,
            "dynamic_type": dynamic,
            "method": method_name,
            "resolved_in": resolved["class"],
            "virtual": virtual,
        }
        if ref_name is not None:
            new_state["last_call"]["reference_name"] = ref_name
        return new_state

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        from copy import deepcopy
        return {
            "classes": {
                k: {
                    "name": v["name"],
                    "base": v.get("base"),
                    "virtual_methods": list(v.get("virtual_methods", {}).keys()),
                    "non_virtual_methods": list(v.get("non_virtual_methods", {}).keys()),
                }
                for k, v in state.get("classes", {}).items()
            },
            "objects": {
                k: {"id": v["id"], "static_type": v["static_type"], "dynamic_type": v["dynamic_type"]}
                for k, v in state.get("objects", {}).items()
            },
            "references": deepcopy(state.get("references", {})),
            "reference_types": deepcopy(state.get("reference_types", {})),
            "last_call": deepcopy(state.get("last_call")),
            "error": state.get("error"),
            "allowed_actions": self.allowed_actions(state),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return bool(state.get("last_call")) and not state.get("error")

    def evaluate_submission(
        self,
        submission: Dict[str, Any],
        private_context: Dict[str, Any],
    ) -> InteractionResult:
        predicted = submission.get("predicted_class")
        expected = private_context.get("expected_class")

        if predicted is None or expected is None:
            return InteractionResult(
                correct=None,
                score=0.0,
                max_score=1.0,
                feedback="No dispatch prediction to evaluate.",
                next_state=LessonState.FEEDBACK,
            )

        correct = str(predicted).strip() == str(expected).strip()
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback="Correct dispatch." if correct else f"Not quite. Resolves in {expected}",
            misconception_id=None if correct else "slicing_or_dispatch_error",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


register_simulation_engine(CppPolymorphismEngine())

# ═════════════════════════════════════════════════════════════════════════════
# Registration summary
# ═════════════════════════════════════════════════════════════════════════════
REGISTERED_ENGINES = [
    "programming_state_v1",
    "c_memory_v1",
    "python_reference_v1",
    "java_reference_v1",
    "java_dispatch_v1",
    "cpp_polymorphism_v1",
]
