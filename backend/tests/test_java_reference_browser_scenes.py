"""The Java reference labs run authored source and never invent trace state."""

from pathlib import Path

import pytest

from app.content.lesson_package import LessonPackage, validate_lesson_package
from app.services.skill_taxonomy import all_canonical_ids


ROOT = Path(__file__).resolve().parents[1] / "app/content/lesson_packages"
LESSONS = (
    "java.boilerplate.01",
    "java.user-input.01",
    "java.type_casting.01",
    "java.control_flow.01",
    "java.loops.01",
)


@pytest.mark.parametrize("lesson_id", LESSONS)
def test_reference_scenes_offer_real_source_run_without_fake_trace(lesson_id):
    package = LessonPackage.model_validate_json((ROOT / f"{lesson_id}.json").read_text(encoding="utf-8"))
    skills = set(all_canonical_ids())
    assert not validate_lesson_package(package, skill_ids=skills, prerequisite_skills=skills)
    scenes = {activity.id: activity for activity in package.activities}

    for scene_id in ("discover", "debug"):
        scene = scenes[scene_id]
        assert scene.widget_id == "code_sandbox"
        assert scene.simulation_engine_id is None
        assert not scene.scored and scene.assessment_ref is None
        assert scene.allowed_actions == ["continue"]
        assert scene.parameters["language"] == "java"
        assert "public class Main" in scene.parameters["starter_code"]
        assert "static void main" in scenes["discover"].parameters["starter_code"]
        assert scene.parameters["description"]

    assert scenes["discover"].parameters["starter_code"] != scenes["debug"].parameters["starter_code"]


def test_input_and_control_flow_debug_cases_have_actual_counterexamples():
    input_package = LessonPackage.model_validate_json((ROOT / "java.user-input.01.json").read_text(encoding="utf-8"))
    scenes = {activity.id: activity for activity in input_package.activities}
    assert scenes["discover"].parameters["stdin"] == "Asha\n"
    assert scenes["debug"].parameters["stdin"] == "21\nMira\n"
    assert "nextInt()" in scenes["debug"].parameters["starter_code"]
    assert "nextLine()" in scenes["debug"].parameters["starter_code"]

    flow_package = LessonPackage.model_validate_json((ROOT / "java.control_flow.01.json").read_text(encoding="utf-8"))
    flow = {activity.id: activity for activity in flow_package.activities}
    assert "int n = 0" in flow["debug"].parameters["starter_code"]
    assert "if (n >= 0)" in flow["debug"].parameters["starter_code"]
