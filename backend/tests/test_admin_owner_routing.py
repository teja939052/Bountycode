"""Only the pinned owner using a live Google session can receive admin flags."""
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.middleware import auth
from app.services import supabase_identity


def user(email="owner@example.edu"):
    return SimpleNamespace(id=uuid4(), email=email, name="Student", plan="lifetime",
                           uid=None, honor=0, created_at=None, supabase_auth_user_id=uuid4())


@pytest.mark.asyncio
async def test_owner_requires_both_pins_and_google_session(monkeypatch):
    owner = user()
    monkeypatch.setattr(auth.settings, "ADMIN_USER_ID", str(owner.id))
    monkeypatch.setattr(auth.settings, "ADMIN_EMAILS", " OWNER@example.edu ")
    claims = {"sub": str(owner.supabase_auth_user_id), "amr": [{"method": "oauth"}]}
    monkeypatch.setattr(supabase_identity, "verified_claims", AsyncMock(return_value=claims))
    check = AsyncMock(return_value=True)
    monkeypatch.setattr(auth, "_verified_founder_google_session", check)
    assert auth._finalize_user(owner)["is_admin"] is False
    assert (await auth._finalize_supabase_user(owner, "token"))["is_admin"] is True
    check.assert_awaited_once_with(owner, claims)
    assert (await auth._finalize_supabase_user(user(), "token"))["is_admin"] is False
    monkeypatch.setattr(auth.settings, "ADMIN_EMAILS", "other@example.edu")
    assert (await auth._finalize_supabase_user(owner, "token"))["is_admin"] is False
    monkeypatch.setattr(auth.settings, "ADMIN_EMAILS", owner.email)
    monkeypatch.setattr(auth.settings, "ADMIN_USER_ID", "invalid")
    assert (await auth._finalize_supabase_user(owner, "token"))["is_admin"] is False


@pytest.mark.asyncio
async def test_legacy_cached_roles_never_grant_admin(monkeypatch):
    from fastapi import Request
    from fastapi.security import HTTPAuthorizationCredentials
    owner = user()
    monkeypatch.setattr(auth.settings, "ADMIN_USER_ID", str(owner.id))
    monkeypatch.setattr(auth.settings, "ADMIN_EMAILS", owner.email)
    monkeypatch.setattr(auth.settings, "AUTH_PROVIDER", "legacy")
    monkeypatch.setattr(auth, "decode_token", lambda _: {"type": "access", "user_id": str(owner.id)})
    monkeypatch.setattr(auth.cache, "get", AsyncMock(return_value={
        "id": str(owner.id), "email": owner.email, "is_admin": True, "role": "admin",
    }))
    request = Request({"type": "http", "headers": []})
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="legacy")
    profile = await auth.get_current_user(request, credentials, object())
    assert profile["is_admin"] is False
    assert profile["role"] is None
