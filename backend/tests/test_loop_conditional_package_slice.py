"""Focused evidence for the executable C/Python loop and conditional slice."""

from pathlib import Path

import pytest

from app.content.lesson_package import LessonPackage, validate_lesson_package
from app.services.lesson_runtime import ProgramMachineEngine, get_simulation_engine
from app.services.skill_taxonomy import all_canonical_ids


PACKAGES = Path(__file__).resolve().parents[1] / "app/content/lesson_packages"

# Independent expected outputs. These are deliberately not read from package
# parameters so a malformed trace cannot make its own test pass.
TRACE_CASES = {
    "c.conditionals.01": {
        "discover": ["Pass"],
        "predict": ["Practice"],
    },
    "c.loops.for.01": {
        "discover": [10],
        "predict": [0, 1, 2],
    },
    "python.conditionals.01": {
        "discover": ["B"],
        "predict": ["Needs practice"],
    },
    "python.loops.01": {
        "discover": [6],
        "predict": [1, 2, 3, 4, 5],
    },
}


def load_package(lesson_id: str) -> LessonPackage:
    return LessonPackage.model_validate_json(
        (PACKAGES / f"{lesson_id}.json").read_text(encoding="utf-8")
    )


@pytest.mark.parametrize("lesson_id", sorted(TRACE_CASES))
def test_loop_conditional_packages_execute_and_grade_predictions(lesson_id: str):
    package = load_package(lesson_id)
    skills = set(all_canonical_ids())
    assert not validate_lesson_package(
        package, skill_ids=skills, prerequisite_skills=skills
    )
    assert package.content_version >= 4

    engine = get_simulation_engine("programming_state_v1")
    assert isinstance(engine, ProgramMachineEngine)
    activities = {activity.id: activity for activity in package.activities}

    for activity_id, expected_output in TRACE_CASES[lesson_id].items():
        activity = activities[activity_id]
        assert activity.widget_id == "execution_stepper"
        assert activity.simulation_engine_id == "programming_state_v1"
        assert activity.allowed_actions == [
            "step_forward",
            "step_backward",
            "reset",
        ]
        assert activity.completion_condition == "trace_halted"

        state = engine.initialize(activity.parameters, seed=123)
        initial = engine.public_view(state)
        assert initial["status"] == "running"
        assert initial["variables"] == {}

        stepped = engine.transition(state, "step_forward", {})
        rewound = engine.transition(stepped, "step_backward", {})
        assert engine.public_view(rewound) == initial

        for _ in range(64):
            if engine.public_view(state)["status"] == "halted":
                break
            state = engine.transition(state, "step_forward", {})
        view = engine.public_view(state)
        assert view["status"] == "halted"
        assert view["output"] == expected_output
        assert engine.completion_condition(state)

        correct = engine.evaluate_submission(
            {"predicted_output": expected_output},
            {"expected_output": expected_output},
        )
        incorrect = engine.evaluate_submission(
            {"predicted_output": ["not the trace"]},
            {"expected_output": expected_output},
        )
        assert (correct.correct, correct.score) == (True, 1.0)
        assert (incorrect.correct, incorrect.score) == (False, 0.0)

        reset = engine.transition(state, "reset", {})
        assert engine.public_view(reset) == initial


def test_slice_contains_only_supported_program_machine_instructions():
    supported = {"assign", "array_assign", "print", "branch", "jump", "halt"}
    for lesson_id in TRACE_CASES:
        package = load_package(lesson_id)
        for activity in package.activities:
            if activity.id not in TRACE_CASES[lesson_id]:
                continue
            assert {instruction["op"] for instruction in activity.parameters["program"]} <= supported
            assert all(
                expression.get("kind") != "binary_op"
                for instruction in activity.parameters["program"]
                for expression in instruction.values()
                if isinstance(expression, dict)
            )


@pytest.mark.parametrize(
    ("score", "expected_output"),
    [
        (59, ["Needs practice"]),
        (60, ["C"]),
        (74, ["C"]),
        (75, ["B"]),
        (89, ["B"]),
        (90, ["A"]),
    ],
)
def test_python_conditionals_respect_each_grade_boundary(score, expected_output):
    package = load_package("python.conditionals.01")
    activity = next(activity for activity in package.activities if activity.id == "predict")
    program = activity.parameters["program"]
    program[0]["expression"]["value"] = score

    engine = get_simulation_engine("programming_state_v1")
    state = engine.initialize({"program": program}, seed=123)
    for _ in range(64):
        if engine.public_view(state)["status"] == "halted":
            break
        state = engine.transition(state, "step_forward", {})

    view = engine.public_view(state)
    assert view["status"] == "halted"
    assert view["output"] == expected_output
