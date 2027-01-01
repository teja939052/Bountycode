"""Regression checks for the existing admin gates and durable audit writer."""
from uuid import uuid4

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.middleware import auth
from app.models.identity import User
from app.routes import admin_content
from app.services import audit_log
from tests.pg_release_fixture import isolated_pg_engine  # noqa: F401


@pytest.mark.parametrize("method,path", [
    ("GET", ""),
    ("GET", "/tranches"),
    ("GET", "/tranches/example"),
    ("POST", "/tranches/example/approve"),
    ("POST", "/tranches/example/auto-promote"),
    ("POST", "/tranches/example/audit-result"),
    ("POST", "/tranches/example/reject"),
    ("POST", ""),
    ("PUT", "/example"),
    ("DELETE", "/example"),
    ("POST", "/assignments"),
    ("POST", "/assignments/example/review"),
])
@pytest.mark.parametrize("authenticated", [False, True])
def test_admin_content_denies_unauthenticated_and_student(method, path, authenticated):
    app = FastAPI()
    app.include_router(admin_content.router)

    async def identity():
        if not authenticated:
            raise HTTPException(401, "Not authenticated")
        return {"id": str(uuid4()), "role": None, "is_admin": False}

    app.dependency_overrides[auth.get_current_user] = identity
    with TestClient(app) as client:
        response = client.request(method, "/api/v1/admin/content" + path, json={})
    assert response.status_code == (403 if authenticated else 401)


def test_legacy_tranche_approval_cannot_release_even_for_admin(monkeypatch, tmp_path):
    app = FastAPI()
    app.include_router(admin_content.router)
    app.dependency_overrides[auth.get_current_user] = lambda: {
        "id": str(uuid4()), "role": "admin", "is_admin": True
    }
    monkeypatch.setattr(auth.settings, "ADMIN_REQUIRE_MFA", False)
    source = tmp_path / "staging.json"
    source.write_text('{"staged":["fixture"]}')
    monkeypatch.setattr(admin_content, "TRANCHE_STAGE_DIR", tmp_path)
    with TestClient(app) as client:
        response = client.post("/api/v1/admin/content/tranches/staging/approve",
                               json={"confirm": True, "signoff_name": "fixture"})
    assert response.status_code == 409
    assert "source-hash-bound" in response.json()["detail"]
    assert source.read_text() == '{"staged":["fixture"]}'


@pytest.mark.asyncio
async def test_audit_writer_commits_and_reads_owned_actor_and_preserves_historical_row(
    isolated_pg_engine, monkeypatch
):
    factory = async_sessionmaker(isolated_pg_engine, expire_on_commit=False)
    monkeypatch.setattr(audit_log, "get_session_factory", lambda: factory)
    async with factory.begin() as db:
        user = User(email=f"{uuid4()}@example.invalid", name="Fixture", password_hash="fixture")
        db.add(user)
        await db.flush()
        uid = user.id

    await audit_log.log_audit(str(uid), "fixture.action", "/fixture", details={"status_code": 200})
    results = await audit_log.get_audit_logs(str(uid), "fixture.action")
    assert len(results) == 1
    entry = results[0]
    assert entry.user_id == uid
    assert entry.resource == "/fixture"
    assert entry.details == {"status_code": 200}
    assert entry.created_at is not None
    assert entry.ip_address is None
    async with factory() as db:
        repo = audit_log.AuditLogRepository(db)
        assert (await repo.get_recent())[0].id == entry.id
        assert (await repo.get_by_user(str(uid)))[0].id == entry.id
        assert (await repo.get_by_action("fixture.action"))[0].id == entry.id

    async with factory.begin() as db:
        await db.execute(delete(User).where(User.id == uid))
    remaining = await audit_log.get_audit_logs(action="fixture.action")
    assert len(remaining) == 1 and remaining[0].user_id is None


def test_audit_middleware_uses_verified_identity_after_route_dependency(monkeypatch):
    from unittest.mock import AsyncMock

    from fastapi import Depends
    from app import main

    uid = str(uuid4())
    monkeypatch.setattr(auth.settings, "AUTH_PROVIDER", "legacy")
    monkeypatch.setattr(auth.settings, "ADMIN_USER_ID", uid)
    monkeypatch.setattr(auth.settings, "ADMIN_EMAILS", "")
    monkeypatch.setattr(auth.settings, "ADMIN_REQUIRE_MFA", False)
    monkeypatch.setattr(auth, "decode_token", lambda token: {"type": "access", "user_id": uid})
    monkeypatch.setattr(auth.cache, "get", AsyncMock(return_value={"id": uid, "email": "fixture@example.invalid"}))
    writer = AsyncMock()
    monkeypatch.setattr(main, "log_audit", writer)

    app = FastAPI()
    app.add_middleware(main.AuditLogMiddleware)
    app.dependency_overrides[auth.get_session] = lambda: None

    @app.get("/api/v1/admin/fixture")
    async def fixture(user=Depends(auth.require_admin)):
        return {"id": user["id"]}

    with TestClient(app) as client:
        assert client.get("/api/v1/admin/fixture").status_code == 401
        writer.assert_not_called()
        response = client.get("/api/v1/admin/fixture", headers={"Authorization": "Bearer fixture"})
        assert response.status_code == 200
        assert response.json() == {"id": uid}
    writer.assert_awaited_once()
    call = writer.await_args.kwargs
    assert call["user_id"] == uid
    assert call["resource"] == "/api/v1/admin/fixture"
    assert call["details"] == {"status_code": 200}
