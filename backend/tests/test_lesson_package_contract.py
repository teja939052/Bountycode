"""Contract compatibility tests for the versioned lesson package schema.

These tests ensure the lesson package schema (backend/app/content/lesson_package.py)
stays compatible with the canonical registries (curriculum_manifest) and the
existing LessonDefinition runtime adapter. They are the backend half of the
frontend/backend contract synchronization guarantee.

Validation is layered:
  * Pydantic field/model validators reject malformed activities at construction
    (scoring contract, duplicate activity ids, unknown widget/intent/engine).
  * ``validate_lesson_package`` owns cross-package concerns: skill references,
    prerequisites, experience template, and structured duplicate reporting.
"""
from __future__ import annotations

import pytest
from pydantic import ValidationError
from pathlib import Path

from app.content.curriculum_manifest import (
    INSTRUCTIONAL_INTENT,
    SIMULATION_ENGINE_TYPES,
    WIDGET_TYPES,
)
from app.content.lesson_package import (
    Activity,
    EXPERIENCE_TEMPLATES,
    LessonPackage,
    PackageValidationError,
    package_to_lesson_definition,
    validate_lesson_package,
)


def _base_package(**overrides) -> LessonPackage:
    data = dict(
        lesson_id="aptitude.percentage.discount.01",
        content_version=1,
        skill_id="aptitude.percentage_fundamentals",
        title="Discovering Discounts",
        estimated_minutes=8,
        experience="discovery_lab",
        activities=[
            Activity(
                id="explore",
                intent="discover",
                widget_id="numerical_entry",
                simulation_engine_id="mathematical_v1",
                scored=False,
                objective="Understand percentage reduction",
                parameters={"base_value": 1000, "percentage": 20},
                allowed_actions=["change_base", "change_percentage", "reset"],
            ),
            Activity(
                id="predict",
                intent="predict",
                widget_id="numerical_entry",
                scored=True,
                objective="Compute final price",
                assessment_ref="percentage_discount_014",
            ),
        ],
    )
    data.update(overrides)
    return LessonPackage(**data)


def test_valid_package_passes_validation():
    pkg = _base_package()
    errors = validate_lesson_package(
        pkg,
        skill_ids={"aptitude.percentage_fundamentals", "dsa.arrays"},
    )
    assert errors == []


@pytest.mark.parametrize("registry,category", [
    ("widget_ids", "widget"),
    ("engine_ids", "engine"),
    ("intent_ids", "intent"),
])
def test_explicitly_empty_registry_rejects_unsupported_capabilities(registry, category):
    errors = validate_lesson_package(_base_package(), skill_ids=set(), **{registry: set()})
    assert any(error.category == category for error in errors)


def test_scored_activity_requires_assessment_ref():
    with pytest.raises(ValidationError):
        _base_package(activities=[
            Activity(id="a", intent="predict", widget_id="decision_card", scored=True),
        ])


def test_scored_activity_rejects_nested_private_answer_material():
    with pytest.raises(ValidationError, match="private grading parameters"):
        Activity(id="a", intent="predict", widget_id="decision_card", scored=True,
                 assessment_ref="ref", parameters={"questions": [{"options": ["A", "B"], "correct_index": 0}]})
    package = _base_package()
    package.activities[1].parameters = {"nested": [{"explanation": "answer reveal"}]}
    assert any(e.category == "scoring" for e in validate_lesson_package(package, skill_ids=set()))
    assert Activity(id="a", intent="predict", widget_id="decision_card", scored=True,
                    assessment_ref="ref", parameters={"questions": [{"options": ["A", "B"]}]}).scored


@pytest.mark.parametrize("field", ["parameters", "personalization_metadata"])
def test_scored_activity_rejects_expected_and_nested_metadata_answers(field):
    for secret in ({"nested": [{"expected": 42}]}, {"nested": {"answer_key": "A"}}):
        with pytest.raises(ValidationError, match="private grading parameters"):
            Activity(id="a", intent="predict", widget_id="decision_card", scored=True,
                     assessment_ref="ref", **{field: secret})
    # Formative teaching state can retain its public model inputs.
    assert Activity(id="a", intent="predict", widget_id="decision_card", scored=False,
                    parameters={"expected": 42}).parameters["expected"] == 42


