"""Capability-aware semantic validation for lesson packages.

Validates that lesson packages contain educationally meaningful content,
not just structurally valid JSON skeletons. Checks widget-specific
requirements, parameter validity, operation support, and educational
correctness.
"""

import json
import os
import sys
import re
import unicodedata
from dataclasses import dataclass
from typing import Any

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.content.lesson_package import LessonPackage, validate_lesson_package, _has_private_scored_parameters
from app.services.skill_taxonomy import all_canonical_ids
from app.content.curriculum_manifest import (
    SIMULATION_ENGINE_TYPES,
    WIDGET_TYPES,
)


@dataclass
class SemanticError:
    lesson_id: str
    activity_id: str
    field_path: str
    message: str
    severity: str  # "error" or "warning"


# Widget capability contracts: what each widget requires for educational validity
WIDGET_CAPABILITY_CONTRACTS = {
    "execution_stepper": {
        "required_params": ["program"],
        "param_checks": {
            "program": lambda p: isinstance(p, list) and len(p) > 0,
        },
        "empty_check_fields": ["program"],
        "supported_intents": ["discover", "predict", "debug", "construct"],
    },
    "memory_pointer": {
        "required_params": ["array_size", "element_size", "base_address", "initial_values"],
        "empty_check_fields": ["initial_values"],
        "supported_intents": ["discover", "predict", "debug", "construct"],
    },
    "sorting_lab": {
        "required_params": ["algorithm", "array"],
        "empty_check_fields": ["array"],
        "supported_intents": ["discover", "predict", "compare", "construct"],
    },
    "array_lab": {
        "required_params": ["algorithm", "array"],
        "empty_check_fields": ["array"],
        "supported_intents": ["discover", "predict", "construct"],
    },
    "linked_list_lab": {
        "required_params": ["operation", "initial_values"],
        "empty_check_fields": ["initial_values"],
        "supported_intents": ["discover", "predict", "construct"],
    },
    "hash_table_lab": {
        "required_params": ["capacity", "load_factor", "collision_strategy"],
        "supported_intents": ["discover", "predict", "construct"],
    },
    "tree_lab": {
        "required_params": ["tree_type", "operation", "initial_values"],
        "empty_check_fields": ["initial_values"],
        "supported_intents": ["discover", "predict", "construct"],
    },
    "graph_lab": {
        "required_params": ["algorithm", "nodes", "edges"],
        "empty_check_fields": ["nodes", "edges"],
        "supported_intents": ["discover", "predict", "construct"],
    },
    "recursion_lab": {
        "required_params": ["function_type", "input_value"],
        "supported_intents": ["discover", "predict", "construct"],
    },
    "dp_lab": {
        "required_params": ["problem_type"],
        "supported_intents": ["discover", "predict", "construct"],
    },
    "sql_lab": {
        "required_params": ["operation", "tables"],
        "empty_check_fields": ["tables"],
        "supported_intents": ["discover", "predict", "construct"],
    },
    "stack_queue_lab": {
        "required_params": ["structure", "max_size", "initial_values"],
        "empty_check_fields": ["initial_values"],
        "supported_intents": ["discover", "predict", "construct"],
    },
    "math_slider": {
        "required_params": ["problem_type", "base_value"],
        "supported_intents": ["discover", "predict", "construct"],
    },
    "code_sandbox": {
        "required_params": [],
        "supported_intents": ["construct", "debug"],
        "requires_assessment_ref": True,
    },
    "numerical_entry": {
        "required_params": [],
        "supported_intents": ["construct"],
        "requires_assessment_ref": True,
    },
    "language_lab": {
        "required_params": [],
        "supported_intents": ["discover", "construct"],
    },
    "system_lab": {
        "required_params": [],
        "supported_intents": ["discover", "construct"],
    },
    "network_lab": {
        "required_params": [],
        "supported_intents": ["discover", "construct"],
    },
    "constraint_puzzle": {
        "required_params": [],
        "supported_intents": ["discover", "construct"],
    },
    "decision_card": {
        "required_params": [],
        "supported_intents": ["discover", "predict"],
    },
    "cloze_tokens": {
        "required_params": [],
        "supported_intents": ["discover", "construct"],
    },
    "parsons_puzzle": {
        "required_params": [],
        "supported_intents": ["construct", "debug"],
    },
    "array_manipulation": {
        "required_params": ["algorithm", "array"],
        "empty_check_fields": ["array"],
        "supported_intents": ["discover", "predict", "construct"],
    },
    "table_manipulation": {
        "required_params": ["operation", "tables"],
        "empty_check_fields": ["tables"],
        "supported_intents": ["discover", "construct"],
    },
    "execution_lab": {
        "required_params": ["program"],
        "empty_check_fields": ["program"],
        "supported_intents": ["discover", "predict", "construct"],
    },
    "memory_lab": {
        "required_params": ["array_size", "element_size", "base_address", "initial_values"],
        "empty_check_fields": ["initial_values"],
        "supported_intents": ["discover", "predict", "construct"],
    },
    "data_structure_lab": {
        "required_params": ["structure", "operation"],
        "supported_intents": ["discover", "predict", "construct"],
    },
    "math_lab": {
        "required_params": ["problem_type", "base_value"],
        "supported_intents": ["discover", "predict", "construct"],
    },
    "constraint_lab": {
        "required_params": [],
        "supported_intents": ["discover", "construct"],
    },
    "relational_lab": {
        "required_params": ["operation", "tables"],
        "empty_check_fields": ["tables"],
        "supported_intents": ["discover", "construct"],
    },
    "git_lab": {
        "required_params": ["operation"],
        "supported_intents": ["discover", "construct"],
    },
    "interview_lab": {
        "required_params": [],
        "supported_intents": ["discover", "construct"],
    },
}


