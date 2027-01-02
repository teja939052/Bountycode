from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.routes import progress
from app.models.gamification import StreakRecord


@pytest.mark.asyncio
async def test_heatmap_projects_persisted_learning_attempt_days():
    user_id = uuid4()
    now = datetime.now(timezone.utc)
    class Session:
        async def execute(self, statement):
            return SimpleNamespace(all=lambda: [(now,), (now,), (now - timedelta(days=2),)])

    result = await progress.get_heatmap(user={"id": str(user_id)}, session=Session())
    assert result["active_days"] == 2
    assert result["total_activities"] == 3
    assert result["heatmap"] == [
        {"date": (now - timedelta(days=2)).date().isoformat(), "count": 1, "total": 1},
        {"date": now.date().isoformat(), "count": 2, "total": 2},
    ]


@pytest.mark.asyncio
async def test_streak_reads_persisted_record_and_expires_stale_current_streak():
    user_id = uuid4()
    record = SimpleNamespace(current_streak=5, longest_streak=9,
                             last_practice_date=(datetime.now(timezone.utc).date() - timedelta(days=3)).isoformat())
    class Session:
        async def get(self, model, key):
            assert model is StreakRecord and key == user_id
            return record

    result = await progress.get_streak(user={"id": str(user_id)}, session=Session())
    assert result["current_streak"] == 0
    assert result["longest_streak"] == 9
    assert result["last_study_date"] == record.last_practice_date
