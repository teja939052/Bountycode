from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.repositories.learning import RepairMissionRepository


@pytest.mark.asyncio
async def test_active_repairs_query_scopes_learner_and_includes_started_missions():
    user_id = uuid4()
    class Session:
        async def execute(self, statement):
            params = statement.compile().params
            assert user_id in params.values()
            assert any(set(value) == {"open", "in_progress"}
                       for value in params.values() if isinstance(value, list))
            return SimpleNamespace(scalars=lambda: SimpleNamespace(all=lambda: ["active"]))

    assert await RepairMissionRepository(Session()).get_active_by_user(user_id) == ["active"]
