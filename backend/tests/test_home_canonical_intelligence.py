from uuid import uuid4

import pytest

from app.routes.auth import get_user_state
from app.services import daily_planner, skill_assessment


@pytest.mark.asyncio
async def test_home_projects_assessed_domains_and_canonical_next_mission(monkeypatch):
    uid = str(uuid4())

    async def skills(user_id):
        assert user_id == uid
        return [
            {"skill_id": "a", "name": "Arrays", "domain": "dsa",
             "mastery_probability": 0.4, "status": "developing", "mastery_level": "beginner"},
            {"skill_id": "b", "name": "Variables", "domain": "coding",
             "mastery_probability": 0.95, "status": "insufficient_evidence", "mastery_level": "beginner"},
        ]

    async def plan(user_id, *, target_date):
        assert user_id == uid
        assert target_date is not None
        return {
            "next_action_id": "repair-1",
            "missions": [
                {"id": "other", "title": "Other", "to": "/practice", "estimated_minutes": 30},
                {"id": "repair-1", "title": "Repair arrays", "to": "/learn", "estimated_minutes": 12},
            ],
        }

    monkeypatch.setattr(skill_assessment, "get_user_skills", skills)
    monkeypatch.setattr(daily_planner, "get_daily_plan", plan)
    result = await get_user_state(user={"id": uid})

    assert result["readiness"] == 40.0
    assert result["categories"] == {"dsa": 40}
    assert result["weak_areas"] == [{"category": "dsa", "skill": "Arrays", "score": 40.0}]
    assert result["next_mission"] == {"label": "Repair arrays", "to": "/learn", "minutes": 12}


@pytest.mark.asyncio
async def test_home_does_not_invent_mastery_or_missions_on_empty_plan(monkeypatch):
    async def skills(user_id):
        return []

    async def plan(user_id, *, target_date):
        return {"next_action_id": None, "missions": []}

    monkeypatch.setattr(skill_assessment, "get_user_skills", skills)
    monkeypatch.setattr(daily_planner, "get_daily_plan", plan)
    result = await get_user_state(user={"id": str(uuid4())})

    assert result["readiness"] is None
    assert result["categories"] == {}
    assert result["next_mission"] is None
