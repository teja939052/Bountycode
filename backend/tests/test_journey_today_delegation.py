from uuid import uuid4

import pytest

from app.routes import journey, study


@pytest.mark.asyncio
async def test_journey_today_delegates_with_an_unset_budget(monkeypatch):
    user = {"id": str(uuid4())}
    calls = []

    async def get_study_today(*, user, budget_minutes):
        calls.append((user, budget_minutes))
        return {"success": True, "data": {"status": "rest_day", "next_action_id": None}}

    monkeypatch.setattr(study, "get_study_today", get_study_today)

    result = await journey.get_journey_today(user=user)

    assert calls == [(user, None)]
    assert result["data"]["status"] == "rest_day"
    assert result["data"]["next_action_id"] is None
