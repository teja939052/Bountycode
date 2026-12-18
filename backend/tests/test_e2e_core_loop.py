"""Current core-loop boundaries. Historical Mongo endpoints are archived.

The real-source planner/learning/assessment and repair transaction roundtrips
also run in test_foundation_planner_postgres, test_independent_assessment_postgres,
test_bountyops_concurrency_postgres and test_bountyops_faults_postgres.
"""
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from app.database import get_session
from app.middleware.auth import get_current_user
from tests.pg_release_fixture import release_pg

from sqlalchemy import func, select
from app.models.identity import User
from app.models.gamification import GamificationProfile, XPEventLedger
from app.models.learning import LearningAttempt, LearningEvidence
from app.routes import gamification
from app.services.postgres_gamification import PostgresGamificationService


@pytest.mark.asyncio
async def test_core_loop_reward_projection_is_owned_and_persisted(release_pg):
    factory, uid = release_pg
    async with factory.begin() as db:
        other = User(email="other-core@example.invalid", name="Other", password_hash="fixture")
        db.add(other)
        await db.flush()
        other_id = other.id
    app = FastAPI()
    app.include_router(gamification.router)
    identity = {"id": str(uid)}
    async def owned():
        return identity
    async def request_session():
        async with factory.begin() as db:
            yield db
    app.dependency_overrides[get_current_user] = owned
    app.dependency_overrides[get_session] = request_session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        before = (await client.get("/api/v1/gamification/profile")).json()
        assert before["xp"] == 0 and before["has_profile"] is False
        async with factory.begin() as db:
            awarded = await PostgresGamificationService(db).record_practice(uid, "assessment", 10, idempotency_key="verified-fixture")
            assert awarded["xp_gained"] > 0
        first = (await client.get("/api/v1/gamification/profile")).json()
        assert first["xp"] == awarded["xp_gained"] and first["has_profile"]
        identity["id"] = str(other_id)
        other_profile = (await client.get("/api/v1/gamification/profile")).json()
        assert other_profile["xp"] == 0 and other_profile["has_profile"] is False
        identity["id"] = str(uid)
        assert (await client.get("/api/v1/gamification/profile")).json() == first
    async with factory.begin() as db:
        profile = await db.get(GamificationProfile, uid)
        total = (await db.execute(select(func.sum(XPEventLedger.xp_awarded)).where(XPEventLedger.user_id == uid))).scalar_one()
        assert profile.xp == total == first["xp"]
        # Calling the reward writer in a test must not fabricate learning evidence.
        for model in (LearningAttempt, LearningEvidence):
            assert (await db.execute(select(func.count()).select_from(model))).scalar_one() == 0
