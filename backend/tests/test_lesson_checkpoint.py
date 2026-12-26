from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.services import lesson_service


@pytest.mark.asyncio
async def test_lesson_checkpoint_creates_owned_resume_position(monkeypatch):
    user_id = str(uuid4())
    module_id = uuid4()
    created = {}

    async def fake_lesson(_lesson_id):
        return {"steps": [{"step_id": "feel"}, {"step_id": "discover"}]}

    async def fake_module(_session, _lesson_id):
        return module_id

    class FakeRepository:
        def __init__(self, _session):
            pass

        async def get_by_user_and_module(self, _user, _module):
            return None

        async def create(self, data):
            created.update(data)
            return SimpleNamespace(
                current_step=data["current_step"],
                completed_steps=data["completed_steps"],
            )

    async def fake_run(operation):
        return await operation(object())

    monkeypatch.setattr(lesson_service, "get_public_lesson", fake_lesson)
    monkeypatch.setattr(lesson_service, "_get_or_create_module_id", fake_module)
    monkeypatch.setattr(lesson_service, "UserLearningProgressRepository", FakeRepository)
    monkeypatch.setattr(lesson_service, "_run", fake_run)

    result = await lesson_service.record_lesson_checkpoint(
        user_id, "lesson-1", "discover"
    )

    assert result == {
        "lesson_id": "lesson-1",
        "step_id": "discover",
        "current_step": 3,
        "completed_steps": ["discover"],
        "checkpoint_saved": True,
        "verified_completion": False,
    }
    assert created["user_id"] == UUID(user_id)
    assert created["module_id"] == module_id


@pytest.mark.asyncio
async def test_lesson_checkpoint_rejects_unknown_step(monkeypatch):
    async def fake_lesson(_lesson_id):
        return {"steps": [{"step_id": "feel"}]}

    monkeypatch.setattr(lesson_service, "get_public_lesson", fake_lesson)

    with pytest.raises(ValueError, match="Step not found"):
        await lesson_service.record_lesson_checkpoint(
            str(uuid4()), "lesson-1", "missing"
        )
