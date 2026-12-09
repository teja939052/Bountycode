"""Owner role mapping is server-side and login sends the role on the first response."""
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import Request, Response
from fastapi.security import HTTPAuthorizationCredentials

from app.middleware import auth
from app.routes import auth as auth_routes
from app.models.user import UserLogin


def user(id=None, email="student@example.edu", plan="free"):
    return SimpleNamespace(id=id or uuid4(), email=email, name="Student", plan=plan,
                           uid=None, honor=0, created_at=None)


def test_configured_owner_uuid_is_authorized_without_plan_escalation(monkeypatch):
    owner = user()
    monkeypatch.setattr(auth.settings, "ADMIN_USER_ID", str(owner.id))
    monkeypatch.setattr(auth.settings, "ADMIN_EMAILS", "")
    assert auth._finalize_user(owner)["is_admin"] is True
    assert auth._finalize_user(owner)["role"] == "admin"
    other = user(plan="lifetime")
    assert auth._finalize_user(other)["is_admin"] is False


def test_invalid_owner_id_never_grants_privileges(monkeypatch):
    monkeypatch.setattr(auth.settings, "ADMIN_USER_ID", "any")
    monkeypatch.setattr(auth.settings, "ADMIN_EMAILS", "")
    assert auth._finalize_user(user(plan="pro"))["is_admin"] is False


def test_admin_email_allowlist_is_normalized(monkeypatch):
    owner = user(email="Owner@Example.edu")
    monkeypatch.setattr(auth.settings, "ADMIN_USER_ID", "")
    monkeypatch.setattr(auth.settings, "ADMIN_EMAILS", " owner@example.edu ,other@example.edu ")
    assert auth._finalize_user(owner)["is_admin"] is True
    assert auth._finalize_user(user())["is_admin"] is False


@pytest.mark.asyncio
async def test_login_returns_admin_flags_immediately(monkeypatch):
    owner = user()
    monkeypatch.setattr(auth.settings, "ADMIN_USER_ID", str(owner.id))
    monkeypatch.setattr(auth.settings, "ADMIN_EMAILS", "")

    service = SimpleNamespace(get_user_by_email=AsyncMock(return_value=owner),
                              set_refresh_jti=AsyncMock())
    owner.password_hash = "dummy-hash"
    monkeypatch.setattr(auth_routes, "PostgresAuthService", lambda _: service)
    monkeypatch.setattr(auth_routes, "verify_password", lambda password, hashed: True)
    monkeypatch.setattr(auth_routes, "check_login_rate_limit", lambda _: None)
    monkeypatch.setattr(auth_routes, "clear_login_attempts", lambda _: None)
    monkeypatch.setattr(auth_routes, "create_access_token", lambda _: "test-access")
    monkeypatch.setattr(auth_routes, "create_refresh_token", lambda _: ("test-refresh", "test-jti"))
    monkeypatch.setattr(auth_routes, "set_auth_cookie", lambda *args, **kwargs: None)
    monkeypatch.setattr(auth_routes, "log_audit", AsyncMock())
    monkeypatch.setattr(auth_routes.settings, "AUTH_PROVIDER", "legacy")

    request = Request({"type": "http", "method": "POST", "scheme": "https",
                       "path": "/api/v1/auth/login", "query_string": b"",
                       "headers": [], "client": ("127.0.0.1", 4321), "server": ("test", 443)})
    result = await auth_routes.login(
        UserLogin(email=owner.email, password="ExamplePass123!"),
        Response(), request, object()
    )
    assert result["user"]["id"] == str(owner.id)
    assert result["user"]["role"] == "admin"
    assert result["user"]["is_admin"] is True
    assert result["user"]["password_hash"] is None


@pytest.mark.asyncio
async def test_cached_student_role_is_recalculated_for_server_pinned_owner(monkeypatch):
    owner = user()
    monkeypatch.setattr(auth.settings, "ADMIN_USER_ID", str(owner.id))
    monkeypatch.setattr(auth.settings, "ADMIN_EMAILS", "")
    monkeypatch.setattr(auth.settings, "AUTH_PROVIDER", "legacy")
    monkeypatch.setattr(auth, "decode_token", lambda token: {"type": "access", "user_id": str(owner.id)})
    monkeypatch.setattr(auth.cache, "get", AsyncMock(return_value={
        "id": str(owner.id), "email": owner.email, "is_admin": False, "role": None,
    }))
    request = Request({"type": "http", "method": "GET", "scheme": "https",
                       "path": "/api/v1/auth/me", "query_string": b"", "headers": [],
                       "client": ("127.0.0.1", 4321), "server": ("test", 443)})
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="test-access")
    result = await auth.get_current_user(request, credentials, object())
    assert result["is_admin"] is True
    assert result["role"] == "admin"


def test_only_pinned_owner_can_link_verified_gmail_with_google(monkeypatch):
    monkeypatch.setattr(auth.settings, "ADMIN_USER_ID", str(uuid4()))
    owner = user()
    owner.google_id = None

    # An ordinary student's matching Gmail address is insufficient.
    assert auth_routes._can_link_pinned_google_owner(owner, owner.email) is False

    monkeypatch.setattr(auth.settings, "ADMIN_USER_ID", str(owner.id))
    owner.email = "sridevi72901@gmail.com"
    assert auth_routes._can_link_pinned_google_owner(owner, owner.email) is True

    # Never link a different provider identity, another email or another user.
    assert auth_routes._can_link_pinned_google_owner(owner, "different@gmail.com") is False
    assert auth_routes._can_link_pinned_google_owner(owner, "sridevi72901@example.com") is False
    owner.google_id = "already-linked-google-subject"
    assert auth_routes._can_link_pinned_google_owner(owner, owner.email) is False

    # An invalid pin fails closed.
    owner.google_id = None
    monkeypatch.setattr(auth.settings, "ADMIN_USER_ID", "invalid-uuid")
    assert auth_routes._can_link_pinned_google_owner(owner, owner.email) is False
