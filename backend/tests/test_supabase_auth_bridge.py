"""Supabase identity boundary regression tests; no live credentials or calls."""
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import HTTPException
from jose import jwt

from app.services import supabase_identity as auth


@pytest.fixture(autouse=True)
def configure(monkeypatch):
    monkeypatch.setattr(auth.settings, "SUPABASE_AUTH_URL", "https://test.supabase.co")
    monkeypatch.setattr(auth.settings, "SUPABASE_PUBLISHABLE_KEY", "sb_publishable_test_only")
    auth._verified_cache.clear()
    auth._jwks_cache.update({"until": 0, "keys": []})


def token(subject, *, role="authenticated", audience="authenticated", issuer=None):
    return jwt.encode({
        "iss": issuer or "https://test.supabase.co/auth/v1",
        "aud": audience,
        "sub": str(subject),
        "role": role,
        "email": "learner@example.edu",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=15),
    }, "mock-secret-only", algorithm="HS256")


@pytest.mark.asyncio
async def test_legacy_symmetric_jwt_uses_supabase_introspection(monkeypatch):
    subject = uuid4()
    fetch = AsyncMock(return_value={"id": str(subject), "email": "learner@example.edu"})
    monkeypatch.setattr(auth, "_fetch_identity", fetch)
    claims = await auth.verified_claims(token(subject))
    assert claims["sub"] == str(subject)
    fetch.assert_awaited_once()


@pytest.mark.asyncio
async def test_introspection_subject_mismatch_is_rejected(monkeypatch):
    monkeypatch.setattr(auth, "_fetch_identity", AsyncMock(return_value={"id": str(uuid4())}))
    with pytest.raises(HTTPException) as exc:
        await auth.verified_claims(token(uuid4()))
    assert exc.value.status_code == 401


@pytest.mark.asyncio
@pytest.mark.parametrize("overrides", [
    {"role": "service_role"},
    {"audience": "anon"},
    {"issuer": "https://attacker.invalid/auth/v1"},
])
async def test_untrusted_supabase_claims_rejected(monkeypatch, overrides):
    subject = uuid4()
    monkeypatch.setattr(auth, "_fetch_identity", AsyncMock(return_value={"id": str(subject)}))
    with pytest.raises(HTTPException) as exc:
        await auth.verified_claims(token(subject, **overrides))
    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_existing_app_user_email_mismatch_rejected(monkeypatch):
    subject = uuid4()
    monkeypatch.setattr(auth, "verified_claims", AsyncMock(return_value={
        "sub": str(subject), "email": "changed@example.edu"
    }))
    db_user = type("UserStub", (), {"email": "learner@example.edu"})()
    result = type("ResultStub", (), {"scalar_one_or_none": lambda self: db_user})()
    session = type("SessionStub", (), {
        "execute": AsyncMock(return_value=result)
    })()
    with pytest.raises(HTTPException) as exc:
        await auth.current_app_user(session, "valid-token")
    assert exc.value.status_code == 409
    assert exc.value.detail == "ACCOUNT_EMAIL_SYNC_REQUIRED"
