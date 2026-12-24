"""Supabase-authenticated learner bootstrap and pure personalization regressions.

Upstream identity verification is mocked; account linking and persistence use
the real PostgreSQL implementation. Live Google OAuth is a separate gate.
"""
import pytest
from unittest.mock import AsyncMock
from uuid import uuid4
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, func
from app.database import get_session, get_session_no_commit
from app.models.identity import User
from app.models.gamification import GamificationProfile
from app.routes import auth as auth_routes
from app.services import supabase_identity
from app.services.path_generator import decide_next_action, decide_for_skill
from tests.pg_release_fixture import release_pg


@pytest.mark.asyncio
async def test_verified_identity_bootstrap_and_restore_persist_same_learner(release_pg, monkeypatch):
    factory, _ = release_pg
    subject = uuid4()
    email = "new-learner@example.com"
    monkeypatch.setattr(auth_routes.settings, "AUTH_PROVIDER", "supabase")
    monkeypatch.setattr(supabase_identity, "verified_claims", AsyncMock(return_value={"sub": str(subject), "email": email}))
    monkeypatch.setattr(supabase_identity, "_fetch_identity", AsyncMock(return_value={
        "id": str(subject), "email": email, "email_confirmed_at": "2026-12-01T00:00:00Z",
        "user_metadata": {"name": "Fixture Learner"},
    }))
    app = FastAPI()
    app.include_router(auth_routes.router)
    async def request_session():
        async with factory.begin() as db:
            yield db
    app.dependency_overrides[get_session] = request_session
    app.dependency_overrides[get_session_no_commit] = request_session
    headers = {"Authorization": "Bearer fixture-only"}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        before = await client.get("/api/v1/auth/supabase/session", headers=headers)
        assert before.status_code == 409
        assert before.json()["detail"] == "ACCOUNT_SETUP_REQUIRED"
        created = await client.post("/api/v1/auth/supabase/session", headers=headers)
        assert created.status_code == 200, created.text
        uid = created.json()["user"]["id"]
        replay = await client.post("/api/v1/auth/supabase/session", headers=headers)
        assert replay.status_code == 200 and replay.json()["user"]["id"] == uid
        retired = await client.post("/api/v1/auth/register", json={"email":email,"name":"Fixture","password":"StrongPass123!"})
        assert retired.status_code == 410
    supabase_identity._fetch_identity.reset_mock()
    supabase_identity.verified_claims.reset_mock()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as new_client:
        restored = await new_client.get("/api/v1/auth/supabase/session", headers=headers)
        assert restored.status_code == 200 and restored.json()["user"]["id"] == uid
        supabase_identity.verified_claims.assert_awaited_once_with("fixture-only")
        supabase_identity._fetch_identity.assert_not_awaited()
    async with factory.begin() as db:
        user = (await db.execute(select(User).where(User.supabase_auth_user_id == subject))).scalar_one()
        assert str(user.id) == uid and user.email_verified
        assert (await db.execute(select(func.count()).select_from(User).where(User.email == email))).scalar_one() == 1
        assert await db.get(GamificationProfile, user.id) is None


@pytest.mark.parametrize("mastery,tier", [(0.25,"critical"),(0.50,"weak"),(0.70,"on_track"),(0.90,"strong")])
def test_recommendations_deterministic(mastery, tier):
    first = decide_next_action("python", mastery, tier)
    assert first == decide_next_action("python", mastery, tier)
    assert first["estimated_minutes"] <= 30
    assert first["reason_codes"]
