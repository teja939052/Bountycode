"""Canonical traces for C++ STL learning packages.

The bounded machine teaches the logical operations, not the compiler's
iterator ABI, allocation strategy, or std::sort internal implementation.
"""
import json
from collections import Counter
from pathlib import Path

import pytest

from app.content.lesson_package import LessonPackage, validate_lesson_package
from app.services.lesson_runtime import ProgramMachineEngine, get_simulation_engine
from app.services.misconception_intelligence import MISCONCEPTIONS
from app.services.skill_taxonomy import all_canonical_ids


PACKAGES = Path(__file__).resolve().parents[1] / "app/content/lesson_packages"
CASES = {
    "cpp.stl.algorithms.find.01": [1, True, 4, False],
    "cpp.stl.transform.01": [[-3, 0, 2], [9, 0, 4]],
    "cpp.stl.vector.iterators.01": [8, -1, 8, 3],
    "cpp.stl.vector.02": [2, 3, 6],
    "cpp.stl.sort.01": [[-1, 2, 4, 4]],
    "cpp.vectors.01": [1, 2, 3, 4, [1, 4, 9, 16]],
}


def load(lesson):
    return LessonPackage.model_validate_json(
        (PACKAGES / f"{lesson}.json").read_text()
    )


def play(lesson):
    package = load(lesson)
    activity = next(a for a in package.activities if not a.scored)
    engine = get_simulation_engine("programming_state_v1")
    assert isinstance(engine, ProgramMachineEngine)
    state = engine.initialize(activity.parameters, 30)
    original = engine.public_view(state)
    frames = []
    for _ in range(200):
        before = engine.public_view(state)
        if before["status"] != "running":
            break
        after = engine.transition(state, "step_forward", {})
        view = engine.public_view(after)
        frames.append(view)
        rewind = engine.transition(after, "step_backward", {})
        assert engine.public_view(rewind) == before
        assert engine.public_view(engine.transition(rewind, "step_forward", {})) == view
        state = after
    else:
        pytest.fail(f"{lesson} did not halt within 200 steps")
    assert engine.completion_condition(state)
    final = engine.public_view(state)
    assert final["status"] == "halted"
    assert "step_forward" not in engine.allowed_actions(state)
    assert engine.public_view(engine.transition(state, "reset", {})) == original
    return final, frames


@pytest.mark.parametrize("lesson,expected", CASES.items())
def test_cpp_stl_authored_trace(lesson, expected):
    model = load(lesson)
    skills = set(all_canonical_ids())
    assert model.content_version >= 2
    assert not validate_lesson_package(model, skill_ids=skills, prerequisite_skills=skills)
    teaching = [a for a in model.activities if not a.scored]
    assert len(teaching) == 1
    a = teaching[0]
    assert a.widget_id == "execution_stepper"
    assert a.simulation_engine_id == "programming_state_v1"
    assert a.assessment_ref is None
    assert a.misconception_ids and set(a.misconception_ids) <= set(MISCONCEPTIONS)
    assert set(a.allowed_actions) == {"step_forward", "step_backward", "reset"}
    final, _ = play(lesson)
    # JSON equality distinguishes bool from int, including nested values.
    assert json.dumps(final["output"]) == json.dumps(expected)
    scored = [a for a in model.activities if a.scored]
    assert len(scored) == 1
    assert scored[0].widget_id == "code_sandbox"
    assert scored[0].assessment_ref == lesson + ".assess"


def test_find_returns_first_match_or_end_without_dereferencing_end():
    final, frames = play("cpp.stl.algorithms.find.01")
    assert final["output"] == [1, True, 4, False]
    # Match comparisons only run on valid positions; absent search reaches end
    # through a false bound test rather than reading beyond the sequence.
    comparison_frames = [
        f for f in frames
        if f["event"]["op"] == "branch" and f["event"]["pc"] in (4, 12)
    ]
    assert comparison_frames
    assert all(
        0 <= f["variables"]["i"] < len(f["variables"]["v"])
        for f in comparison_frames
    )


def test_transform_writes_separate_destination():
    final, frames = play("cpp.stl.transform.01")
    assert final["variables"]["input"] == [-3, 0, 2]
    assert final["variables"]["output"] == [9, 0, 4]
    assert len([f for f in frames if f["event"]["op"] == "array_assign"]) == 3


def test_teaching_sort_preserves_multiset_and_produces_order():
    final, frames = play("cpp.stl.sort.01")
    original = [4, -1, 4, 2]
    ordered = final["variables"]["v"]
    assert Counter(ordered) == Counter(original)
    assert ordered == sorted(original)
    assert any(f["event"]["op"] == "array_assign" for f in frames)


def test_vector_storage_and_logical_size_are_not_conflated():
    final, _ = play("cpp.stl.vector.02")
    storage = final["variables"]["storage"]
    logical_size = final["variables"]["size"]
    assert len(storage) == 4
    assert logical_size == 3
    assert storage[:logical_size] == [4, 9, 6]