def test_unscored_activity_forbids_assessment_ref():
    with pytest.raises(ValidationError):
        _base_package(activities=[
            Activity(id="a", intent="discover", widget_id="numerical_entry", scored=False, assessment_ref="ref"),
        ])


def test_unknown_skill_reported():
    pkg = _base_package()
    pkg.skill_id = "no.such.skill"
    errors = validate_lesson_package(
        pkg,
        skill_ids={"dsa.arrays"},
    )
    assert any(e.category == "skill" for e in errors)


def test_duplicate_activity_ids_rejected_at_construction():
    with pytest.raises(ValidationError):
        _base_package(activities=[
            Activity(id="a", intent="discover", widget_id="numerical_entry", scored=False),
            Activity(id="a", intent="predict", widget_id="decision_card", scored=True, assessment_ref="r"),
        ])


def test_package_to_lesson_definition_shape():
    pkg = _base_package()
    ld = package_to_lesson_definition(pkg)
    assert ld["id"] == pkg.lesson_id
    assert ld["canonical_skill"] == pkg.skill_id
    assert len(ld["steps"]) == 2
    # Scored activity is an assessment; unscored is interactive.
    assert ld["steps"][0]["step_type"] == "interactive"
    assert ld["steps"][1]["step_type"] == "assessment"
    # No answer leaks into the adapted lesson definition.
    for step in ld["steps"]:
        assert step.get("correct_index") is None


def test_error_shape_is_structured():
    pkg = _base_package()
    pkg.skill_id = "no.such.skill"
    errors = validate_lesson_package(
        pkg,
        skill_ids={"dsa.arrays"},
    )
    assert len(errors) == 1
    e = errors[0]
    assert isinstance(e, PackageValidationError)
    assert e.lesson_id == pkg.lesson_id
    assert e.field_path == "skill_id"
    assert e.category == "skill"
    assert e.expected is not None


def test_all_registry_values_are_non_empty():
    assert len(WIDGET_TYPES) > 0
    assert len(SIMULATION_ENGINE_TYPES) > 0
    assert len(INSTRUCTIONAL_INTENT) > 0
    assert len(EXPERIENCE_TEMPLATES) > 0


@pytest.mark.parametrize("slug,skill", [
    ("c.arrays.01", "c.arrays_c"),
    ("behavioral.conflict.01", "behavioral_interview.conflict_resolution"),
    ("communication.presentation.01", "communication.presentation_skills"),
    ("internet.dns.01", "networking.dns"),
    ("interview.problem_solving.01", "technical_interview.problem_solving_approach"),
    ("dsa.graphs.topo.01", "dsa.topological_sort"),
    ("sql.subqueries.01", "sql.subqueries"),
    ("python.oop.inheritance.01", "python.inheritance"),
])
def test_corrected_packages_reference_canonical_competencies(slug, skill):
    from app.services.skill_taxonomy import all_canonical_ids
    from app.tools.generate_lesson_packages import LESSONS
    directory = Path(__file__).resolve().parents[1] / "app/content/lesson_packages"
    package = LessonPackage.model_validate_json((directory / f"{slug}.json").read_bytes())
    assert package.skill_id == skill
    assert package.content_version >= 2
    ids = set(all_canonical_ids())
    assert validate_lesson_package(package, skill_ids=ids, prerequisite_skills=ids) == []
    assert next(row for row in LESSONS if row["lesson_id"] == slug)["skill_id"] == skill


