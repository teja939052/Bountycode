"""Security boundary regressions; no production database or credentials required."""
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4
from fastapi import FastAPI, HTTPException
from httpx import ASGITransport, AsyncClient
import pytest
from app.middleware import auth
from app.middleware.csrf import CookieOriginMiddleware


@pytest.mark.asyncio
async def test_session_binding_and_revocation(monkeypatch):
    uid = uuid4()
    user = SimpleNamespace(id=uid, email="student@example.com", name="Student",
        plan="free", uid=None, honor=0, created_at=None, email_verified=False,
        refresh_jti="current-session")
    monkeypatch.setattr(auth, "UserRepository", lambda db: SimpleNamespace(get_by_id=AsyncMock(return_value=user)))
    payload = auth.decode_token(auth.create_access_token(str(uid), user.refresh_jti))
    assert (await auth._user_from_payload(payload, None))["id"] == str(uid)
    user.refresh_jti = "rotated-session"
    with pytest.raises(HTTPException) as exc:
        await auth._user_from_payload(payload, None)
    assert exc.value.status_code == 401
    with pytest.raises(HTTPException):
        await auth._user_from_payload(auth.decode_token(auth.create_access_token(str(uid))), None)


@pytest.mark.asyncio
async def test_cookie_origin_boundary(monkeypatch):
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "APP_ENVIRONMENT", "production")
    monkeypatch.setattr(get_settings(), "CORS_ORIGINS", "https://bountycode.pages.dev")
    app = FastAPI()
    app.add_middleware(CookieOriginMiddleware)
    @app.post("/api/v1/test")
    async def protected():
        return {"ok":True}
    async with AsyncClient(transport=ASGITransport(app=app),base_url="https://bountycode.pages.dev") as client:
        cookie = {"cookie":"pp_token=test"}
        assert (await client.post("/api/v1/test",headers={**cookie,"origin":"https://untrusted.example"})).status_code == 403
        assert (await client.post("/api/v1/test",headers=cookie)).status_code == 403
        assert (await client.post("/api/v1/test",headers={**cookie,"origin":"https://bountycode.pages.dev"})).status_code == 200
        assert (await client.post("/api/v1/test")).status_code == 200


@pytest.mark.asyncio
async def test_admin_requires_both_server_flags():
    for user in ({"role":"admin"},{"is_admin":True},{"plan":"lifetime"}):
        with pytest.raises(HTTPException) as exc:
            await auth.require_admin(user)
        assert exc.value.status_code == 403


def test_password_truncation_rejected():
    assert not auth.PasswordValidator.validate("A1!" + "x"*72)[0]
