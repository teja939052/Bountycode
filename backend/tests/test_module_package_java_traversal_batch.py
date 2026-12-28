"""Canonical teaching-machine evidence for Java arrays and traversal.

These activities model a bounded subset of Java concepts, not the Java VM,
ArrayList allocation, or the independent compiler assessment itself.
"""
from pathlib import Path

import pytest

from app.content.lesson_package import LessonPackage, validate_lesson_package
from app.services.lesson_runtime import ProgramMachineEngine, get_simulation_engine
from app.services.misconception_intelligence import MISCONCEPTIONS
from app.services.skill_taxonomy import all_canonical_ids


PACKAGES = Path(__file__).resolve().parents[1] / "app/content/lesson_packages"
CASES = {
    "java.arrays.01": {"discover": [9, 4, 15], "predict": [42]},
    "java.arrays.declaration.01": {
        "discover": [0, 8, 0],
        "predict": [3, 9],
    },
    "java.arrays.multidimensional.01": {
        "discover": [10, 20, 30, 40, 50],
    },
    "java.collections.iterator.01": {
        "discover": [8, 3, 12, False],
    },
    "java.collections.arraylist.01": {
        "discover": [25, 30, 3],
        "predict": [6, 19, 1],
    },
}


def load(lesson):
    return LessonPackage.model_validate_json(
        (PACKAGES / f"{lesson}.json").read_text()
    )


def execute(engine, activity):
    state = engine.initialize(activity.parameters, 18)
    initial = engine.public_view(state)
    events = []
    for _ in range(100):
        before = engine.public_view(state)
        if before["status"] != "running":
            break
        after = engine.transition(state, "step_forward", {})
        view = engine.public_view(after)
        events.append(view)
        rewound = engine.transition(after, "step_backward", {})
        assert engine.public_view(rewound) == before
        assert engine.public_view(engine.transition(rewound, "step_forward", {})) == view
        state = after
    else:
        pytest.fail(f"trace exceeded 100 steps: {activity.id}")
    assert engine.completion_condition(state)
    assert engine.public_view(state)["status"] == "halted"
    assert "step_forward" not in engine.allowed_actions(state)
    assert engine.public_view(engine.transition(state, "reset", {})) == initial
    return engine.public_view(state), events


@pytest.mark.parametrize("lesson,expected", CASES.items())
def test_java_traversal_package(lesson, expected):
    model = load(lesson)
    assert model.content_version > 1
    skills = set(all_canonical_ids())
    assert not validate_lesson_package(model, skill_ids=skills, prerequisite_skills=skills)
    engine = get_simulation_engine("programming_state_v1")
    assert isinstance(engine, ProgramMachineEngine)
    acts = {a.id: a for a in model.activities if not a.scored}
    assert set(acts) == set(expected)
    for id, output in expected.items():
        a = acts[id]
        assert a.widget_id == "execution_stepper"
        assert a.simulation_engine_id == engine.engine_id
        assert a.assessment_ref is None
        assert a.misconception_ids and set(a.misconception_ids) <= set(MISCONCEPTIONS)
        assert set(a.allowed_actions) == {"step_forward", "step_backward", "reset"}
        view, _ = execute(engine, a)
        assert view["output"] == output
        assert [type(x) for x in view["output"]] == [type(x) for x in output]
    if len(acts) == 2:
        assert acts["discover"].parameters != acts["predict"].parameters
    scored = [a for a in model.activities if a.scored]
    assert len(scored) == 1
    assert scored[0].widget_id == "code_sandbox"
    assert scored[0].assessment_ref == lesson + (
        ".assess" if lesson in {
            "java.arrays.multidimensional.01",
            "java.collections.iterator.01",
        } else ".construct.assess"
    )


def test_ragged_rows_reset_inner_counter_and_visit_actual_lengths():
    engine = get_simulation_engine("programming_state_v1")
    model = load("java.arrays.multidimensional.01")
    _, events = execute(engine, model.activities[0])
    # Each print is associated with its actual outer and inner position.
    assert [
        (e["variables"]["row"], e["variables"]["col"])
        for e in events
        if e["event"]["op"] == "print"
    ] == [(0, 0), (0, 1), (1, 0), (1, 1), (1, 2)]


def test_iterator_condition_checks_do_not_advance_cursor():
    engine = get_simulation_engine("programming_state_v1")
    model = load("java.collections.iterator.01")
    final, events = execute(engine, model.activities[0])
    assert [
        (e["variables"]["cursor"], e["event"]["condition"])
        for e in events
        if e["event"]["op"] == "branch"
    ] == [(0, True), (1, True), (2, True), (3, False)]
    assert final["variables"]["cursor"] == 3
    assert final["variables"]["has_next"] is False
