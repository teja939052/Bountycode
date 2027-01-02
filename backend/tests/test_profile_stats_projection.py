from contextlib import asynccontextmanager

import pytest

from app.services import profile_stats


@pytest.mark.asyncio
async def test_profile_stats_aggregates_only_assessed_canonical_skills(monkeypatch):
    async def skills(user_id, *, session):
        return [
            {"domain": "dsa", "status": "mastered", "mastery_probability": 0.8},
            {"domain": "dsa", "status": "developing", "mastery_probability": 0.6},
            {"domain": "aptitude", "status": "insufficient_evidence", "mastery_probability": 0.95},
            {"domain": "coding", "status": "unavailable", "mastery_probability": 0.9},
        ]

    class GamificationService:
        def __init__(self, session):
            pass

        async def get_profile_dict(self, user_id):
            return {"level": 3, "xp": 210, "diamonds": 30}

    class Session:
        async def __aenter__(self):
            return object()

        async def __aexit__(self, exc_type, exc, tb):
            return False

    def session_factory():
        return Session()

    monkeypatch.setattr(profile_stats, "get_user_skills", skills)
    monkeypatch.setattr(profile_stats, "PostgresGamificationService", GamificationService)
    monkeypatch.setattr(profile_stats, "get_session_factory", lambda: session_factory)

    result = await profile_stats.get_profile_stats("00000000-0000-0000-0000-000000000001")
    assert result["status"] == "assessed"
    assert result["score"] == 7.0
    assert result["skills"] == {"dsa": {"name": "Dsa", "score": 7.0, "assessed_skills": 2}}
    assert result["gamification"]["xp"] == 210


@pytest.mark.asyncio
async def test_profile_stats_keeps_absent_evidence_unknown(monkeypatch):
    async def skills(user_id, *, session):
        return [{"domain": "dsa", "status": "insufficient_evidence", "mastery_probability": 0.5}]

    class GamificationService:
        def __init__(self, session):
            pass

        async def get_profile_dict(self, user_id):
            return None

    @asynccontextmanager
    async def session():
        yield object()

    monkeypatch.setattr(profile_stats, "get_user_skills", skills)
    monkeypatch.setattr(profile_stats, "PostgresGamificationService", GamificationService)
    monkeypatch.setattr(profile_stats, "get_session_factory", lambda: session)

    result = await profile_stats.get_profile_stats("00000000-0000-0000-0000-000000000001")
    assert result["score"] is None
    assert result["status"] == "not_assessed"
    assert result["skills"] == {}
