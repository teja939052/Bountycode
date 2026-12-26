"""MFA enforcement is server-side, and rollout remains opt-in until enrolled."""
from unittest.mock import AsyncMock
from fastapi import HTTPException, Request
import pytest

from app.middleware import auth as authorization
from app.services import supabase_identity


def authenticated_request():
    return Request({
        "type": "http",
        "method": "GET",
        "path": "/api/v1/analytics/admin/overview",
        "headers": [(b"authorization", b"Bearer example-verified-token")],
        "query_string": b"",
        "scheme": "https",
        "client": ("127.0.0.1", 49999),
        "server": ("test", 443),
    })


@pytest.mark.asyncio
async def test_owner_mfa_gate_denies_aal1_when_enabled(monkeypatch):
    monkeypatch.setattr(authorization.settings, "ADMIN_REQUIRE_MFA", True)
    verifier = AsyncMock(return_value={"aal": "aal1"})
    monkeypatch.setattr(supabase_identity, "verified_claims", verifier)
    with pytest.raises(HTTPException) as error:
        await authorization.require_admin(
            user={"role": "admin", "is_admin": True},
            request=authenticated_request(),
        )
    assert error.value.status_code == 403
    verifier.assert_awaited_once_with("example-verified-token")


@pytest.mark.asyncio
async def test_owner_mfa_gate_allows_verified_aal2(monkeypatch):
    monkeypatch.setattr(authorization.settings, "ADMIN_REQUIRE_MFA", True)
    verifier = AsyncMock(return_value={"aal": "aal2"})
    monkeypatch.setattr(supabase_identity, "verified_claims", verifier)
    monkeypatch.setattr(
        authorization, "_verified_admin_session_is_live", AsyncMock(return_value=True)
    )
    owner = {"role": "admin", "is_admin": True}
    request = authenticated_request()
    request.scope["headers"].append(
        (b"cookie", f"{authorization.COOKIE_NAME}=older-cookie".encode())
    )
    assert await authorization.require_admin(
        user=owner, request=request
    ) is owner
    verifier.assert_awaited_once_with("example-verified-token")


@pytest.mark.asyncio
async def test_owner_mfa_does_not_override_admin_role(monkeypatch):
    monkeypatch.setattr(authorization.settings, "ADMIN_REQUIRE_MFA", True)
    verifier = AsyncMock(return_value={"aal": "aal2"})
    monkeypatch.setattr(supabase_identity, "verified_claims", verifier)
    with pytest.raises(HTTPException) as error:
        await authorization.require_admin(
            user={"role": "student", "is_admin": False, "plan": "lifetime"},
            request=authenticated_request(),
        )
    assert error.value.status_code == 403
    verifier.assert_not_awaited()


@pytest.mark.asyncio
async def test_mfa_rollout_defaults_do_not_break_existing_owner(monkeypatch):
    monkeypatch.setattr(authorization.settings, "ADMIN_REQUIRE_MFA", False)
    owner = {"role": "admin", "is_admin": True}
    assert await authorization.require_admin(user=owner) is owner


@pytest.mark.asyncio
async def test_owner_mfa_denies_aal2_after_session_revoked(monkeypatch):
    monkeypatch.setattr(authorization.settings, "ADMIN_REQUIRE_MFA", True)
    monkeypatch.setattr(
        supabase_identity, "verified_claims",
        AsyncMock(return_value={"aal": "aal2"}),
    )
    monkeypatch.setattr(
        authorization, "_verified_admin_session_is_live",
        AsyncMock(return_value=False),
    )
    with pytest.raises(HTTPException) as error:
        await authorization.require_admin(
            user={"role": "admin", "is_admin": True},
            request=authenticated_request(),
        )
    assert error.value.status_code == 401


@pytest.mark.asyncio
async def test_admin_session_rejects_missing_session_id_without_database(monkeypatch):
    from app.middleware.auth import _verified_admin_session_is_live
    assert not await _verified_admin_session_is_live({
        "aal": "aal2", "sub": "00000000-0000-4000-8000-000000000001"
    })
