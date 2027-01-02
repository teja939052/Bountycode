from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.routes import progress


@pytest.mark.asyncio
async def test_progress_overview_preserves_unassessed_and_reads_recent_attempts(monkeypatch):
    user_id = uuid4()
    attempt_id = uuid4()
    created_at = datetime.now(timezone.utc)
    attempts = [(attempt_id, "canonical-question-1", "practice", 8, True, created_at)]

    async def user_skills(_):
        return [{"mastery_probability": 0.2, "status": "insufficient_evidence"}]

    async def readiness(_):
        return {"overall_readiness": 20.0, "readiness_level": "not_assessed", "assessed_skills": 0}

    async def due_reviews(_, limit):
        return []

    async def open_repairs(_):
        return []

    monkeypatch.setattr(progress, "get_user_skills", user_skills)
    monkeypatch.setattr(progress, "get_readiness_score", readiness)
    monkeypatch.setattr(progress, "get_due_reviews", due_reviews)
    monkeypatch.setattr(progress, "get_open_repairs", open_repairs)

    class Session:
        async def execute(self, statement):
            return SimpleNamespace(all=lambda: attempts)

    result = await progress.get_progress_overview({"id": str(user_id)}, Session())

    assert result["overall_readiness"] is None
    assert result["readiness_level"] == "not_assessed"
    assert result["assessed_skills"] == 0
    assert result["recent_activity"] == [{
        "attempt_id": str(attempt_id),
        "question_id": "canonical-question-1",
        "activity_type": "practice",
        "score": 8,
        "passed": True,
        "created_at": created_at.isoformat(),
    }]


@pytest.mark.asyncio
async def test_progress_overview_keeps_readiness_when_independent_skills_are_assessed(monkeypatch):
    user_id = uuid4()

    async def user_skills(_):
        return [{"mastery_probability": 0.7, "status": "assessed"}]

    async def readiness(_):
        return {"overall_readiness": 70.0, "readiness_level": "developing", "assessed_skills": 1}

    async def empty(*args, **kwargs):
        return []

    monkeypatch.setattr(progress, "get_user_skills", user_skills)
    monkeypatch.setattr(progress, "get_readiness_score", readiness)
    monkeypatch.setattr(progress, "get_due_reviews", empty)
    monkeypatch.setattr(progress, "get_open_repairs", empty)

    class Session:
        async def execute(self, statement):
            return SimpleNamespace(all=lambda: [])

    result = await progress.get_progress_overview({"id": str(user_id)}, Session())

    assert result["overall_readiness"] == 70.0
    assert result["assessed_skills"] == 1
