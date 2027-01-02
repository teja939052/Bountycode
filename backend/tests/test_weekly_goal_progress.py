from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from app.routes import progress


class Result:
    def __init__(self, rows):
        self._rows = rows

    def all(self):
        return self._rows


@pytest.mark.asyncio
async def test_weekly_goal_projects_saved_schedule_and_distinct_persisted_days(monkeypatch):
    today = datetime(2027, 1, 2, 12, tzinfo=ZoneInfo("Asia/Kolkata")).date()
    class FixedDateTime:
        @staticmethod
        def now(tz=None):
            return datetime(2027, 1, 2, 12, tzinfo=tz or timezone.utc)
    monkeypatch.setattr(progress, "datetime", FixedDateTime)
    user_id = uuid4()
    account = SimpleNamespace(onboarding={
        "preparation_preferences_v1": {"weekday_minutes": [20, 0, 40, 0, 20, 0, 0]}
    })
    session = SimpleNamespace(
        get=AsyncMock(return_value=account),
        execute=AsyncMock(return_value=Result([(today,), (today,), (today - timedelta(days=1),)])),
    )

    result = await progress.get_weekly_goal({"id": str(user_id)}, session)

    assert result["weekly_goal_minutes"] == 80
    assert result["planned_study_days"] == 3
    assert result["active_days"] == 2
    assert result["percentage"] == pytest.approx(66.7)
    assert result["goal_met"] is False
    assert result["completed_minutes"] is None
    assert result["goal_source"] == "saved_preferences"


@pytest.mark.asyncio
async def test_weekly_goal_uses_documented_default_when_preferences_are_missing(monkeypatch):
    class FixedDateTime:
        @staticmethod
        def now(tz=None):
            return datetime(2027, 1, 2, 12, tzinfo=tz or timezone.utc)
    monkeypatch.setattr(progress, "datetime", FixedDateTime)
    user_id = uuid4()
    account = SimpleNamespace(onboarding={})
    session = SimpleNamespace(
        get=AsyncMock(return_value=account),
        execute=AsyncMock(return_value=Result([])),
    )

    result = await get_weekly_goal({"id": str(user_id)}, session)

    assert result["weekly_goal_minutes"] == 150
    assert result["planned_study_days"] == 5
    assert result["active_days"] == 0
    assert result["goal_source"] == "default_schedule"
