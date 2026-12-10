"""Founder authentication never depends on BountyCode TOTP."""
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.middleware import auth


@pytest.mark.asyncio
@pytest.mark.parametrize("methods,valid", [
    (["oauth"], True), (["password"], False), (["recovery"], False),
    (["magiclink"], False), (["oauth", "password"], False),
    (["oauth", "totp"], True), ([], False),
])
async def test_live_session_requires_oauth_not_password(monkeypatch, methods, valid):
    owner = SimpleNamespace(id=uuid4(), email="owner@example.edu", supabase_auth_user_id=uuid4())
    claims = {"session_id": str(uuid4()), "sub": str(owner.supabase_auth_user_id),
              "email": owner.email, "aal": "aal1",
              "amr": [{"method": method} for method in methods]}
    result = MagicMock()
    result.scalar.return_value = True
    db = MagicMock()
    db.execute = AsyncMock(return_value=result)
    context = MagicMock()
    context.__aenter__ = AsyncMock(return_value=db)
    context.__aexit__ = AsyncMock(return_value=False)
    monkeypatch.setattr(auth, "get_session_factory", lambda: lambda: context)
    assert await auth._verified_founder_google_session(owner, claims) is valid
    if valid:
        db.execute.assert_awaited_once()
        result.scalar.return_value = False
        assert await auth._verified_founder_google_session(owner, claims) is False
    else:
        db.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_nonowner_role_denied():
    with pytest.raises(HTTPException) as error:
        await auth.require_admin(user={"is_admin": False, "role": None, "plan": "lifetime"})
    assert error.value.status_code == 403
    assert (await auth.require_admin(user={"is_admin": True, "role": "admin"}))["is_admin"]