@pytest.mark.parametrize("dependent,source", [
    ("java.exceptions.try_catch.01", "java.classes.objects.02"),
    ("python.collections.tuples.01", "python.variables.types.01"),
    ("dsa.sorting.bubble.01", "dsa.arrays.traversal.01"),
    ("cpp.classes.encapsulation.01", "cpp.classes.objects.02"),
])
def test_prerequisite_uses_exact_referenced_lesson_skill(dependent, source):
    from app.services.skill_taxonomy import all_canonical_ids
    directory = Path(__file__).resolve().parents[1] / "app/content/lesson_packages"
    package = LessonPackage.model_validate_json((directory / f"{dependent}.json").read_bytes())
    previous = LessonPackage.model_validate_json((directory / f"{source}.json").read_bytes())
    assert previous.skill_id in all_canonical_ids()
    assert previous.skill_id in package.prerequisites
    assert source not in package.prerequisites
    assert package.skill_id not in package.prerequisites


def _recipe_candidate():
    return _base_package(schema_version=2, activities=[
        Activity(id="manipulate", intent="discover", widget_id="slider", objective="Change the discount rate",
                 parameters={"min": 0, "max": 100, "step": 5, "initial": 20},
                 allowed_actions=["move_slider"], hints=["Compare the discount with the original price."],
                 completion_condition="rate_changed", choreography={"recipe_id": "discover_by_manipulation",
                   "anchors": ["min", "max", "step", "initial"], "required_actions": ["move_slider"]}),
        Activity(id="predict", intent="predict", widget_id="numerical_entry", objective="Predict the final price",
                 parameters={"question": "What remains after a 20 percent discount on 100?"},
                 allowed_actions=["enter_value", "submit"], hints=["Subtract the discount from the original price."],
                 completion_condition="prediction_committed", choreography={"recipe_id": "predict_then_reveal",
                   "anchors": ["question"], "required_actions": ["enter_value", "submit"]}),
    ])


def test_v2_candidate_mechanical_recipe_gate_and_legacy_runtime_boundary():
    from app.tools.validate_curriculum_semantic import validate_recipe_depth
    candidate = _recipe_candidate()
    assert validate_recipe_depth(candidate) == []
    with pytest.raises(ValueError, match="legacy runtime"):
        package_to_lesson_definition(candidate)
    with pytest.raises(ValidationError, match="choreography"):
        _base_package(schema_version=2)
    with pytest.raises(ValidationError):
        _base_package(schema_version=3)


@pytest.mark.parametrize("defect,field", [
    ("missing_action", "choreography.required_actions"),
    ("invalid_recipe", "choreography.recipe_id"),
    ("missing_anchor", "choreography.anchors"),
    ("unsupported_widget", "choreography.recipe_id"),
    ("reveal", "parameters"),
    ("repeated_hint", "hints"),
    ("generic_hint", "hints"),
    ("no_prediction", "activities"),
    ("invalid_slider", "parameters"),
    ("unsupported_action", "allowed_actions"),
    ("invalid_question", "parameters.question"),
])
def test_recipe_depth_rejects_known_mechanical_defects(defect, field):
    from app.tools.validate_curriculum_semantic import validate_semantic
    candidate = _recipe_candidate()
    discover, predict = candidate.activities
    if defect == "missing_action":
        predict.allowed_actions.remove("submit")
    elif defect == "invalid_recipe":
        predict.choreography.recipe_id = "made_up"
    elif defect == "missing_anchor":
        predict.parameters.pop("question")
    elif defect == "unsupported_widget":
        predict.widget_id = "code_sandbox"
    elif defect == "reveal":
        predict.parameters["correct_answer"] = 80
    elif defect == "repeated_hint":
        predict.hints = [discover.hints[0].upper().rstrip(".")]
    elif defect == "generic_hint":
        predict.hints = ["Think carefully!"]
    elif defect == "no_prediction":
        candidate.activities.pop()
    elif defect == "invalid_slider":
        discover.parameters["step"] = 0
    elif defect == "unsupported_action":
        predict.allowed_actions.append("reveal_answer_without_submission")
    elif defect == "invalid_question":
        predict.parameters["question"] = ["question"]
    assert any(e.field_path == field and e.severity == "error" for e in validate_semantic(candidate))
