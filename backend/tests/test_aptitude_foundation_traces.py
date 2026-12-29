"""Independent output checks for the authored aptitude teaching traces.

These are formative examples. They do not certify the private assessments or
authorize publishing the packages.
"""

from pathlib import Path

import pytest

from app.content.lesson_package import LessonPackage, notebook_beat_coverage, validate_lesson_package
from app.services.lesson_runtime import get_simulation_engine
from app.services.skill_taxonomy import all_canonical_ids


PACKAGES = Path(__file__).resolve().parents[1] / "app/content/lesson_packages"
TRACE_CASES = {
    "aptitude.averages.01": {"discover": [18]},
    "aptitude.averages.weighted.01": {"discover": [18]},
    "aptitude.calendars.01": {"discover": [4], "predict_shift": [5]},
    "aptitude.calendars.02": {"discover": [0, 2]},
    "aptitude.clocks.01": {"explore": [75]},
    "aptitude.clocks.02": {"discover": [65]},
    "aptitude.combinations.01": {"discover": [15]},
    "aptitude.combined_work.01": {"discover": [3]},
    "aptitude.compound_interest.01": {"discover": [210]},
    "aptitude.compound_interest.02": {"discover": [205]},
}


@pytest.mark.parametrize("lesson_id", sorted(TRACE_CASES))
def test_aptitude_traces_and_replay(lesson_id):
    package = LessonPackage.model_validate_json((PACKAGES / f"{lesson_id}.json").read_text())
    skills = set(all_canonical_ids())
    assert not validate_lesson_package(package, skill_ids=skills, prerequisite_skills=skills)
    assert all(beat["covered"] for beat in notebook_beat_coverage(package.activities))
    engine = get_simulation_engine("programming_state_v1")
    activities = {activity.id: activity for activity in package.activities}

    for activity_id, expected_output in TRACE_CASES[lesson_id].items():
        activity = activities[activity_id]
        assert activity.widget_id == "execution_stepper"
        assert not activity.scored
        state = engine.initialize(activity.parameters, seed=13)
        first = engine.transition(state, "step_forward", {})
        assert engine.public_view(first)["pc"] == 1
        rewind = engine.transition(first, "step_backward", {})
        assert engine.public_view(rewind) == engine.public_view(state)

        for _ in activity.parameters["program"]:
            state = engine.transition(state, "step_forward", {})
        assert engine.completion_condition(state)
        assert engine.public_view(state)["output"] == expected_output
        reset = engine.transition(state, "reset", {})
        assert engine.public_view(reset) == engine.public_view(engine.initialize(activity.parameters, seed=13))
