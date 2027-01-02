import pytest

from app.routes import progress


@pytest.mark.asyncio
async def test_topic_progress_does_not_turn_missing_evidence_into_zero_mastery(monkeypatch):
    async def skills(_):
        return [
            {"topic": "python", "mastery_probability": 0.2, "status": "insufficient_evidence"},
            {"topic": "python", "mastery_probability": 0.8, "status": "assessed"},
            {"topic": "sql", "mastery_probability": 0.2, "status": "insufficient_evidence"},
        ]

    monkeypatch.setattr(progress, "get_user_skills", skills)
    result = await progress.get_topic_progress({"id": "learner-id"})

    python = result["topics"]["python"]
    assert python["avg_mastery"] == 80.0
    assert python["assessed_skills"] == 1
    assert python["not_assessed_skills"] == 1
    assert python["mastered"] == 1

    sql = result["topics"]["sql"]
    assert sql["avg_mastery"] is None
    assert sql["assessed_skills"] == 0
    assert sql["not_assessed_skills"] == 1
    assert sql["mastered"] == 0
