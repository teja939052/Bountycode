from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.services import adaptive_learning


@pytest.mark.asyncio
async def test_prerequisite_observations_use_canonical_skill_names(monkeypatch):
    skill_id = uuid4()
    unknown_id = uuid4()
    observed = [{"question_id": "q1", "correct": True, "server_graded": True}]

    class Skills:
        def __init__(self, session):
            pass

        async def get_by_ids(self, ids):
            assert set(ids) == {skill_id, unknown_id}
            return [
                SimpleNamespace(id=skill_id, name="dsa.arrays"),
                SimpleNamespace(id=unknown_id, name="not-a-canonical-skill"),
            ]

    monkeypatch.setattr(adaptive_learning, "SkillRepository", Skills)
    result = await adaptive_learning._canonical_observations(
        object(), {str(skill_id): observed, str(unknown_id): [], "bad-id": []}
    )
    assert result == {"dsa.arrays": observed}
