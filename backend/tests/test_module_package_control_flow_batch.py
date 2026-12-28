"""Executable teaching examples from the C/Python control-flow curriculum.

This validates public formative state, not compiler-language semantics,
independent assessment correctness, browser persistence, or publication.
"""
from pathlib import Path

import pytest

from app.content.lesson_package import LessonPackage, validate_lesson_package
from app.services.lesson_runtime import ProgramMachineEngine, get_simulation_engine
from app.services.misconception_intelligence import MISCONCEPTIONS
from app.services.skill_taxonomy import all_canonical_ids


PACKAGES = Path(__file__).resolve().parents[1] / "app/content/lesson_packages"

# Independent oracle: activity ID -> exact typed outputs, not values obtained
# from authored answers or a separate mock engine.
CASE_OUTPUTS = {
    "c.conditionals.if_else.01": {"discover": ["even"], "predict": ["odd"]},
    "c.conditionals.switch.01": {"discover": ["save"], "predict": ["unknown"]},
    "c.loops.do_while.01": {"discover": [3], "predict": [3, 2, 1]},
    "c.loops.while.01": {"discover": [3, 2, 1], "predict": []},
    "python.conditionals.if_elif_else.01": {
        "discover": ["pass"],
        "predict": ["excellent"],
    },
    "python.conditionals.if_else.01": {
        "discover": ["negative", "nonnegative"],
    },
    "python.loops.break_continue.01": {"discover": [1, 3]},
    "python.loops.for.01": {"discover": [-2, 0, 9]},
    "python.loops.for_range.01": {"discover": [2, 4, 6], "predict": [5, 3, 1]},
    "python.loops.while.01": {"discover": [6], "debug": [0, 0, 0]},
    "python.loops.while_condition.01": {"discover": [1], "predict": [0]},
}

ASSESSMENT_SUFFIXES = {
    "python.conditionals.if_else.01": ".assess",
    "python.loops.break_continue.01": ".assess",
    "python.loops.for.01": ".assess",
    "python.loops.while.01": ".assess",
}


def package(lesson):
    return LessonPackage.model_validate_json(
        (PACKAGES / f"{lesson}.json").read_text()
    )


def run_trace(engine, activity):
    state = engine.initialize(activity.parameters, seed=17)
    initial = engine.public_view(state)
    assert initial["status"] == "running"
    assert initial["output"] == []
    assert "step_forward" in engine.allowed_actions(state)
    event_kinds = set()
    for _ in range(128):
        view = engine.public_view(state)
        if view["status"] != "running":
            break
        assert "step_forward" in engine.allowed_actions(state)
        next_state = engine.transition(state, "step_forward", {})
        next_view = engine.public_view(next_state)
        event_kinds.add(next_view["event"]["op"])
        # The persisted history supports exact reverse and forward replay.
        prev = engine.transition(next_state, "step_backward", {})
        assert engine.public_view(prev) == view
        replay = engine.transition(prev, "step_forward", {})
        assert engine.public_view(replay) == next_view
        state = next_state
    else:
        pytest.fail(f"trace did not halt within 128 steps: {activity.id}")
    assert engine.completion_condition(state)
    assert "branch" in event_kinds
    final = engine.public_view(state)
    assert final["status"] == "halted"
    assert "step_forward" not in engine.allowed_actions(state)
    assert engine.public_view(engine.transition(state, "reset", {})) == initial
    return final


@pytest.mark.parametrize("lesson,expected", CASE_OUTPUTS.items())
def test_control_flow_teaching_contract(lesson, expected):
    model = package(lesson)
    skills = set(all_canonical_ids())
    assert not validate_lesson_package(
        model, skill_ids=skills, prerequisite_skills=skills
    )
    assert model.content_version >= 2
    engine = get_simulation_engine("programming_state_v1")
    assert isinstance(engine, ProgramMachineEngine)
    activities = {a.id: a for a in model.activities}
    assert {a.id for a in model.activities if not a.scored} == set(expected)
    for id, output in expected.items():
        activity = activities[id]
        assert not activity.scored
        assert activity.assessment_ref is None
        assert activity.widget_id == "execution_stepper"
        assert activity.simulation_engine_id == engine.engine_id
        assert set(activity.allowed_actions) == {
            "step_forward",
            "step_backward",
            "reset",
        }
        assert activity.misconception_ids
        assert set(activity.misconception_ids) <= set(MISCONCEPTIONS)
        view = run_trace(engine, activity)
        assert view["output"] == output
        assert [type(x) for x in view["output"]] == [type(x) for x in output]
        if lesson == "python.loops.while.01" and id == "debug":
            assert view["variables"]["i"] == 0
            assert view["variables"]["observed_checks"] == 3
    if len(expected) > 1:
        assert len({tuple(output) for output in expected.values()}) == len(expected)
        activities_for_case = [activities[id] for id in expected]
        assert activities_for_case[0].parameters != activities_for_case[1].parameters

    # No score-bearing existing activity replaced by a formative trace.
    scored = [a for a in model.activities if a.scored]
    assert len(scored) == 1
    assert scored[0].widget_id == "code_sandbox"
    assert scored[0].assessment_ref == lesson + ASSESSMENT_SUFFIXES.get(
        lesson, ".construct.assess"
    )


def test_do_while_prints_before_first_condition_while_skips_body():
    engine = get_simulation_engine("programming_state_v1")
    do = package("c.loops.do_while.01").activities[0]
    state = engine.initialize(do.parameters, seed=20)
    state = engine.transition(state, "step_forward", {})
    state = engine.transition(state, "step_forward", {})
    view = engine.public_view(state)
    assert view["event"]["op"] == "print"
    assert view["output"] == [3]
    while_ = package("c.loops.while.01").activities[1]
    state = engine.initialize(while_.parameters, seed=20)
    state = engine.transition(state, "step_forward", {})
    state = engine.transition(state, "step_forward", {})
    view = engine.public_view(state)
    assert view["event"]["op"] == "branch"
    assert view["event"]["condition"] is False
    assert view["output"] == []
