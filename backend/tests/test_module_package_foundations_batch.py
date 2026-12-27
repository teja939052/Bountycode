"""Regression checks for foundation-package contract repairs.

These checks prove authored dependency mapping and deterministic teaching traces.
They intentionally do not establish independent assessment validity, browser
integration, human review, or permission to publish.
"""
import json
from pathlib import Path

import pytest

from app.content.lesson_package import LessonPackage, validate_lesson_package
from app.services.misconception_intelligence import MISCONCEPTIONS
from app.services.lesson_runtime import get_simulation_engine, ProgramMachineEngine
# Import legacy registrations too: they must not replace the canonical engine.
from app.services import simulation_engines  # noqa: F401
from app.services.skill_taxonomy import all_canonical_ids


PACKAGES = Path(__file__).resolve().parents[1] / "app/content/lesson_packages"

# Independent test oracle: known observable outputs, not values copied from
# public/private content fields.
TRACE_CASES = {
    "coding.variables.intro.01": ([10, 18], [9, 5]),
    "python.variables.reassignment.01": ([5, 10], [12, 7]),
    "python.variables.01": ([10, "hello"], ["ready", 42]),
    "c.variables.01": ([25, 26], [80, 99]),
    "computational_thinking.variables_and_state.01": ([0, 10], [12]),
    "computational_thinking.state_trace_assignment.01": ([8, 3], [13, 4]),
    "computational_thinking.state_trace_swap.01": ([20, 10], [13, 13]),
}


def load_package(lesson_id):
    return LessonPackage.model_validate_json((PACKAGES / f"{lesson_id}.json").read_text())


@pytest.mark.parametrize("lesson_id", sorted(TRACE_CASES))
def test_authored_foundation_traces_execute_end_to_end(lesson_id):
    package = load_package(lesson_id)
    skills = set(all_canonical_ids())
    assert not validate_lesson_package(package, skill_ids=skills, prerequisite_skills=skills)
    engine = get_simulation_engine("programming_state_v1")
    assert isinstance(engine, ProgramMachineEngine)
    activities = {activity.id: activity for activity in package.activities}
    assert activities["discover"].parameters != activities["predict"].parameters

    for activity_id, output in zip(("discover", "predict"), TRACE_CASES[lesson_id]):
        activity = activities[activity_id]
        assert activity.widget_id == "execution_stepper"
        assert activity.simulation_engine_id == engine.engine_id
        assert activity.scored is False
        assert activity.assessment_ref is None
        assert "predict_variable" not in activity.allowed_actions
        assert set(activity.misconception_ids) <= set(MISCONCEPTIONS)
        assert activity.misconception_ids

        program = activity.parameters["program"]
        state = engine.initialize(activity.parameters, seed=88)
        assert set(engine.allowed_actions(state)) <= set(activity.allowed_actions)
        assert engine.public_view(state)["variables"] == {}

        # Replay backwards before completion, and validate state continuity.
        first = engine.transition(state, "step_forward", {})
        assert engine.public_view(first)["pc"] == 1
        rewind = engine.transition(first, "step_backward", {})
        assert engine.public_view(rewind) == engine.public_view(state)
        for _ in program:
            assert "step_forward" in engine.allowed_actions(state)
            state = engine.transition(state, "step_forward", {})
        view = engine.public_view(state)
        assert view["status"] == "halted"
        assert view["pc"] == len(program)
        assert engine.completion_condition(state)
        assert view["output"] == output
        assert None not in view["variables"].values()

        reset = engine.transition(state, "reset", {})
        assert engine.public_view(reset) == engine.public_view(
            engine.initialize(activity.parameters, seed=91)
        )


def test_mapped_prerequisite_packages_preserve_lesson_identity():
    skills = set(all_canonical_ids())
    count = 0
    for path in sorted(PACKAGES.glob("*.json")):
        # Check provenance marker at the raw content boundary, since legacy
        # packages still contain intentionally unapproved schema violations.
        raw = json.loads(path.read_text())
        lesson_refs = raw.get("personalization_metadata", {}).get(
            "authored_prerequisite_lesson_ids", []
        )
        if not lesson_refs:
            continue
        count += 1
        package = LessonPackage.model_validate(raw)
        assert package.content_version > 1
        assert package.skill_id not in package.prerequisites
        assert len(package.prerequisites) == len(set(package.prerequisites))
        assert not validate_lesson_package(
            package, skill_ids=skills, prerequisite_skills=skills
        )
        for lesson_ref in lesson_refs:
            dependency = load_package(lesson_ref)
            assert dependency.skill_id == package.skill_id or (
                dependency.skill_id in package.prerequisites
            )
    assert count >= 120


def test_swap_independent_activity_is_not_replaced_by_formative_trace():
    package = load_package("computational_thinking.state_trace_swap.01")
    apply = next(activity for activity in package.activities if activity.id == "apply")
    assert apply.scored
    assert apply.assessment_ref == "computational_thinking.state_trace_swap.01.assess"
    assert apply.hints == []
    assert apply.parameters == {}


def test_exact_skill_repairs_are_versioned_and_preserve_authored_id():
    skills = set(all_canonical_ids())
    count = 0
    for path in sorted(PACKAGES.glob("*.json")):
        raw = json.loads(path.read_text())
        metadata = raw.get("personalization_metadata", {})
        original = metadata.get("authored_skill_id")
        if original is None:
            continue
        count += 1
        package = LessonPackage.model_validate(raw)
        assert original not in skills
        assert package.skill_id in skills
        assert metadata["canonical_skill"] == package.skill_id
        assert package.content_version > 1
        assert not validate_lesson_package(
            package, skill_ids=skills, prerequisite_skills=skills
        )
    assert count >= 52

    # Pin the concept-specific edges most prone to broad subject aliases.
    assert load_package("dsa.arrays.two_sum.01").skill_id == "dsa.two_pointers"
    assert load_package("python.comprehensions.01").skill_id == "python.list_comprehensions"
    assert load_package("sql.aggregation.01").skill_id == "sql.group_by_aggregation"
    assert load_package("c.pointers.arithmetic.01").skill_id == "c.pointers"
    assert load_package("java.exceptions.01").skill_id == "java.exception_handling_java"
