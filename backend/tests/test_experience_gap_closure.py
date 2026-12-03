"""Regression checks for release boundaries and canonical planner accounting.

The pure catalog checks run without PostgreSQL. Planner tests import the real
service and therefore also detect broken module imports.
"""
import asyncio
from datetime import date
from types import SimpleNamespace
import pytest

from app.services.released_question_catalog import released_questions, public_question

def question(**overrides):
    return {"id": "q1", "version": "1", "trust_status": "TRUSTED",
            "serving_status": "PUBLISHED", "question": "What is 2+2?",
            "options": [{"id": "a", "text": "4", "is_correct": True}],
            "correct_answer": "4", "test_cases": [{"expected": 4}],
            "solution": {"answer": "4"}, **overrides}

@pytest.mark.parametrize("override", [
    {"trust_status": "HUMAN_REVIEWED"}, {"trust_status": "UNVERIFIED"},
    {"serving_status": "UNPUBLISHED"}, {"serving_status": "REVOKED"},
    {"version": None}, {"id": None},
])
def test_release_requires_both_states_and_version(override):
    assert released_questions([question(**override)]) == []

def test_duplicate_identity_is_not_servable():
    assert released_questions([question(), question(version="2")]) == []

def test_student_question_has_no_answer_or_hidden_test():
    row = public_question(released_questions([question()])[0])
    assert row["options"] == [{"id": "a", "text": "4"}]
    assert "correct_answer" not in row and "test_cases" not in row and "solution" not in row

def test_mastery_is_not_bkt():
    from app.services.daily_planner import DailyPlanner
    rows = [{"skill_id": "uuid", "name": "coding.variables", "mastery_level": "level_1",
             "mastery_probability": .99, "status": "mastered"},
            {"skill_id": "unknown", "mastery_probability": .99, "status": "mastered"}]
    levels = DailyPlanner()._mastery_levels(rows)
    assert levels["uuid"] == levels["coding.variables"] == 1
    assert levels["unknown"] == 0

def test_registry_presence_does_not_promote_lesson(monkeypatch):
    from app.services import daily_planner as module
    monkeypatch.setattr(module, "LESSON_REGISTRY", {
        "draft": {"canonical_skill": "coding.variables", "version": "1",
                  "estimated_minutes": 15, "review_state": "human_reviewed"}
    })
    assert module.DailyPlanner()._build_catalog_records([]) == []

def test_budget_accounting_is_not_double_counted(monkeypatch):
    from app.services import daily_planner as module
    async def plan(*args):
        return module.DailyPlan(user_id="u", date="2026-12-03",
            total_estimated_minutes=30, tasks=[], study_budget_minutes=60,
            balance_applied={}, accounted_minutes=10, unallocated_minutes=20,
            over_budget_minutes=0)
    monkeypatch.setattr(module.daily_planner, "generate_daily_plan", plan)
    result = asyncio.run(module.get_daily_plan("u"))
    assert result["accounted_minutes"] == 10
    assert result["scheduled_minutes"] == 30
    assert result["unallocated_minutes"] == 20
    assert result["plan_status"] == "proposal"

def test_nested_lesson_private_fields_are_removed():
    from app.services.lesson_service import sanitize_lesson
    result = asyncio.run(sanitize_lesson({
        "deterministic_answer_key": {"x": 1},
        "interactive_practice": [{"prompt": "Predict", "correct_index": 0,
                                  "options": [{"text": "one", "is_correct": True}]}],
    }))
    assert "deterministic_answer_key" not in result
    assert result["interactive_practice"] == [{"prompt": "Predict", "options": [{"text": "one"}]}]
