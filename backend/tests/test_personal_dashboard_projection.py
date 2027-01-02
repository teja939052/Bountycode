from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.models.gamification import GamificationProfile
from app.models.identity import User
from app.routes.personal_dashboard import get_personal_dashboard


class Result:
    def __init__(self, aggregate=None, rows=()):
        self.aggregate = aggregate
        self.rows = rows

    def one(self):
        return self.aggregate

    def all(self):
        return self.rows


@pytest.mark.asyncio
async def test_dashboard_reads_owner_profile_attempts_and_activity():
    user_id = uuid4()
    attempt_id = uuid4()
    now = datetime.now(timezone.utc)
    account = SimpleNamespace(name="Learner", email="learner@example.test", plan="free")
    profile = SimpleNamespace(xp=240, level=3, streak=4, badges=["first_attempt", "streak_3"])
    returned = {User: account, GamificationProfile: profile}

    class Session:
        def __init__(self):
            self.query = 0

        async def get(self, model, key):
            assert key == user_id
            return returned[model]

        async def execute(self, statement):
            self.query += 1
            if self.query == 1:
                return Result(aggregate=(3, 1))
            return Result(rows=[(attempt_id, "q-1", "practice", 8, True, now)])

    result = await get_personal_dashboard({"id": str(user_id)}, Session())

    assert result["total_xp"] == 240
    assert result["current_level"] == 3
    assert result["current_streak"] == 4
    assert result["total_badges"] == 2
    assert result["total_submissions"] == 3
    assert result["total_solved"] == 1
    assert result["acceptance_rate"] == pytest.approx(33.3)
    assert result["recent_activity"][0]["question_id"] == "q-1"
    assert result["recent_activity"][0]["is_correct"] is True


@pytest.mark.asyncio
async def test_dashboard_does_not_invent_gamification_or_acceptance_when_empty():
    user_id = uuid4()
    account = SimpleNamespace(name="Learner", email="learner@example.test", plan="free")

    class Session:
        async def get(self, model, key):
            assert key == user_id
            return account if model is User else None

        async def execute(self, statement):
            return Result(aggregate=(0, 0), rows=[])

    result = await get_personal_dashboard({"id": str(user_id)}, Session())

    assert result["total_xp"] is None
    assert result["current_level"] is None
    assert result["current_streak"] is None
    assert result["total_badges"] is None
    assert result["total_submissions"] == 0
    assert result["total_solved"] == 0
    assert result["acceptance_rate"] is None
    assert result["recent_activity"] == []
    assert result["gamification_status"] == "not_initialized"
