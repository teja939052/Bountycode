"""Current PostgreSQL reward QA: rollback, idempotency and API freshness."""
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, func
from app.database import get_session
from app.middleware.auth import get_current_user
from app.models.gamification import GamificationProfile, XPEventLedger
from app.routes.gamification import router
from app.services.postgres_gamification import PostgresGamificationService
from tests.pg_release_fixture import release_pg


@pytest.mark.asyncio
async def test_engine_outage_rolls_back_partial_reward(release_pg):
    factory, uid = release_pg
    with pytest.raises(RuntimeError, match="injected outage"):
        async with factory.begin() as db:
            result = await PostgresGamificationService(db).record_practice(uid, "lesson", 10, idempotency_key="fault")
            assert result["xp_gained"] > 0
            raise RuntimeError("injected outage")
    async with factory.begin() as db:
        assert await db.get(GamificationProfile, uid) is None
        assert (await db.execute(select(func.count()).select_from(XPEventLedger).where(XPEventLedger.user_id == uid))).scalar_one() == 0
        retry = await PostgresGamificationService(db).record_practice(uid, "lesson", 10, idempotency_key="fault")
        assert retry["xp_gained"] > 0 and not retry["deduplicated"]


@pytest.mark.asyncio
async def test_rapid_activity_updates_xp_not_same_day_streak(release_pg):
    factory, uid = release_pg
    async with factory.begin() as db:
        service = PostgresGamificationService(db)
        a = await service.record_practice(uid, "lesson", 10, idempotency_key="a")
        b = await service.record_practice(uid, "lesson", 10, idempotency_key="b")
        assert a["new_streak"] == b["new_streak"] == 1
        assert a["xp_gained"] > 0 and b["xp_gained"] > 0
    async with factory.begin() as db:
        profile = await db.get(GamificationProfile, uid)
        assert profile.xp == a["xp_gained"] + b["xp_gained"]


@pytest.mark.asyncio
async def test_profile_reflects_latest_award_immediately(release_pg):
    factory, uid = release_pg
    app = FastAPI()
    app.include_router(router)
    async def identity():
        return {"id": str(uid)}
    async def session():
        async with factory.begin() as db:
            yield db
    app.dependency_overrides[get_current_user] = identity
    app.dependency_overrides[get_session] = session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        before = await client.get("/api/v1/gamification/profile")
        assert before.status_code == 200 and before.json()["has_profile"] is False
        async with factory.begin() as db:
            award = await PostgresGamificationService(db).record_practice(uid, "lesson", 10, idempotency_key="fresh")
        after = await client.get("/api/v1/gamification/profile")
        assert after.status_code == 200 and after.json()["has_profile"] is True
        assert after.json()["xp"] == before.json()["xp"] + award["xp_gained"]
