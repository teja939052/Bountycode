"""Fast launch regressions without assuming a live database."""
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
from pydantic import ValidationError
from app.routes import study


def preference_payload(**overrides):
    return {"revision": 0, "language": "python", "targets": [],
            "weekday_minutes": [120, 120, 120, 120, 120, 0, 0], **overrides}


def test_academic_preferences_round_trip():
    req = study.StudyPreferencesUpdate(**preference_payload(academic_year=2, experience_level="beginner"))
    saved = req.model_dump(mode="json", exclude={"revision"}, exclude_none=True)
    view = study._preferences_view(SimpleNamespace(onboarding={study.PREFERENCE_KEY: {**saved, "revision": 1}}))
    assert view["academic_year"] == 2
    assert view["experience_level"] == "beginner"
    assert view["weekday_minutes"] == [120, 120, 120, 120, 120, 0, 0]


@pytest.mark.parametrize("invalid", [{"academic_year": 0}, {"academic_year": 5}, {"experience_level": "advanced"}, {"academic_year": "2"}])
def test_invalid_academic_preferences_rejected(invalid):
    with pytest.raises(ValidationError):
        study.StudyPreferencesUpdate(**preference_payload(**invalid))


def test_legacy_preferences_do_not_erase_academic_fields():
    req = study.StudyPreferencesUpdate(**preference_payload())
    patch = req.model_dump(mode="json", exclude={"revision"}, exclude_none=True)
    assert "academic_year" not in patch
    assert "experience_level" not in patch


@pytest.mark.asyncio
async def test_week_calls_single_snapshot_planner(monkeypatch):
    async def fake(uid, start):
        assert uid == "student"
        return [{"date": (start+timedelta(days=i)).isoformat(), "missions": []} for i in range(7)]
    planner = AsyncMock(side_effect=fake)
    monkeypatch.setattr(study, "get_weekly_plan", planner)
    result = await study.get_study_week(user={"id": "student"})
    assert result["status"] == "forecast"
    first = date.fromisoformat(result["days"][0]["date"])
    assert [d["date"] for d in result["days"]] == [(first+timedelta(days=i)).isoformat() for i in range(7)]
    assert planner.await_count == 1


@pytest.mark.asyncio
async def test_today_and_week_share_indian_calendar(monkeypatch):
    planner = AsyncMock(side_effect=lambda uid, **kwargs: {"date": kwargs["target_date"].isoformat()})
    weekly = AsyncMock(side_effect=lambda uid, start: [{"date": start.isoformat()}])
    monkeypatch.setattr(study, "get_daily_plan", planner)
    monkeypatch.setattr(study, "get_weekly_plan", weekly)
    today = await study.get_study_today(user={"id": "student"}, budget_minutes=None)
    week = await study.get_study_week(user={"id": "student"})
    assert today["data"]["date"] == week["days"][0]["date"]


@pytest.mark.asyncio
async def test_actual_weekly_kernel_reuses_snapshot(monkeypatch):
    from app.services import daily_planner as dp
    from app.services.candidate_catalog import CatalogRecord
    rec = CatalogRecord("lesson_fixture", "fixture", "v1", "coding.variables", "coding",
                        "lesson", 15, "TRUSTED", "PUBLISHED", True, .9, .9, language="python")
    snapshot = {"preferences": {"language":"python","weekday_minutes":[30,30,30,30,30,0,0]},
                "skills": [], "signals": [], "legacy_target":None, "records":[rec],"question_titles":{}}
    loader = AsyncMock(return_value=snapshot)
    monkeypatch.setattr(dp.daily_planner,"load_snapshot",loader)
    monkeypatch.setattr(dp,"get_lesson_dict",lambda slug: {"title":"Variables"})
    result = await dp.get_weekly_plan("student",date(2026,12,7))
    assert loader.await_count == 1
    assert [d["scheduled_minutes"] for d in result] == [15,0,0,0,0,0,0]
    assert result[0]["next_action_id"] == rec.action_id
    assert result[0]["missions"][0]["to"] == "/lessons/fixture"
    assert [d["status"] for d in result] == [
        "ready", "awaiting_progress", "awaiting_progress", "awaiting_progress",
        "awaiting_progress", "rest_day", "rest_day",
    ]
    assert all(d["forecast_only"] is True for d in result[1:])
    assert all(d["accounted_minutes"] == 0 for d in result)
    assert all(d["next_action_id"] is None for d in result[1:])


