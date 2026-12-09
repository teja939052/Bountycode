"""Supabase Google + legacy-password coexistence until account migration."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials
from jose import jwt

from app.middleware import auth as middleware
from app.routes import auth as routes
from app.services import supabase_identity


def req(bearer: str) -> Request:
    return Request({
        "type": "http", "method": "GET", "scheme": "https",
        "path": "/api/v1/auth/me", "query_string": b"",
        "headers": [(b"authorization", ("Bearer " + bearer).encode())],
        "client": ("127.0.0.1", 5321), "server": ("test", 443),
    })


@pytest.mark.asyncio
async def test_hybrid_bearer_uses_supabase_verified_identity(monkeypatch):
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "AUTH_PROVIDER", "hybrid")
    monkeypatch.setattr(get_settings(), "SUPABASE_AUTH_URL", "https://test.supabase.co")
    account_id = uuid4()
    user = SimpleNamespace(
        id=account_id, email="student@gmail.com", name="Test", plan="free",
        uid=None, honor=0, created_at=None,
    )
    verifier = AsyncMock(return_value=user)
    monkeypatch.setattr(supabase_identity, "current_app_user", verifier)
    bearer = jwt.encode({
        "iss": "https://test.supabase.co/auth/v1", "sub": str(uuid4()),
        "aud": "authenticated", "exp": datetime.now(timezone.utc)+timedelta(minutes=5)
    }, "not-a-real-signature", algorithm="HS256")
    result = await middleware.get_current_user(
        req(bearer), HTTPAuthorizationCredentials(scheme="Bearer", credentials=bearer),
        object()
    )
    assert result["id"] == str(account_id)
    verifier.assert_awaited_once()
    assert result["role"] is None
    assert result["is_admin"] is False


@pytest.mark.asyncio
async def test_invalid_supabase_bearer_never_falls_back_to_legacy_cookie(monkeypatch):
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "AUTH_PROVIDER", "hybrid")
    monkeypatch.setattr(get_settings(), "SUPABASE_AUTH_URL", "https://test.supabase.co")
    async def reject(_, __):
        raise HTTPException(401, "Invalid or expired Supabase token")
    monkeypatch.setattr(supabase_identity, "current_app_user", reject)
    token = jwt.encode({
        "iss": "https://test.supabase.co/auth/v1", "sub": str(uuid4()),
        "aud": "authenticated", "exp": datetime.now(timezone.utc)+timedelta(minutes=5)
    }, "fake", algorithm="HS256")
    with pytest.raises(HTTPException) as error:
        await middleware.get_current_user(
            req(token), HTTPAuthorizationCredentials(scheme="Bearer", credentials=token),
            object()
        )
    assert error.value.status_code == 401


def test_supabase_profile_endpoint_permitted_in_hybrid_only(monkeypatch):
    from app.config import get_settings
    r = req("some-bearer")
    monkeypatch.setattr(get_settings(), "AUTH_PROVIDER", "hybrid")
    assert routes._supabase_bearer(r) == "some-bearer"
    monkeypatch.setattr(get_settings(), "AUTH_PROVIDER", "legacy")
    with pytest.raises(HTTPException) as error:
        routes._supabase_bearer(r)
    assert error.value.status_code == 503
