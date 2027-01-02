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


@pytest.mark.asyncio
async def test_bootstrap_identity_can_resume_its_own_released_runtime_session(release_pg, monkeypatch):
    """Exercise the authenticated HTTP handoff with isolated data and mocked upstream identity."""
    from fastapi import HTTPException
    from app.middleware import auth as auth_middleware
    from app.routes import lesson_runtime as runtime_routes
    from app.services import lesson_runtime as runtime_module

    factory, _ = release_pg
    subjects = {"learner": uuid4(), "other": uuid4()}
    emails = {name: name + "@example.invalid" for name in subjects}
    async def claims(token):
        if token not in subjects:
            raise HTTPException(401, "Invalid fixture token")
        return {"sub": str(subjects[token]), "email": emails[token]}
    async def upstream(token):
        return {"id": str(subjects[token]), "email": emails[token],
                "email_confirmed_at": "2026-12-01T00:00:00Z", "user_metadata": {"name": token}}
    monkeypatch.setattr(auth_routes.settings, "AUTH_PROVIDER", "supabase")
    monkeypatch.setattr(auth_middleware.settings, "AUTH_PROVIDER", "supabase")
    monkeypatch.setattr(supabase_identity, "verified_claims", claims)
    monkeypatch.setattr(supabase_identity, "_fetch_identity", upstream)

    slug = "fixture.authenticated.runtime"
    lesson = {"id": slug, "version": "1", "skill_id": "python.variables",
              "trust_status": "TRUSTED", "publication_status": "PUBLISHED",
              "steps": [{"title": "First", "step_type": "explain", "content": "Fixture first step."},
                        {"title": "Second", "step_type": "explain", "content": "Fixture second step."}]}
    original_lookup = runtime_module.get_lesson_dict
    monkeypatch.setattr(runtime_module, "get_lesson_dict",
                        lambda key: lesson if key == slug else original_lookup(key))
    monkeypatch.setattr(runtime_routes.LESSON_RUNTIME, "_session_factory", factory)
    app = FastAPI()
    app.include_router(auth_routes.router)
    app.include_router(runtime_routes.router)
    async def request_session():
        async with factory.begin() as db:
            yield db
    app.dependency_overrides[get_session] = request_session
    app.dependency_overrides[get_session_no_commit] = request_session
    learner = {"Authorization": "Bearer learner"}
    other = {"Authorization": "Bearer other"}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        assert (await client.post("/api/v1/lesson-runtime/session", json={"lesson_id": slug})).status_code == 401
        for headers in (learner, other):
            bootstrap = await client.post("/api/v1/auth/supabase/session", headers=headers)
            assert bootstrap.status_code == 200, bootstrap.text
        started = await client.post("/api/v1/lesson-runtime/session", headers=learner, json={"lesson_id": slug})
        assert started.status_code == 200, started.text
        initial = started.json()
        path = f"/api/v1/lesson-runtime/{initial['session_id']}/interact"
        action = {"action": "continue", "submission_id": str(uuid4()),
                  "expected_step_index": 0, "expected_revision": 0}
        assert (await client.post(path, headers=other, json=action)).status_code == 403
        changed = await client.post(path, headers=learner, json=action)
        assert changed.status_code == 200, changed.text
        assert changed.json()["current_step_index"] == 1
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as restored:
        resumed = await restored.post("/api/v1/lesson-runtime/session", headers=learner, json={"lesson_id": slug})
        assert resumed.status_code == 200, resumed.text
        assert resumed.json()["session_id"] == initial["session_id"]
        assert resumed.json()["current_step_index"] == 1
        assert resumed.json()["revision"] == 1
