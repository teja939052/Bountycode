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
import math
from copy import deepcopy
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
        if not isinstance(program, list) or not 1 <= len(program) <= 200:
            raise ValueError("Unsupported or empty program")
        for instruction in program:
            if not isinstance(instruction, dict) or instruction.get("op") not in {"assign", "print", "array_assign", "error", "while", "if", "jump"}:
                raise ValueError("Unsupported instruction")
            op = instruction["op"]
            for target in (("exit_line",) if op == "while" else ("then_line", "else_line") if op == "if" else ("target",) if op == "jump" else ()):
                if type(instruction.get(target)) is not int or not 0 <= instruction[target] <= len(program):
                    raise ValueError("Explicit branch target required")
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
            "history": [],
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        if state.get("completed") or state.get("error"):
            return ["step_backward", "reset"]
        return ["step_forward", "step_backward", "predict_variable", "reset"]

    def _eval_expression(self, expr: Dict[str, Any], variables: Dict[str, Any]) -> Any:
        """Evaluate an expression against current variable state."""
        kind = expr.get("kind")
        if kind == "literal":
            return expr.get("value")
        if kind == "variable":
            return variables[expr.get("name")]
        if kind == "arithmetic":
            def operand(value):
                return {"kind": "variable", "name": value} if isinstance(value, str) else {"kind": "literal", "value": value} if isinstance(value, (int, float)) else value
            expr = {"kind": "binary", "operator": expr.get("op"), "left": operand(expr.get("left")), "right": operand(expr.get("right"))}
            kind = "binary"
        if kind in {"binary", "binary_op"}:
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
                return left / right
            if op == "%":
                return left % right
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
            raise ValueError("Invalid array index")
        raise ValueError("Unsupported expression")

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
        new_state = deepcopy(state)
        history = new_state.setdefault("history", [])
        if action == "reset":
            return self.initialize({"program": state["program"]}, state.get("seed", 0))
        if action == "step_backward":
            if history:
                previous = history.pop()
                new_state.update(previous)
            return new_state
        if action != "step_forward" or new_state.get("completed") or new_state.get("error"):
            return new_state
        if len(history) >= 512:
            new_state["error"] = "Teaching trace limit reached; rewind or reset."
            return new_state
        program = new_state["program"]
        line = new_state["current_line"]
        if not 0 <= line < len(program):
            new_state["completed"] = True
            return new_state
        history.append({key: deepcopy(new_state[key]) for key in ("current_line", "variables", "output", "completed", "error")})
        instruction = program[line]
        op = instruction["op"]
        try:
            if op == "while":
                next_line = line + 1 if self._eval_expression(instruction["condition"], new_state["variables"]) else instruction["exit_line"]
            elif op == "if":
                next_line = instruction["then_line"] if self._eval_expression(instruction["condition"], new_state["variables"]) else instruction["else_line"]
            elif op == "jump":
                next_line = instruction["target"]
            else:
                new_state = self._execute_instruction(new_state, instruction)
                next_line = line + 1
            new_state["current_line"] = next_line
            new_state["completed"] = next_line == len(program) and not new_state.get("error")
        except (TypeError, ValueError, ArithmeticError, KeyError):
            new_state["error"] = "Unsupported or invalid expression in this teaching model."
        return new_state

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        # Public view exposes variable names and values but not expected answers
        return {
            "current_line": state.get("current_line", 0),
            "variables": state.get("variables", {}),
            "output": state.get("output", []),
            "completed": state.get("completed", False),
            "error": state.get("error"),
            "frame": len(state.get("history", [])),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return bool(state.get("completed"))

    def evaluate_submission(
        self,
        submission: Dict[str, Any],
        private_context: Dict[str, Any],
    ) -> InteractionResult:
        predicted = submission.get("predicted_variables") if submission.get("predicted_variables") is not None else submission.get("predicted_value")
        expected = private_context.get("expected_answer")

        if predicted is None or expected in (None, ""):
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
            feedback="Correct prediction." if correct else "Not quite. Revisit the model and try again.",
            misconception_id=None if correct else "prediction_mismatch",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


register_simulation_engine(ProgrammingStateEngine())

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
# 4. java_dispatch_v1 — Java method dispatch simulation engine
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
            "error": None,
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        if state.get("error"):
            return ["reset"]
        return ["invoke_method", "inspect_object", "inspect_class", "reset"]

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
                }

        elif action == "reset":
            new_state["last_dispatch"] = None
            new_state["error"] = None

        return new_state

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "classes": {k: {"name": v["name"], "super": v.get("super"), "method_names": list(v.get("methods", {}).keys())} for k, v in state.get("classes", {}).items()},
            "objects": {k: {"id": v["id"], "class": v["class"]} for k, v in state.get("objects", {}).items()},
            "last_dispatch": state.get("last_dispatch"),
            "error": state.get("error"),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return bool(state.get("error")) is False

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

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        classes = parameters.get("classes", [])
        objects = parameters.get("objects", [])

        class_map = {}
        for cls in classes:
            class_map[cls["name"]] = {
                "name": cls["name"],
                "base": cls.get("base"),
                "virtual_methods": {m["name"]: m for m in cls.get("virtual_methods", [])},
                "non_virtual_methods": {m["name"]: m for m in cls.get("non_virtual_methods", [])},
            }

        object_map = {}
        for obj in objects:
            object_map[obj["id"]] = {
                "id": obj["id"],
                "static_type": obj["static_type"],
                "dynamic_type": obj.get("dynamic_type", obj["static_type"]),
                "fields": obj.get("fields", {}),
            }

        return {
            "classes": class_map,
            "objects": object_map,
            "last_call": None,
            "error": None,
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        if state.get("error"):
            return ["reset"]
        return ["call_virtual", "call_non_virtual", "slice_object", "inspect", "reset"]

    @staticmethod
    def _resolve_method(classes: dict, start: str, method: str, kind: str) -> Optional[str]:
        """Walk the actual class hierarchy; return the declaring class, not an authored label."""
        seen = set()
        current = start
        while current and current not in seen:
            seen.add(current)
            cls = classes.get(current)
            if cls is None:
                return None
            if method in cls[kind]:
                return current
            current = cls.get("base")
        return None

    def transition(self, state: Dict[str, Any], action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        new_state = dict(state)

        if action == "call_virtual":
            obj_id = payload.get("object_id")
            method_name = payload.get("method_name")
            if obj_id in new_state["objects"]:
                obj = new_state["objects"][obj_id]
                dynamic_cls = obj["dynamic_type"]
                resolved = self._resolve_method(new_state["classes"], dynamic_cls, method_name, "virtual_methods")
                new_state["last_call"] = {
                    "object_id": obj_id,
                    "static_type": obj["static_type"],
                    "dynamic_type": dynamic_cls,
                    "method": method_name,
                    "resolved_in": resolved,
                    "virtual": True,
                }

        elif action == "call_non_virtual":
            obj_id = payload.get("object_id")
            method_name = payload.get("method_name")
            if obj_id in new_state["objects"]:
                obj = new_state["objects"][obj_id]
                static_cls = obj["static_type"]
                resolved = self._resolve_method(new_state["classes"], static_cls, method_name, "non_virtual_methods")
                new_state["last_call"] = {
                    "object_id": obj_id,
                    "static_type": static_cls,
                    "dynamic_type": obj["dynamic_type"],
                    "method": method_name,
                    "resolved_in": resolved,
                    "virtual": False,
                }

        elif action == "reset":
            new_state["last_call"] = None
            new_state["error"] = None

        return new_state

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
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
            "last_call": state.get("last_call"),
            "error": state.get("error"),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return bool(state.get("error")) is False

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
    "java_dispatch_v1",
    "cpp_polymorphism_v1",
]


# Formative-only deterministic models. They use the existing durable session writer;
# displayed values, clue feedback and completion never create independent evidence.
class MathematicalEngine(SimulationEngine):
    engine_id = "mathematical_v1"
    label = "Changing base"
    subject = "aptitude"

    def initialize(self, parameters, seed):
        base = parameters.get("base_value", 100)
        if not isinstance(base, (int, float)) or isinstance(base, bool) or not math.isfinite(base) or not 0 < base <= 1e12:
            raise ValueError("Invalid base")
        if parameters.get("problem_type", "percentage") not in {"percentage", "successive_percentage", "ratio"}:
            raise ValueError("Unsupported relationship")
        return {"base_value": base, "current_value": base, "history": []}

    def allowed_actions(self, state):
        return ["apply_percentage", "apply_ratio", "undo", "reset"]

    def transition(self, state, action, payload):
        out = deepcopy(state)
        history = out["history"]
        if action == "reset":
            out["history"] = []
            out["current_value"] = out["base_value"]
        elif action == "undo":
            if history:
                out["current_value"] = history.pop()["before"]
        elif action in {"apply_percentage", "apply_ratio"}:
            value = payload.get("percentage" if action == "apply_percentage" else "ratio")
            if type(value) not in {int, float} or not math.isfinite(value):
                raise ValueError("Invalid change")
            factor = 1 + value/100 if action == "apply_percentage" else value
            before = out["current_value"]
            after = before * factor
            if not 0 <= factor <= 10 or not math.isfinite(after) or not 0 <= after <= 1e12 or len(history) >= 40:
                raise ValueError("Model limit reached")
            label = f"{value:+g}%" if action == "apply_percentage" else f"× {value:g}"
            history.append({"before": before, "after": after, "factor": factor, "label": label})
            out["current_value"] = after
        return out

    def public_view(self, state):
        return {key: deepcopy(state[key]) for key in ("base_value", "current_value", "history")}

    def completion_condition(self, state):
        return bool(state["history"])

    def evaluate_submission(self, submission, private_context):
        expected = private_context.get("expected_value")
        try:
            value, target = float(submission.get("predicted_value")), float(expected)
            if not math.isfinite(value) or not math.isfinite(target):
                raise ValueError()
        except (ValueError, TypeError):
            return InteractionResult(feedback="A reviewed numeric grading key is required.", next_state=LessonState.FEEDBACK)
        correct = math.isclose(value, target, rel_tol=1e-9, abs_tol=1e-8)
        return InteractionResult(correct=correct, score=float(correct), feedback="Correct formative response." if correct else "Reconsider the base and units.", next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK)


class ConstraintEngine(SimulationEngine):
    engine_id = "constraint_v1"
    label = "Constraint arrangement"
    subject = "reasoning"

    def initialize(self, parameters, seed):
        entities, positions, clues = (parameters.get(name) for name in ("entities", "positions", "constraints"))
        if (not isinstance(entities, list) or not 1 <= len(entities) <= 20 or
            not all(isinstance(e, str) and e and e not in {"__proto__", "constructor", "prototype"} for e in entities) or len(set(entities)) != len(entities) or
            not isinstance(positions, list) or not len(entities) <= len(positions) <= 20 or
            not all(type(p) is int for p in positions) or len(set(positions)) != len(positions) or
            not isinstance(clues, list) or not 1 <= len(clues) <= 100):
            raise ValueError("Invalid arrangement")
        for clue in clues:
            if not isinstance(clue, dict) or clue.get("type") not in {"before", "adjacent", "not_adjacent"} or clue.get("entity1") not in entities or clue.get("entity2") not in entities or clue.get("entity1") == clue.get("entity2"):
                raise ValueError("Unsupported clue")
        return {"entities": entities, "positions": positions, "constraints": clues, "assignment": {}, "history": []}

    def allowed_actions(self, state):
        return ["assign_entity", "unassign_entity", "undo", "reset"]

    def transition(self, state, action, payload):
        out = deepcopy(state)
        assignment, history = out["assignment"], out["history"]
        entity = payload.get("entity")
        if action == "reset":
            out["assignment"], out["history"] = {}, []
        elif action == "undo":
            if history:
                out["assignment"] = history.pop()
        elif action == "assign_entity" or action == "unassign_entity":
            if entity not in out["entities"]:
                raise ValueError("Invalid entity")
            position = payload.get("position")
            if action == "assign_entity" and (type(position) is not int or position not in out["positions"] or position in assignment.values() or entity in assignment):
                raise ValueError("Invalid placement")
            if action == "unassign_entity" and entity not in assignment:
                raise ValueError("Entity is not placed")
            history.append(dict(assignment))
            out["history"] = history[-100:]
            if action == "assign_entity":
                assignment[entity] = position
            else:
                del assignment[entity]
        return out

    def _statuses(self, state):
        assignment = state["assignment"]
        statuses = []
        for clue in state["constraints"]:
            x, y = clue["entity1"], clue["entity2"]
            if x not in assignment or y not in assignment:
                statuses.append("pending")
                continue
            a, b = assignment[x], assignment[y]
            valid = a < b if clue["type"] == "before" else abs(a-b) == 1 if clue["type"] == "adjacent" else abs(a-b) != 1
            statuses.append("satisfied" if valid else "violated")
        return statuses

    def completion_condition(self, state):
        return len(state["assignment"]) == len(state["entities"]) and all(s == "satisfied" for s in self._statuses(state))

    def public_view(self, state):
        return {"assignment": dict(state["assignment"]), "statuses": self._statuses(state), "can_complete": self.completion_condition(state), "can_undo": bool(state["history"])}

    def evaluate_submission(self, submission, private_context):
        state = private_context.get("state")
        if not state or not self.completion_condition(state):
            return InteractionResult(correct=False, feedback="Place all entities and satisfy each clue.", next_state=LessonState.FEEDBACK)
        proposed = submission.get("submitted_assignment")
        if proposed is not None and proposed != state["assignment"]:
            return InteractionResult(feedback="The response does not match the saved board.", next_state=LessonState.FEEDBACK)
        return InteractionResult(correct=True, score=1, feedback="This is a valid formative arrangement.", next_state=LessonState.TRANSITIONING)


register_simulation_engine(MathematicalEngine())
register_simulation_engine(ConstraintEngine())
