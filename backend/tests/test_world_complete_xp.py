"""Removed world mutations must never mint rewards.

The active learner path uses released lessons, owned assessment encounters
and the PostgreSQL reward ledger. See the independent assessment, fault and
concurrency suites for those real transactional contracts.
"""
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from app.database import get_session
from app.middleware.auth import get_current_user
from tests.pg_release_fixture import release_pg

from sqlalchemy import select, func
from app.models.gamification import GamificationProfile, XPEventLedger
from app.routes import worlds, gamification
from app.services.postgres_gamification import PostgresGamificationService


@pytest.mark.asyncio
async def test_retired_world_write_endpoints_cannot_award_xp(release_pg):
    factory, uid = release_pg
    app = FastAPI()
    app.include_router(worlds.router)
    app.include_router(gamification.router)
    async def owned():
        return {"id": str(uid)}
    async def request_session():
        async with factory.begin() as db:
            yield db
    app.dependency_overrides[get_current_user] = owned
    app.dependency_overrides[get_session] = request_session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for operation in ("complete", "attempt"):
            response = await client.post("/api/v1/worlds/foundations/levels/level-1/" + operation,
                json={"code":"print(1)","score":100,"language":"python"})
            assert response.status_code in {404,405}
        profile = await client.get("/api/v1/gamification/profile")
        assert profile.status_code == 200 and profile.json()["xp"] == 0
    async with factory.begin() as db:
        assert await db.get(GamificationProfile, uid) is None
        assert (await db.execute(select(func.count()).select_from(XPEventLedger))).scalar_one() == 0


@pytest.mark.asyncio
async def test_verified_reward_response_matches_ledger_and_replay(release_pg):
    factory, uid = release_pg
    async with factory.begin() as db:
        service = PostgresGamificationService(db)
        result = await service.record_practice(uid, "lesson", 10, idempotency_key="canonical")
    async with factory.begin() as db:
        service = PostgresGamificationService(db)
        retry = await service.record_practice(uid, "lesson", 10, idempotency_key="canonical")
        assert retry["xp_gained"] == 0 and retry["deduplicated"]
        rows = (await db.execute(select(XPEventLedger).where(XPEventLedger.user_id == uid))).scalars().all()
        assert len(rows) == 1
        assert rows[0].xp_awarded == result["xp_gained"] == (await db.get(GamificationProfile, uid)).xp