@pytest.mark.asyncio
async def test_empty_catalog_is_not_learner_failure(monkeypatch):
    from app.services import daily_planner as dp
    snapshot = {"preferences":{}, "skills":[], "signals":[], "legacy_target":None,
                "records":[], "question_titles":{}}
    plan=await dp.daily_planner.generate_daily_plan("student",60,date(2026,12,7),snapshot=snapshot)
    result=dp.serialize_daily_plan(plan)
    assert result["status"]=="no_released_content"
    assert result["unallocated_minutes"]==60
    assert result["next_action_id"] is None
    snapshot["preferences"]["weekday_minutes"] = [30, 30, 30, 30, 30, 0, 0]
    monkeypatch.setattr(dp.daily_planner, "load_snapshot", AsyncMock(return_value=snapshot))
    week = await dp.get_weekly_plan("student", date(2026, 12, 7))
    assert [d["status"] for d in week] == ["no_released_content"] * 5 + ["rest_day"] * 2


@pytest.mark.asyncio
async def test_unknown_learner_never_forced_into_assessment():
    from app.services import daily_planner as dp
    from app.services.candidate_catalog import CatalogRecord
    rec=CatalogRecord("assessment_coding.variables","assessment:coding.variables","assessment-session-v1","coding.variables","coding",
                      "assessment",5,"TRUSTED","PUBLISHED",True,.9,.9)
    snapshot={"preferences":{},"skills":[],"signals":[],"legacy_target":None,"records":[rec],"question_titles":{}}
    result=dp.serialize_daily_plan(await dp.daily_planner.generate_daily_plan("student",60,date(2026,12,7),snapshot=snapshot))
    assert result["status"]=="no_eligible_activity"
    assert result["excluded_counts"]["independent_evidence_missing"]==1


def test_earliest_due_review_is_not_overwritten_by_later_row():
    from app.services.daily_planner import earliest_due_by_skill
    from datetime import datetime, timezone
    from uuid import UUID
    key = UUID("00000000-0000-0000-0000-000000000001")
    early = datetime(2026, 12, 1, tzinfo=timezone.utc)
    late = datetime(2026, 12, 20, tzinfo=timezone.utc)
    rows = [(key, early), (str(key), late), ("unknown", early)]
    assert earliest_due_by_skill(rows, {str(key): "coding.variables"}) == {"coding.variables": early}
    assert earliest_due_by_skill(reversed(rows), {str(key): "coding.variables"}) == {"coding.variables": early}


@pytest.mark.asyncio
async def test_reference_missions_do_not_fabricate_mastery(monkeypatch):
    from app.services import daily_planner as dp, curated_revision as cr
    from datetime import datetime, timezone
    item={"id":"curated-01:test","title":"Read an expression","domain":"coding",
          "topic":"variables","canonical_skill":"coding.variables","languages":[],
          "companies":[],"difficulty":"easy"}
    inventory={item["id"]:(item,{}, {})}
    monkeypatch.setattr(cr,"answer",lambda *args: {"explanation":"Example"})
    monkeypatch.setattr(cr,"revision_version",lambda *_:"v1")
    day=date(2026,12,14)
    snapshot={"preferences":{},"skills":[],"signals":[],"legacy_target":None,
              "records":[],"question_titles":{},"reference_inventory":inventory}
    result=dp.serialize_daily_plan(await dp.daily_planner.generate_daily_plan("student",10,day,snapshot=snapshot))
    assert result["status"]=="ready"
    assert result["missions"][0]["kind"]=="reference_review"
    assert result["scheduled_minutes"]==5 and result["accounted_minutes"]==0
    snapshot["reference_history"]=[("curated-revision:"+item["id"],"v1",datetime(2026,12,14,6,tzinfo=timezone.utc))]
    done=dp.serialize_daily_plan(await dp.daily_planner.generate_daily_plan("student",10,day,snapshot=snapshot))
    assert done["missions"][0]["status"]=="completed" and done["accounted_minutes"]==5
    assert done["next_action_id"] is None
    assert not dp.reference_fallback(inventory,set(),scope=set(),language="python",companies=set(),excluded=set(),remaining=10)
    assert not dp.reference_fallback(inventory,set(),scope=None,language="python",companies=set(),excluded={"reference:"+item["id"]},remaining=10)
