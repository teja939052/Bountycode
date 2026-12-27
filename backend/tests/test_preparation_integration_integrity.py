"""Regression checks for the preparation integration correction branch.

These are unit/contract tests, not a live PostgreSQL or browser test.
"""
from unittest.mock import AsyncMock
import pytest

from app.services import daily_planner as planner_module
from app.routes import study


def test_mastery_never_derived_from_bkt():
    planner = planner_module.DailyPlanner()
    assert planner._mastery_levels([
        {"skill_id": "coding.variables", "mastery_probability": .99, "mastery_level": "level_1"},
        {"skill_id": "coding.loops", "mastery_probability": .99, "mastery_level": "master"},
        {"skill_id": "coding.types", "mastery_probability": .10, "mastery_level": "level_3"},
    ]) == {"coding.variables": 1, "coding.loops": 0, "coding.types": 3}


def test_catalog_requires_explicit_release_and_deduplicates(monkeypatch):
    base = {"lesson_id": "test.lesson", "skill_id": "coding.variables",
            "version": "1", "est_minutes": 15}
    monkeypatch.setattr(planner_module, "LESSON_REGISTRY", {
        "draft": {**base, "trust_status": "HUMAN_REVIEWED", "serving_status": "PUBLISHED"},
        "unpublished": {**base, "trust_status": "TRUSTED", "serving_status": "UNPUBLISHED"},
        "released": {**base, "trust_status": "TRUSTED", "serving_status": "PUBLISHED"},
        "alias": {**base, "trust_status": "TRUSTED", "serving_status": "PUBLISHED"},
    })
    monkeypatch.setattr(planner_module, "is_servable", lambda _: True)
    records = planner_module.DailyPlanner()._build_catalog_records([], [], [])
    assert len(records) == 1
    assert records[0].content_id == "released"
    assert records[0].skill_id == "coding.variables"


@pytest.mark.asyncio
async def test_zero_budget_reaches_planner_without_learning_event(monkeypatch):
    plan = AsyncMock(return_value={"missions": [], "budget_minutes": 0})
    monkeypatch.setattr(study, "get_daily_plan", plan)
    response = await study.get_study_today(user={"id": "student"}, budget_minutes=0)
    assert response["data"]["budget_minutes"] == 0
    plan.assert_awaited_once_with("student", study_budget_minutes=0)


@pytest.mark.asyncio
async def test_invalid_budget_rejected_before_planning(monkeypatch):
    plan = AsyncMock()
    monkeypatch.setattr(study, "get_daily_plan", plan)
    with pytest.raises(study.HTTPException) as exc:
        await study.get_study_today(user={"id": "student"}, budget_minutes=721)
    assert exc.value.status_code == 422
    plan.assert_not_awaited()


def test_preference_payload_rejects_boolean_minutes():
    with pytest.raises(ValueError):
        study.StudyPreferencesUpdate(revision=0, language="python", targets=[],
                                     weekday_minutes=[True, 30, 30, 30, 30, 0, 0])


@pytest.mark.asyncio
async def test_readiness_does_not_invent_dimension_scores():
    from app.services.readiness_engine import calculate_target_readiness_for_company
    result = await calculate_target_readiness_for_company("student", "tcs_nqt")
    assert result["score"] is None
    assert result["status"] in {"insufficient_evidence", "blueprint_unverified"}


def test_program_machine_adapter_uses_real_kernel_and_preserves_legacy():
    from app.services.lesson_runtime import get_simulation_engine
    from app.services.program_machine import loop_program
    engine = get_simulation_engine("program_machine_v1")
    assert get_simulation_engine("programming_state_v1") is not engine
    state = engine.initialize({"program": loop_program(3)}, 1)
    for _ in range(100):
        if engine.completion_condition(state):
            break
        state = engine.transition(state, "step_forward", {})
    assert engine.completion_condition(state)
    assert engine.public_view(state)["output"] == [6]
    assert "history" not in engine.public_view(state)
    assert engine.evaluate_submission({}, {}).correct is None


@pytest.mark.parametrize("engine_id,parameters", [
    ("bfs_v1", {"graph": {"A": ["B"], "B": []}, "start": "A"}),
    ("round_robin_v1", {"processes": [["P1", 0, 3]], "quantum": 1}),
    ("join_v1", {"left": [{"id": 1}], "right": [{"id": 1}], "left_key": "id", "right_key": "id"}),
    ("percentage_v1", {"base": 100, "changes": [20, -20]}),
])
def test_domain_adapters_use_cursor_and_original_parameters(engine_id, parameters):
    from app.services.lesson_runtime import get_simulation_engine
    engine = get_simulation_engine(engine_id)
    state = engine.initialize(parameters, 1)
    assert engine.public_view(state)["cursor"] == 0
    if "step_forward" in engine.allowed_actions(state):
        state = engine.transition(state, "step_forward", {})
        assert engine.public_view(state)["cursor"] == 1
        state = engine.transition(state, "step_backward", {})
        assert engine.public_view(state)["cursor"] == 0
    assert engine.evaluate_submission({}, {}).correct is None
