"""Student-facing payload checks for the first content conversion slice."""

from pathlib import Path

from app.content.lesson_package import LessonPackage, notebook_beat_coverage
from app.tools.validate_curriculum_semantic import validate_semantic


ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIR = ROOT / "app" / "content" / "lesson_packages"


def _package(lesson_id: str) -> LessonPackage:
    return LessonPackage.model_validate_json(
        (PACKAGE_DIR / f"{lesson_id}.json").read_text(encoding="utf-8")
    )


def test_foundation_slice_contains_real_break_transfer_and_return_payloads():
    expected = {
        "coding.variables.intro.01": {"debug", "transfer", "retrieve"},
        "computational_thinking.conditional_execution.01": {"debug", "transfer", "retrieve"},
        "c.arrays.bounds.01": {"debug", "transfer", "retrieve"},
        "c.loops.for.01": {"debug", "transfer", "retrieve"},
        "dsa.arrays.two_pointers.01": {"debug", "transfer", "retrieve"},
        "computational_thinking.loop_tracing.01": {"debug", "transfer", "retrieve"},
        "java.types_objects.01": {"debug", "transfer", "retrieve"},
        "java.arrays.02": {"debug", "transfer", "retrieve"},
        "java.methods.01": {"debug", "transfer", "retrieve"},
        "java.polymorphism.dispatch.01": {"debug", "transfer", "retrieve"},
        "java.references.dispatch.vertical.01": {"debug", "transfer", "retrieve"},
    }
    for lesson_id, intents in expected.items():
        package = _package(lesson_id)
        assert package.content_version >= 2
        assert all(activity.objective.strip() for activity in package.activities)
        assert intents <= {activity.intent for activity in package.activities}
        assert all(activity.parameters is not None for activity in package.activities)


def test_converted_packages_pass_semantic_widget_contracts():
    lesson_ids = [
        "coding.variables.intro.01",
        "computational_thinking.conditional_execution.01",
        "c.arrays.bounds.01",
        "c.loops.for.01",
        "dsa.arrays.two_pointers.01",
        "computational_thinking.loop_tracing.01",
        "java.types_objects.01",
        "java.arrays.02",
        "java.methods.01",
        "java.polymorphism.dispatch.01",
        "java.references.dispatch.vertical.01",
    ]
    for lesson_id in lesson_ids:
        errors = [error for error in validate_semantic(_package(lesson_id)) if error.severity == "error"]
        assert errors == [], [(error.activity_id, error.field_path, error.message) for error in errors]


def test_foundation_slice_has_concept_specific_interactions_and_server_build_gate():
    variables = _package("coding.variables.intro.01")
    arrays = _package("c.arrays.bounds.01")
    conditionals = _package("computational_thinking.conditional_execution.01")

    assert variables.activities[-1].widget_id == "decision_card"
    assert "copied value" in variables.activities[-1].objective.lower()
    assert arrays.activities[-2].widget_id == "code_sandbox"
    assert "out" in arrays.activities[-2].hints[0].lower()
    assert conditionals.activities[-2].intent == "transfer"
    assert any(activity.scored and activity.assessment_ref for activity in variables.activities)
    assert any(activity.scored and activity.assessment_ref for activity in arrays.activities)

    # The package contract reports exactly what is authored; it does not turn
    # the new formative activities into mastery or human-review evidence.
    for package in (variables, arrays, conditionals):
        coverage = {item["id"]: item for item in notebook_beat_coverage(package.activities)}
        assert coverage["discover"]["covered"] is True
        assert coverage["predict"]["covered"] is True
        assert coverage["build"]["covered"] is True
        assert coverage["break"]["covered"] is True
        assert coverage["transfer"]["covered"] is True
        assert coverage["return"]["covered"] is True