# Authoring recipes over existing widget interactions. These mechanical
# checks cannot certify renderer behavior, pedagogical review or release.
RECIPE_CONTRACTS = {
    "synchronized_trace": ({"discover", "compare", "debug"}, {"execution_stepper"}, {"program"}, {"step_forward", "step_backward"}),
    "discover_by_manipulation": ({"discover"}, {"slider"}, {"min", "max", "step", "initial"}, {"move_slider"}),
    "predict_then_reveal": ({"predict"}, {"decision_card", "numerical_entry"}, {"question"}, set()),
    "relational_matching": ({"discover", "construct"}, {"table_manipulation"}, {"tables"}, {"join"}),
    "constraint_elimination": ({"discover", "construct"}, {"constraint_puzzle"}, {"entities", "positions", "constraints"}, {"assign_entity", "check_constraint"}),
    "build_incrementally": ({"construct", "debug"}, {"code_sandbox"}, {"language"}, {"write_code", "run_tests"}),
    "retrieval_before_reveal": ({"retrieve"}, {"decision_card", "numerical_entry"}, {"question"}, set()),
}


def normalized_hint(text: str) -> str:
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", text).casefold()))


def validate_recipe_depth(lesson: LessonPackage) -> list[SemanticError]:
    """Validate candidate recipe contracts without certifying learning depth."""
    if lesson.schema_version != 2:
        return []
    errors = []
    hints = {}
    committed_prediction = False
    active_construction = False

    def reject(act, field, message):
        errors.append(SemanticError(lesson.lesson_id, act.id, field, message, "error"))

    for act in lesson.activities:
        recipe = act.choreography
        if recipe is None:
            reject(act, "choreography", "Missing activity recipe")
            continue
        contract = RECIPE_CONTRACTS.get(recipe.recipe_id)
        if contract is None or recipe.version != 1:
            reject(act, "choreography.recipe_id", "Unknown recipe/version")
            continue
        intents, widgets, anchors, actions = contract
        if act.intent not in intents or act.widget_id not in widgets:
            reject(act, "choreography.recipe_id", "Recipe incompatible with activity intent or widget")
        params = act.parameters
        if not anchors.issubset(recipe.anchors) or any(
            k not in params or params[k] in (None, "", [], {}) for k in recipe.anchors
        ):
            reject(act, "choreography.anchors", "Recipe must anchor to actual nonempty scenario parameters")
        required = set(recipe.required_actions)
        supported = actions | {"submit"}
        if recipe.recipe_id in {"predict_then_reveal", "retrieval_before_reveal"}:
            supported |= {"select_option" if act.widget_id == "decision_card" else "enter_value"}
        if not actions.issubset(required) or not required.issubset(act.allowed_actions) or not required.issubset(supported):
            reject(act, "choreography.required_actions", "Required interaction is absent from the activity")
        if not set(act.allowed_actions).issubset(supported | {"reset", "inspect"}):
            reject(act, "allowed_actions", "Activity advertises an action outside the recipe contract")
        if recipe.recipe_id == "discover_by_manipulation":
            values = [params.get(k) for k in ("min", "max", "step", "initial")]
            if not all(type(v) in (int, float) for v in values) or not (values[0] < values[1] and values[2] > 0 and values[0] <= values[3] <= values[1]):
                reject(act, "parameters", "Slider requires bounded numeric range, step and initial value")
        if recipe.recipe_id in {"predict_then_reveal", "retrieval_before_reveal"}:
            if not isinstance(params.get("question"), str) or not params["question"].strip():
                reject(act, "parameters.question", "Prediction/retrieval requires a meaningful question string")
            response = "select_option" if act.widget_id == "decision_card" else "enter_value"
            if response not in required or "submit" not in required:
                reject(act, "choreography.required_actions", "Prediction/retrieval requires a response and explicit commit")
            elif recipe.recipe_id == "predict_then_reveal":
                committed_prediction = True
            if act.widget_id == "decision_card" and (not isinstance(params.get("options"), list) or len(params["options"]) < 2):
                reject(act, "parameters.options", "Choice prediction needs at least two options")
            if "expected" in params or _has_private_scored_parameters(params):
                reject(act, "parameters", "Prediction/retrieval must not contain pre-commit reveal material")
        elif recipe.recipe_id in {"discover_by_manipulation", "relational_matching", "constraint_elimination", "build_incrementally"}:
            active_construction = True
        if not act.objective.strip() or not (act.completion_condition or "").strip():
            reject(act, "completion_condition", "A measurable objective and completion condition are required")
        if act.scored and act.hints:
            reject(act, "hints", "Scored activities cannot expose pedagogical hints before submission")
        for hint in act.hints:
            normalized = normalized_hint(hint)
            if not normalized or normalized in {"think carefully", "try again", "read the question", "keep trying"}:
                reject(act, "hints", "Generic or empty hints do not teach the objective")
            elif normalized in hints and hints[normalized] != normalized_hint(act.objective):
                reject(act, "hints", "Repeated hint across distinct activity objectives requires review")
            else:
                hints[normalized] = normalized_hint(act.objective)
    if lesson.experience in {"discovery_lab", "concept_journey"}:
        if not committed_prediction:
            reject(lesson.activities[0], "activities", "Teaching journey requires prediction before reveal")
        if not active_construction:
            reject(lesson.activities[0], "activities", "Teaching journey requires meaningful manipulation or construction")
    return errors


