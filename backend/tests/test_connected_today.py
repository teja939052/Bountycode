"""Read-only planner integration: owned reservation and actual due obligations."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
from types import SimpleNamespace
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest

from app.services.daily_planner import daily_planner, serialize_daily_plan, review_obligations
from app.services.candidate_catalog import CatalogRecord

NOW = datetime(2026, 12, 31, 6, tzinfo=timezone.utc)
DAY = NOW.astimezone(ZoneInfo("Asia/Kolkata")).date()
SKILL = "coding.variables"
SESSION = UUID("00000000-0000-0000-0000-000000000001")


def snapshot(kind="ordinary"):
    row = SimpleNamespace(id=SESSION, state="independent_assessment", completed=False,
                          simulation_states={"skill_id": SKILL, "private_family": "never-serialize"},
                          content_version="source-v1", created_at=NOW)
    check = CatalogRecord("assessment_"+SKILL, "assessment:"+SKILL, "assessment-session-v1",
                          SKILL, "coding", "assessment", 5, "TRUSTED", "PUBLISHED", True, .9, .8)
    return {"preferences": {"revision": 9, "weekday_minutes": [30]*7}, "skills": [],
            "signals": [], "legacy_target": None, "records": [check], "question_titles": {},
            "assessment_history": [row], "assessment_catalog": [{"skill_id": SKILL,
                "available": 1, "next_kind": kind, "active_session_id": str(SESSION)}], "due_by_skill": {SKILL: NOW-timedelta(days=2)},
            "as_of": NOW}


@pytest.mark.asyncio
async def test_resume_precedes_new_work_and_does_not_award_evidence():
    result = serialize_daily_plan(await daily_planner.generate_daily_plan(
        "student", 10, DAY, snapshot=snapshot()))
    fixture = json.loads(Path(__file__).with_name("fixtures_connected_today.json").read_text())
    assert {key: result[key] for key in fixture} == fixture
    assert result["next_action_id"] == f"resume:{SESSION}"
    assert result["resume"] == {"session_id": str(SESSION), "skill_id": SKILL,
                                "version": "source-v1", "kind": "independent_assessment"}
    assert result["missions"][0]["session_id"] == str(SESSION)
    assert result["scheduled_minutes"] == 5
    assert result["accounted_minutes"] == 0
    assert result["preference_revision"] == 9
    assert "never-serialize" not in str(result)
    assert result["review_obligations"][0]["status"] == "retrieval_unavailable"
    assert result["review_obligations"][0]["overdue"]


@pytest.mark.asyncio
async def test_resume_is_available_but_not_scheduled_when_no_time():
    result = serialize_daily_plan(await daily_planner.generate_daily_plan(
        "student", 0, DAY, snapshot=snapshot()))
    assert result["status"] == "rest_day"
    assert result["resume"]["session_id"] == str(SESSION)
    assert result["next_action_id"] is None
    assert result["scheduled_minutes"] == 0


@pytest.mark.asyncio
async def test_withdrawn_reservation_does_not_appear_and_forecast_does_not_reserve():
    snap = snapshot()
    forecast = serialize_daily_plan(await daily_planner.generate_daily_plan(
        "student", 30, DAY+timedelta(days=1), snapshot=snap))
    assert forecast["resume"] is None
    snap["assessment_catalog"] = []
    snap["records"] = []
    result = serialize_daily_plan(await daily_planner.generate_daily_plan(
        "student", 30, DAY, snapshot=snap))
    assert result["resume"] is None
    assert result["next_action_id"] is None


def test_due_timestamp_distinguishes_later_today_and_actual_eligible_retrieval():
    due = {"coding.variables": NOW-timedelta(days=1), "coding.loops": NOW+timedelta(hours=1)}
    checks = [{"skill_id": s, "available": 1, "next_kind": "retention"} for s in due]
    result = review_obligations(due, checks, DAY, now=NOW)
    assert [(r["skill_id"], r["status"], r["overdue"]) for r in result] == [
        ("coding.variables", "retrieval_available", True), ("coding.loops", "scheduled_later", False)]
