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


def test_python_conditionals_notebooks_execute_the_authored_branches():
    from app.services.program_machine import initialize, public_view, transition

    expected_outputs = {
        "python.conditionals.if_else.01": {"discover": ["negative", "nonnegative"], "predict": ["Pay"]},
        "python.conditionals.if_elif_else.01": {"discover": ["pass"], "predict": ["excellent"]},
    }
    for lesson_id, outputs in expected_outputs.items():
        package = _package(lesson_id)
        assert all(beat["covered"] for beat in notebook_beat_coverage(package.activities))
        assert not [error for error in validate_semantic(package) if error.severity == "error"]
        by_id = {activity.id: activity for activity in package.activities}
        assert by_id["predict"].parameters["prediction_required"] is True
        for activity_id, output in outputs.items():
            state = initialize(by_id[activity_id].parameters["program"], {})
            for _ in range(40):
                if public_view(state)["status"] != "running":
                    break
                state = transition(state, "step_forward")
            assert public_view(state)["status"] == "halted"
            assert public_view(state)["output"] == output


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

    feel = variables.activities[0]
    assert feel.intent == "feel"
    assert feel.widget_id == "decision_card"
    assert feel.scored is False and feel.assessment_ref is None
    assert feel.allowed_actions == ["select_option", "continue"]
    assert len(feel.parameters["options"]) == 2
    assert not any("correct" in option for option in feel.parameters["options"])

    # The package contract reports exactly what is authored; it does not turn
    # the new formative activities into mastery or human-review evidence.
    for package in (variables, arrays, conditionals):
        coverage = {item["id"]: item for item in notebook_beat_coverage(package.activities)}
        if package.lesson_id == "coding.variables.intro.01":
            assert coverage["feel"]["covered"] is True
        assert coverage["discover"]["covered"] is True
        assert coverage["predict"]["covered"] is True
        assert coverage["build"]["covered"] is True
        assert coverage["break"]["covered"] is True
        assert coverage["transfer"]["covered"] is True
        assert coverage["return"]["covered"] is True


def test_memory_layout_semantics_validate_engine_authored_reference_state():
    original = _package("java.types_objects.01")
    discover = next(a for a in original.activities if a.id == "discover")
    assert discover.simulation_engine_id == "java_reference_v1"
    assert not {"stack", "heap"} & discover.parameters.keys()
    from app.services.simulation_engines import JavaReferenceEngine
    engine = JavaReferenceEngine()
    state = engine.initialize(discover.parameters, seed=1)
    view = engine.public_view(state)
    assert view["stack"] and view["heap"]
    assert not [e for e in validate_semantic(original) if e.activity_id == "discover" and e.severity == "error"]

    broken = original.model_copy(deep=True)
    broken_discover = next(a for a in broken.activities if a.id == "discover")
    del broken_discover.parameters["objects"]
    errors = [e for e in validate_semantic(broken) if e.activity_id == "discover" and e.severity == "error"]
    assert any(e.field_path == "parameters.objects" for e in errors)


def test_memory_layout_missing_parameters_still_fail_without_reference_engine():
    lesson = _package("java.types_objects.01").model_copy(deep=True)
    discover = next(a for a in lesson.activities if a.id == "discover")
    discover.simulation_engine_id = None
    errors = [e.field_path for e in validate_semantic(lesson) if e.activity_id == "discover" and e.severity == "error"]
    assert "parameters.stack" in errors and "parameters.heap" in errors


def test_memory_layout_legacy_and_python_reference_shapes_are_checked_separately():
    lesson = _package("java.types_objects.01").model_copy(deep=True)
    discover = next(a for a in lesson.activities if a.id == "discover")
    discover.parameters = {"stack": [{"name": "value", "value": 2}], "heap": []}
    assert not [e for e in validate_semantic(lesson) if e.activity_id == "discover" and e.severity == "error"]
    discover.simulation_engine_id = "python_reference_v1"
    discover.parameters = {"objects": [{"id": "list1", "type": "list", "value": [1]}], "names": {"a": "list1"}}
    assert not [e for e in validate_semantic(lesson) if e.activity_id == "discover" and e.severity == "error"]
    discover.parameters["names"] = ["a"]
    assert any(e.field_path == "parameters.names" for e in validate_semantic(lesson) if e.activity_id == "discover")
