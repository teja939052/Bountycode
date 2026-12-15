"""Rank ladder + badge endpoint tests.

Pure-function rank boundaries and current PostgreSQL badge API contracts.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from httpx import AsyncClient, ASGITransport

from fastapi import FastAPI
from app.database import get_session
from app.middleware.auth import get_current_user
from app.models.gamification import GamificationProfile, Badge
from app.routes.gamification import router
from pg_release_fixture import release_pg
from app.services.gamification_core import VOYAGE_RANKS, voyage_rank_for_level


def test_rank_boundaries():
    assert voyage_rank_for_level(1) == ("Deckhand", "⚓", 0)
    assert voyage_rank_for_level(9) == ("Deckhand", "⚓", 0)
    assert voyage_rank_for_level(10) == ("Lookout", "🔭", 1)
    assert voyage_rank_for_level(24) == ("Lookout", "🔭", 1)
    assert voyage_rank_for_level(25) == ("Navigator", "🧭", 2)
    assert voyage_rank_for_level(44) == ("Navigator", "🧭", 2)
    assert voyage_rank_for_level(45) == ("First Mate", "🗺️", 3)
    assert voyage_rank_for_level(64) == ("First Mate", "🗺️", 3)
    assert voyage_rank_for_level(65) == ("Captain", "🏴‍☠️", 4)
    assert voyage_rank_for_level(84) == ("Captain", "🏴‍☠️", 4)
    assert voyage_rank_for_level(85) == ("Fleet Admiral", "👑", 5)
    assert voyage_rank_for_level(100) == ("Fleet Admiral", "👑", 5)
    # clamps, never throws
    assert voyage_rank_for_level(0)[2] == 0
    assert voyage_rank_for_level(1000)[2] == 5


def test_six_tiers_escalating():
    assert len(VOYAGE_RANKS) == 6
    mins = [r["min_level"] for r in VOYAGE_RANKS]
    assert mins == sorted(mins) and mins[0] == 1
    assert len({r["rank"] for r in VOYAGE_RANKS}) == 6



@pytest.mark.asyncio
async def test_badge_catalog_is_authenticated_and_read_only(release_pg):
    factory, uid = release_pg
    async with factory.begin() as db:
        db.add(Badge(badge_id="first_steps", name="First Steps", criteria={"type": "first_attempt"}))
        db.add(GamificationProfile(user_id=uid, badges=["first_steps", {"id": "legacy"}]))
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
        response = await client.get("/api/v1/gamification/badges")
        assert response.status_code == 200
        earned = {item["id"] for item in response.json()["badges"] if item["earned"]}
        assert earned == {"first_steps", "legacy"}
        profile = await client.get("/api/v1/gamification/profile")
        assert profile.status_code == 200
        assert set(profile.json()["badges"]) == earned
    async with factory.begin() as db:
        profile = await db.get(GamificationProfile, uid)
        assert profile.xp == 0
