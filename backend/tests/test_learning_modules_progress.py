from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest

from app.routes import learning_modules


@pytest.mark.asyncio
async def test_user_progress_uses_owned_gamification_projection(monkeypatch):
    user_id = UUID("00000000-0000-0000-0000-000000000017")
    old_date = (datetime.now(timezone.utc).date() - timedelta(days=3)).isoformat()

    class ProgressRepository:
        def __init__(self, session):
            pass

        async def list_by_user(self, requested_user_id, *, limit, offset):
            assert requested_user_id == user_id
            return []

    class ModuleRepository:
        def __init__(self, session):
            pass

        async def count(self, *, filters):
            return 0

    class Session:
        async def get(self, model, requested_user_id):
            assert requested_user_id == user_id
            if model is learning_modules.GamificationProfile:
                return type("Profile", (), {"xp": 250, "badges": ["first-pass"]})()
            if model is learning_modules.StreakRecord:
                return type(
                    "Streak",
                    (),
                    {"current_streak": 3, "longest_streak": 8, "last_practice_date": old_date},
                )()
            raise AssertionError(f"unexpected model: {model}")

        async def execute(self, statement):
            # SQLAlchemy builds this query without opening a database connection.
            assert "xp_event_ledger.user_id" in str(statement)
            assert user_id in statement.compile().params.values()
            return type("Result", (), {"scalar_one": lambda self: 40})()

    monkeypatch.setattr(learning_modules, "UserLearningProgressRepository", ProgressRepository)
    monkeypatch.setattr(learning_modules, "LearningModuleRepository", ModuleRepository)

    result = await learning_modules.get_user_progress(
        user={"id": str(user_id)},
        session=Session(),
    )

    assert result["completion_basis"] == "instructional_steps"
    assert result["completed_modules"] == 0
    assert result["current_streak"] == 0
    assert result["longest_streak"] == 8
    assert result["xp_earned_today"] == 40
    assert result["total_xp"] == 250
    assert result["badges"] == ["first-pass"]


@pytest.mark.asyncio
async def test_user_progress_uses_unpaginated_completed_count(monkeypatch):
    user_id = UUID("00000000-0000-0000-0000-000000000018")

    class ProgressRepository:
        def __init__(self, session):
            pass

        async def count_completed_modules_by_user(self, requested_user_id):
            assert requested_user_id == user_id
            return 137

    class ModuleRepository:
        def __init__(self, session):
            pass

        async def count(self, *, filters):
            return 200

    class Session:
        async def get(self, model, requested_user_id):
            return None

        async def execute(self, statement):
            return type("Result", (), {"scalar_one": lambda self: 0})()

    monkeypatch.setattr(learning_modules, "UserLearningProgressRepository", ProgressRepository)
    monkeypatch.setattr(learning_modules, "LearningModuleRepository", ModuleRepository)

    result = await learning_modules.get_user_progress(
        user={"id": str(user_id)},
        session=Session(),
    )

    assert result["completed_modules"] == 137
    assert result["overall_progress_pct"] == 68.5
