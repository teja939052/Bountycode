"""No student may read or modify another student's progress or rewards."""
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.routes import dsa_fingerprint, learning_modules
from app.repositories.learning import UserLearningProgressRepository


@pytest.mark.asyncio
async def test_dsa_fingerprint_cannot_read_another_student():
    learner_a, learner_b = uuid4(), uuid4()
    session = SimpleNamespace(execute=AsyncMock())
    with pytest.raises(HTTPException) as error:
        await dsa_fingerprint.get_skill_graph(
            learner_b, user={"id": str(learner_a)}, session=session
        )
    assert error.value.status_code == 404
    session.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_dsa_fingerprint_queries_authenticated_student_id():
    learner = uuid4()
    session = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(
            scalars=lambda: SimpleNamespace(all=lambda: [])
        ))
    )
    result = await dsa_fingerprint.get_skill_graph(
        learner, user={"id": str(learner)}, session=session
    )
    assert result == {"user_id": str(learner), "skills": []}
    statement = str(session.execute.await_args.args[0])
    assert "learner_skill_state.user_id" in statement


@pytest.mark.asyncio
async def test_progress_update_always_scoped_by_user_and_module():
    learner_a, module = uuid4(), uuid4()
    session = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(
            scalar_one_or_none=lambda: None
        ))
    )
    repo = UserLearningProgressRepository(session)
    await repo.update(learner_a, module, {"current_step": 2})
    query = session.execute.await_args.args[0]
    stmt = str(query)
    assert "user_learning_progress.user_id" in stmt
    assert "user_learning_progress.module_id" in stmt
    assert " AND " in stmt.upper()


@pytest.mark.asyncio
async def test_progress_update_cannot_reassign_user_identity():
    user_id, module = uuid4(), uuid4()
    session = SimpleNamespace(execute=AsyncMock())
    repo = UserLearningProgressRepository(session)
    with pytest.raises(ValueError):
        await repo.update(user_id, module, {"user_id": uuid4()})
    session.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_mark_complete_never_awards_unverified_xp(monkeypatch):
    user_id, module_id = uuid4(), uuid4()
    module = SimpleNamespace(id=module_id, steps=[{"step": 1}],
                             xp_reward=10000, badge_reward="free_badge")
    progress = SimpleNamespace(completed_steps=[], xp_earned=5)
    update = AsyncMock(return_value=progress)
    repo = SimpleNamespace(
        get_by_user_and_module=AsyncMock(return_value=progress),
        update=update,
    )
    monkeypatch.setattr(learning_modules, "LearningModuleRepository",
                        lambda session: SimpleNamespace(
                            get_by_id=AsyncMock(return_value=module)
                        ))
    monkeypatch.setattr(learning_modules, "UserLearningProgressRepository",
                        lambda session: repo)
    result = await learning_modules.complete_step(
        module_id, 1, user={"id": str(user_id)}, session=object()
    )
    assert result["success"] is True
    assert result["xp_earned"] == 0
    assert result["badge_unlocked"] is None
    assert result["total_xp"] == 5
    assert result["progress_pct"] == 100.0
    assert update.await_args.args[:2] == (user_id, module_id)
    assert update.await_args.args[2]["xp_earned"] == 5
