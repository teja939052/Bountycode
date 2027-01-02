from uuid import UUID

import pytest

from app.routes import learning_modules


@pytest.mark.asyncio
async def test_recommendations_exclude_completed_module_ids(monkeypatch):
    user_id = UUID("00000000-0000-0000-0000-000000000019")
    completed_id = UUID("00000000-0000-0000-0000-000000000020")
    open_id = UUID("00000000-0000-0000-0000-000000000021")

    class ProgressRepository:
        def __init__(self, session):
            pass

        async def list_by_user(self, requested_user_id, *, limit, offset):
            assert requested_user_id == user_id
            return [type("Progress", (), {"module_id": completed_id, "completed_steps": [1, 2]})()]

        async def get_by_user_and_module(self, requested_user_id, module_id):
            assert requested_user_id == user_id
            return None

    class ModuleRepository:
        def __init__(self, session):
            pass

        async def get_by_id(self, module_id):
            assert module_id == completed_id
            return type("Module", (), {"id": completed_id, "steps": ["one", "two"]})()

        async def list(self, *, filters, limit, offset):
            assert filters == {"company_tags": "Acme"}
            assert limit == 50
            return [
                type("Module", (), {
                    "id": completed_id,
                    "steps": ["one", "two"],
                    "question_id": "done",
                    "title": "Completed",
                    "description": "",
                    "difficulty": "beginner",
                    "estimated_time_minutes": 10,
                    "xp_reward": 0,
                    "badge_reward": None,
                    "company_tags": ["Acme"],
                    "topic": "arrays",
                    "created_at": None,
                })(),
                type("Module", (), {
                    "id": open_id,
                    "steps": ["one"],
                    "question_id": "open",
                    "title": "Open",
                    "description": "",
                    "difficulty": "beginner",
                    "estimated_time_minutes": 10,
                    "xp_reward": 0,
                    "badge_reward": None,
                    "company_tags": ["Acme"],
                    "topic": "arrays",
                    "created_at": None,
                })(),
            ]

    monkeypatch.setattr(learning_modules, "UserLearningProgressRepository", ProgressRepository)
    monkeypatch.setattr(learning_modules, "LearningModuleRepository", ModuleRepository)

    result = await learning_modules.get_recommendations(
        company="Acme",
        user={"id": str(user_id)},
        session=object(),
    )

    assert [module["id"] for module in result["recommendations"]] == [str(open_id)]