def validate_semantic(lesson: LessonPackage) -> list[SemanticError]:
    """Run semantic validation on a lesson package."""
    errors: list[SemanticError] = validate_recipe_depth(lesson)

    for act in lesson.activities:
        widget_id = act.widget_id
        contract = WIDGET_CAPABILITY_CONTRACTS.get(widget_id)

        if not contract:
            errors.append(SemanticError(
                lesson_id=lesson.lesson_id,
                activity_id=act.id,
                field_path="widget_id",
                message=f"Widget '{widget_id}' has no capability contract — cannot validate educational validity",
                severity="warning",
            ))
            continue

        params = act.parameters or {}

        # Check required parameters
        for required in contract.get("required_params", []):
            if required not in params or params[required] is None:
                errors.append(SemanticError(
                    lesson_id=lesson.lesson_id,
                    activity_id=act.id,
                    field_path=f"parameters.{required}",
                    message=f"Required parameter '{required}' is missing for widget '{widget_id}'",
                    severity="error",
                ))

        # Check empty check fields
        for field in contract.get("empty_check_fields", []):
            value = params.get(field)
            if value is None:
                errors.append(SemanticError(
                    lesson_id=lesson.lesson_id,
                    activity_id=act.id,
                    field_path=f"parameters.{field}",
                    message=f"Parameter '{field}' is None — educational scenario is empty",
                    severity="error",
                ))
            elif isinstance(value, list) and len(value) == 0:
                errors.append(SemanticError(
                    lesson_id=lesson.lesson_id,
                    activity_id=act.id,
                    field_path=f"parameters.{field}",
                    message=f"Parameter '{field}' is an empty list — no scenario data",
                    severity="error",
                ))
            elif isinstance(value, dict) and len(value) == 0:
                errors.append(SemanticError(
                    lesson_id=lesson.lesson_id,
                    activity_id=act.id,
                    field_path=f"parameters.{field}",
                    message=f"Parameter '{field}' is an empty dict — no scenario data",
                    severity="error",
                ))

        # Check param type checks
        for field, check_fn in contract.get("param_checks", {}).items():
            if field in params and not check_fn(params[field]):
                errors.append(SemanticError(
                    lesson_id=lesson.lesson_id,
                    activity_id=act.id,
                    field_path=f"parameters.{field}",
                    message=f"Parameter '{field}' fails semantic check for widget '{widget_id}'",
                    severity="error",
                ))

        # Check assessment_ref for widgets that require it
        if contract.get("requires_assessment_ref") and act.scored and not act.assessment_ref:
            errors.append(SemanticError(
                lesson_id=lesson.lesson_id,
                activity_id=act.id,
                field_path="assessment_ref",
                message=f"Widget '{widget_id}' requires an assessment_ref for scored activities",
                severity="error",
            ))

        # Check completion condition
        if not act.completion_condition:
            errors.append(SemanticError(
                lesson_id=lesson.lesson_id,
                activity_id=act.id,
                field_path="completion_condition",
                message="Activity has no completion condition — cannot determine when student is done",
                severity="warning",
            ))

        # Check hints for discover/predict activities
        if act.intent in ("discover", "predict") and not act.hints:
            errors.append(SemanticError(
                lesson_id=lesson.lesson_id,
                activity_id=act.id,
                field_path="hints",
                message=f"Intent '{act.intent}' should have hints for student guidance",
                severity="warning",
            ))

        # ── Negative regression checks (Part 23) ──
        # Reject known educationally-incorrect substitution patterns found in c5eab7e.

        skill = lesson.skill_id or ""
        params = act.parameters or {}

        # Probability must not be represented by a generic percentage slider.
        if "probability" in skill and widget_id == "math_slider":
            if params.get("problem_type") == "percentage":
                errors.append(SemanticError(
                    lesson_id=lesson.lesson_id,
                    activity_id=act.id,
                    field_path="parameters.problem_type",
                    message="Probability must not be represented by a generic percentage slider; use probability_lab with draws from a finite population",
                    severity="error",
                ))

        # Dynamic dispatch / polymorphism must not be reduced to bare variable
        # assignment and printing. A dispatch lesson must include method/class
        # operations that actually exhibit dynamic dispatch.
        if ("dispatch" in skill or "polymorphism" in skill) and widget_id == "execution_stepper":
            program = params.get("program", [])
            dispatch_ops = {"method_call", "virtual_call", "dispatch", "invoke",
                            "class_def", "object_create", "override", "super_call",
                            "dynamic_dispatch"}
            if isinstance(program, list) and not any(
                isinstance(step, dict) and step.get("op") in dispatch_ops
                for step in program
            ):
                errors.append(SemanticError(
                    lesson_id=lesson.lesson_id,
                    activity_id=act.id,
                    field_path="parameters.program",
                    message="Dynamic dispatch/polymorphism must not be represented by variable assignment and printing alone; include method dispatch or class operations",
                    severity="error",
                ))

        # A referenced simulation engine must be a known, available engine.
        if act.simulation_engine_id is not None:
            if act.simulation_engine_id not in SIMULATION_ENGINE_TYPES:
                errors.append(SemanticError(
                    lesson_id=lesson.lesson_id,
                    activity_id=act.id,
                    field_path="simulation_engine_id",
                    message=f"Simulation engine '{act.simulation_engine_id}' is not available; expected one of {sorted(SIMULATION_ENGINE_TYPES)}",
                    severity="error",
                ))

    return errors