async def test_evidence_uses_owned_canonical_records(monkeypatch):
    from uuid import uuid4
    from app.services import skill_assessment, skill_taxonomy, evidence_aggregate
    from app.repositories.learning import ReviewCardRepository
    uid = uuid4()
    repair = SimpleNamespace(id=uuid4(), title="Review loops", status="open", estimated_minutes=10)
    fetch = AsyncMock(return_value=[
        {"id": "database-id", "skill_id": "database-id", "name": "python.loops", "domain": "old"},
        {"name": "legacy-unmapped"},
    ])
    independent = AsyncMock(return_value=[
        SimpleNamespace(attempt_metadata={"server_graded": True, "trust_status": "TRUSTED"}, evidence_type="independent", encounter_id="e1", assessment_session_id="s1", attempt_number=1, question_id="q1", passed=True),
        SimpleNamespace(attempt_metadata={"server_graded": True, "trust_status": "TRUSTED"}, evidence_type="independent", encounter_id="e2", assessment_session_id="s2", attempt_number=1, question_id="q2", passed=False),
    ])
    due = AsyncMock(return_value=3)
    monkeypatch.setattr(skill_assessment, "get_user_skills", fetch)
    monkeypatch.setattr(skill_taxonomy, "is_canonical", lambda name: name == "python.loops")
    monkeypatch.setattr(evidence_aggregate, "independent_rows", independent)
    monkeypatch.setattr(ReviewCardRepository, "count_due", due)
    session = AsyncMock()
    session.execute.return_value = SimpleNamespace(all=lambda: [(repair, "python.loops")])
    context = AsyncMock()
    context.__aenter__.return_value = session
    monkeypatch.setattr(study, "get_session_factory", lambda: lambda: context)
    result = await study.get_study_evidence(user={"id": str(uid)})
    assert result["skills"] == [{"id":"database-id","skill_id":"python.loops","name":"python.loops","domain":"python"}]
    assert result["independent_attempts"] == 2
    assert result["reviews_due"] == 3
    assert result["completed_missions"] is None
    assert result["repairs"][0]["mission_id"] == str(repair.id)
    independent.assert_awaited_once_with(session, uid)
    due.assert_awaited_once_with(uid)


@pytest.mark.asyncio
async def test_legacy_learning_endpoints_require_auth_and_never_fake_success():
    from fastapi import FastAPI, HTTPException
    from httpx import ASGITransport, AsyncClient
    from app.routes import learning
    from app.middleware.auth import get_current_user

    app = FastAPI()
    app.include_router(learning.router)

    async def deny():
        raise HTTPException(status_code=401, detail="Not authenticated")

    app.dependency_overrides[get_current_user] = deny
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        path = "/api/v1/learning/path?user_id=owner&skill_id=coding.variables"
        assert (await client.post(path)).status_code == 401
        assert (await client.post("/api/v1/learning/activity", json={"score": 10})).status_code == 401

        async def owner():
            return {"id": "owner"}

        app.dependency_overrides[get_current_user] = owner
        assert (await client.post(path)).status_code == 503
        assert (await client.post("/api/v1/learning/path?user_id=other&skill_id=coding.variables")).status_code == 404
        result = await client.post("/api/v1/learning/activity", json={"score": 10})
        assert result.status_code == 503
        assert "recorded" not in result.json()
