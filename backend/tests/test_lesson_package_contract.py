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

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.content.curriculum_manifest import (
    CURRICULUM_MANIFEST,
    INSTRUCTIONAL_INTENT,
    SIMULATION_ENGINE_TYPES,
    WIDGET_TYPES,
)
from app.content.lesson_package import (
    Activity,
    EXPERIENCE_TEMPLATES,
    LessonPackage,
    PackageValidationError,
    notebook_beat_coverage,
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


def test_scored_activity_requires_assessment_ref():
    with pytest.raises(ValidationError):
        _base_package(activities=[
            Activity(id="a", intent="predict", widget_id="decision_card", scored=True),
        ])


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


@pytest.mark.parametrize("intent", ["feel", "context", "story"])
def test_feel_context_story_intents_cover_the_notebook_feel_beat(intent):
    pkg = _base_package(activities=[
        Activity(
            id="feel-context",
            intent=intent,
            widget_id="decision_card",
            scored=False,
            objective="Connect the lesson to a concrete student situation",
            parameters={"question": "What would you expect to happen?", "options": ["A", "B"]},
            allowed_actions=["select_option", "reset"],
        ),
    ])
    lesson = package_to_lesson_definition(pkg)
    feel = next(beat for beat in lesson["lesson_beats"] if beat["id"] == "feel")
    assert feel["covered"] is True
    assert feel["activity_ids"] == ["feel-context"]


def test_package_to_lesson_definition_shape():
    pkg = _base_package()
    ld = package_to_lesson_definition(pkg)
    assert ld["id"] == pkg.lesson_id
    assert ld["canonical_skill"] == pkg.skill_id
    assert len(ld["steps"]) == 2
    assert [beat["id"] for beat in ld["lesson_beats"]] == [
        "feel", "discover", "predict", "build", "break", "transfer", "return",
    ]
    assert ld["lesson_beats"][1]["covered"] is True
    assert ld["lesson_beats"][2]["covered"] is True
    assert ld["lesson_beats"][0]["covered"] is False
    assert ld["lesson_beats"][1]["activity_ids"] == ["explore"]
    assert ld["lesson_beats"][2]["activity_ids"] == ["predict"]
    # Scored activity is an assessment; formative widgets mount as visual labs.
    assert ld["steps"][0]["step_type"] == "visual_lab"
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


def test_java_preview_packages_cover_all_seven_notebook_beats():
    package_dir = Path(__file__).parents[1] / "app" / "content" / "lesson_packages"
    lesson_ids = (
        "java.types_objects.01",
        "java.arrays.02",
        "java.methods.01",
        "java.references.dispatch.vertical.01",
        "java.polymorphism.dispatch.01",
    )
    required_engines = {
        "java.types_objects.01": {"java_reference_v1"},
        "java.arrays.02": {"array_algorithm_v1", "programming_state_v1"},
        "java.methods.01": {"programming_state_v1"},
        "java.references.dispatch.vertical.01": {"java_reference_v1", "java_dispatch_v1"},
        "java.polymorphism.dispatch.01": {"java_reference_v1", "java_dispatch_v1"},
    }
    for lesson_id in lesson_ids:
        raw = json.loads((package_dir / f"{lesson_id}.json").read_text(encoding="utf-8"))
        package = LessonPackage.model_validate(raw)
        errors = validate_lesson_package(
            package,
            skill_ids=set(CURRICULUM_MANIFEST.all_skill_ids()),
        )
        assert not errors, f"{lesson_id} has package contract errors: {errors}"
        coverage = notebook_beat_coverage(package.activities)
        missing = [beat["label"] for beat in coverage if not beat["covered"]]
        assert not missing, f"{lesson_id} is missing notebook beats: {missing}"
        assert all(beat["interactive"] for beat in coverage)
        registered = {activity.simulation_engine_id for activity in package.activities}
        assert required_engines[lesson_id] <= registered, (
            f"{lesson_id} is missing its concept-specific engine binding"
        )
        for activity in package.activities:
            if activity.simulation_engine_id:
                assert "complete" in activity.allowed_actions, (
                    f"{lesson_id}:{activity.id} has no learner completion action"
                )
        build = next(activity for activity in package.activities if activity.intent == "construct")
        repair = next(activity for activity in package.activities if activity.intent == "debug")
        assert build.widget_id == "code_sandbox" and build.parameters.get("starter_code")
        adapted = package_to_lesson_definition(package)
        assert adapted["skill_id"] == package.skill_id
        assert all(step["language"] == "java" for step in adapted["steps"])
        assert all(step["step_type"] == "visual_lab" for step in adapted["steps"] if not step["scored"])
        assert repair.parameters.get("repair_prompt")
        assert build.parameters.get("repair_link") == f"{lesson_id}.debug"
        assert repair.parameters.get("repair_link") == f"{lesson_id}.construct"
        assert build.parameters.get("independent_assessment_skill") == package.skill_id
        assert build.parameters.get("assessment_availability") == "server_catalog_only"


def test_all_registry_values_are_non_empty():
    assert len(WIDGET_TYPES) > 0
    assert len(SIMULATION_ENGINE_TYPES) > 0
    assert len(INSTRUCTIONAL_INTENT) > 0
    assert len(EXPERIENCE_TEMPLATES) > 0
