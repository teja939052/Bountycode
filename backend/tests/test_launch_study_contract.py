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
async def test_week_calls_canonical_planner_for_seven_consecutive_dates(monkeypatch):
    async def fake(uid, **kwargs):
        assert uid == "student"
        return {"date": kwargs["target_date"].isoformat(), "missions": []}
    planner = AsyncMock(side_effect=fake)
    monkeypatch.setattr(study, "get_daily_plan", planner)
    result = await study.get_study_week(user={"id": "student"})
    assert result["status"] == "forecast"
    assert len(result["days"]) == 7
    first = date.fromisoformat(result["days"][0]["date"])
    assert [d["date"] for d in result["days"]] == [(first + timedelta(days=i)).isoformat() for i in range(7)]
    assert planner.await_count == 7


@pytest.mark.asyncio
async def test_today_and_week_share_indian_calendar(monkeypatch):
    planner = AsyncMock(side_effect=lambda uid, **kwargs: {"date": kwargs["target_date"].isoformat()})
    monkeypatch.setattr(study, "get_daily_plan", planner)
    today = await study.get_study_today(user={"id": "student"}, budget_minutes=None)
    week = await study.get_study_week(user={"id": "student"})
    assert today["data"]["date"] == week["days"][0]["date"]


@pytest.mark.asyncio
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
    independent = AsyncMock(return_value=[object(), object()])
    due = AsyncMock(return_value=3)
    monkeypatch.setattr(skill_assessment, "get_user_skills", fetch)
    monkeypatch.setattr(skill_taxonomy, "is_canonical", lambda name: name == "python.loops")
    monkeypatch.setattr(evidence_aggregate, "independent_rows", independent)
    monkeypatch.setattr(ReviewCardRepository, "count_due", due)
    session = AsyncMock()
    session.execute.side_effect = [SimpleNamespace(scalar_one=lambda: 4), SimpleNamespace(all=lambda: [(repair, "python.loops")])]
    context = AsyncMock()
    context.__aenter__.return_value = session
    monkeypatch.setattr(study, "get_session_factory", lambda: lambda: context)
    result = await study.get_study_evidence(user={"id": str(uid)})
    assert result["skills"] == [{"id":"database-id","skill_id":"python.loops","name":"python.loops","domain":"python"}]
    assert result["independent_attempts"] == 2
    assert result["reviews_due"] == 3
    assert result["completed_missions"] == 4
    assert result["repairs"][0]["mission_id"] == str(repair.id)
    independent.assert_awaited_once_with(session, uid)
    due.assert_awaited_once_with(uid)