def main():
    pkg_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "content", "lesson_packages")
    skill_ids = set(all_canonical_ids())

    files = sorted([f for f in os.listdir(pkg_dir) if f.endswith(".json")])

    semantic_errors: list[SemanticError] = []
    structural_errors = 0
    total_packages = len(files)
    upgraded_packages = 0

    # Track which lessons were in our upgrade batches
    upgraded_ids = {
        "cpp.move_semantics.01", "python.decorators.01", "c.dynamic_memory.malloc.01",
        "java.polymorphism.overriding.01", "dsa.arrays.two_pointers.02",
        "dsa.binary_search.fundamentals.02", "dsa.stack.fundamentals.02",
        "dsa.queue.fundamentals.02", "dsa.sorting.bubble.02", "dsa.linked_list.traversal.02",
        "dsa.hashing.map.02", "dsa.trees.bst.insert.02", "dsa.graphs.bfs.02",
        "recursion.factorial.02", "dp.fibonacci.02", "sql.select.fundamentals.02",
        "sql.join.inner.02", "sql.join.left.02", "sql.group_by.02",
        "aptitude.percentage.fundamentals.02", "aptitude.profit_loss.02",
        "aptitude.simple_interest.02", "reasoning.seating.circular.01",
        "reasoning.direction.02", "reasoning.blood_relations.02",
        "pseudocode.tracing.01", "pseudocode.off_by_one.01",
        "os.cpu_scheduling_round_robin.01", "os.page_replacement_lru.01",
        "networking.subnetting.01", "networking.dns.01",
        "english.sentence_correction.01", "git.merge_rebase.01",
        "software_engineering.tdd.01",
    }

    for f in files:
        filepath = os.path.join(pkg_dir, f)
        with open(filepath) as fh:
            data = json.load(fh)

        lesson_id = data.get("lesson_id", f.replace(".json", ""))
        if lesson_id in upgraded_ids:
            upgraded_packages += 1

        # Structural validation
        try:
            pkg = LessonPackage(**data)
            errs = validate_lesson_package(pkg, skill_ids=skill_ids)
            if errs:
                structural_errors += len(errs)
        except Exception as e:
            structural_errors += 1

        # Semantic validation
        pkg = LessonPackage(**data)
        sem_errs = validate_semantic(pkg)
        semantic_errors.extend(sem_errs)

    print(f"Total packages: {total_packages}")
    print(f"Upgraded packages: {upgraded_packages}")
    print(f"Structural errors: {structural_errors}")
    print(f"Semantic errors: {len(semantic_errors)}")

    # Categorize semantic errors
    error_count = sum(1 for e in semantic_errors if e.severity == "error")
    warning_count = sum(1 for e in semantic_errors if e.severity == "warning")
    print(f"  Errors: {error_count}")
    print(f"  Warnings: {warning_count}")

    # Show errors by lesson
    errors_by_lesson: dict[str, list[SemanticError]] = {}
    for e in semantic_errors:
        if e.severity == "error":
            errors_by_lesson.setdefault(e.lesson_id, []).append(e)

    if errors_by_lesson:
        print("\nLessons with semantic errors:")
        for lid, errs in sorted(errors_by_lesson.items()):
            print(f"  {lid}:")
            for e in errs:
                print(f"    - {e.activity_id}:{e.field_path} - {e.message}")

    # Check upgraded packages specifically
    upgraded_errors = [e for e in semantic_errors if e.lesson_id in upgraded_ids and e.severity == "error"]
    print(f"\nUpgraded packages with semantic errors: {len(upgraded_errors)}")
    if upgraded_errors:
        upgraded_by_lesson: dict[str, list[SemanticError]] = {}
        for e in upgraded_errors:
            upgraded_by_lesson.setdefault(e.lesson_id, []).append(e)
        for lid, errs in sorted(upgraded_by_lesson.items()):
            print(f"  {lid}:")
            for e in errs:
                print(f"    - {e.activity_id}:{e.field_path} - {e.message}")

    return 1 if (structural_errors > 0 or error_count > 0) else 0


if __name__ == "__main__":
    sys.exit(main())
