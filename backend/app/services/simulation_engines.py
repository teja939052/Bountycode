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

    def transition(self, state: Dict[str, Any], action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        new_state = dict(state)

        if action == "call_virtual":
            obj_id = payload.get("object_id")
            method_name = payload.get("method_name")
            if obj_id in new_state["objects"]:
                obj = new_state["objects"][obj_id]
                dynamic_cls = obj["dynamic_type"]
                cls = new_state["classes"].get(dynamic_cls)
                resolved = None
                current = dynamic_cls
                while current:
                    if method_name in current.get("virtual_methods", {}):
                        resolved = current["virtual_methods"][method_name]
                        break
                    base = current.get("base")
                    if base:
                        current = new_state["classes"].get(base)
                    else:
                        break
                new_state["last_call"] = {
                    "object_id": obj_id,
                    "static_type": obj["static_type"],
                    "dynamic_type": dynamic_cls,
                    "method": method_name,
                    "resolved_in": resolved.get("class") if resolved else None,
                    "virtual": True,
                }

        elif action == "call_non_virtual":
            obj_id = payload.get("object_id")
            method_name = payload.get("method_name")
            if obj_id in new_state["objects"]:
                obj = new_state["objects"][obj_id]
                static_cls = obj["static_type"]
                cls = new_state["classes"].get(static_cls)
                resolved = cls.get("non_virtual_methods", {}).get(method_name) if cls else None
                new_state["last_call"] = {
                    "object_id": obj_id,
                    "static_type": static_cls,
                    "dynamic_type": obj["dynamic_type"],
                    "method": method_name,
                    "resolved_in": resolved.get("class") if resolved else None,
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
