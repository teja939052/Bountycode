"""Launch OAuth security regressions using a fake provider, no live credentials."""
import base64
import hashlib
from types import SimpleNamespace
from unittest.mock import AsyncMock
from urllib.parse import urlparse, parse_qs
from uuid import uuid4

import pytest
from starlette.requests import Request
from app.routes import auth
from app import database


@pytest.fixture(autouse=True)
def configure(monkeypatch):
    monkeypatch.setattr(auth.settings, "GOOGLE_CLIENT_ID", "test-client")
    monkeypatch.setattr(auth.settings, "GOOGLE_CLIENT_SECRET", "test-secret")
    monkeypatch.setattr(auth.settings, "CORS_ORIGINS", "https://preview.example")
    monkeypatch.setattr(auth.settings, "GOOGLE_REDIRECT_URI", "https://preview.example/api/v1/auth/google/callback")
    monkeypatch.setattr(auth.settings, "APP_ENVIRONMENT", "production")


def request(query, cookie=""):
    return Request({"type": "http", "method": "GET", "path": "/api/v1/auth/google/callback",
                    "query_string": query.encode(), "headers": [(b"cookie", cookie.encode())]})


@pytest.mark.asyncio
async def test_login_binds_state_and_pkce():
    response = await auth.google_login()
    params = parse_qs(urlparse(response.headers["location"]).query)
    cookie = response.headers["set-cookie"]
    value = cookie.split(";", 1)[0].split("=", 1)[1]
    state, verifier = value.split(".")
    assert params["state"] == [state]
    expected = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    assert params["code_challenge"] == [expected]
    assert params["code_challenge_method"] == ["S256"]
    assert "HttpOnly" in cookie and "Secure" in cookie
    assert "Max-Age=600" in cookie


@pytest.mark.asyncio
async def test_mismatched_state_rejected_before_provider(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("provider contacted for invalid state")
    monkeypatch.setattr(auth.httpx, "AsyncClient", forbidden)
    response = await auth.google_callback(request("code=c&state=other", "bc_google_oauth=state.verifier"), AsyncMock())
    assert response.headers["location"].endswith("oauth=invalid_state")


@pytest.mark.parametrize("verified,existing,expected", [
    (False, False, "oauth=unverified_email"),
    (True, True, "oauth=existing_account"),
    (True, False, "/dashboard"),
])
@pytest.mark.asyncio
async def test_callback_verified_identity_and_cookies(monkeypatch, verified, existing, expected):
    user = SimpleNamespace(id=uuid4())
    def reply(data):
        return SimpleNamespace(json=lambda: data, raise_for_status=lambda: None)
    client = SimpleNamespace(post=AsyncMock(return_value=reply({"access_token":"provider-token"})),
                             get=AsyncMock(return_value=reply({"sub":"subject","email":"student@gmail.com","email_verified":verified})))
    context = AsyncMock()
    context.__aenter__.return_value = client
    monkeypatch.setattr(auth.httpx, "AsyncClient", lambda **kwargs: context)
    service = SimpleNamespace(get_user_by_google_id=AsyncMock(return_value=None),
                              get_user_by_email=AsyncMock(return_value=user if existing else None),
                              create_user=AsyncMock(return_value=(user,True)),
                              set_refresh_jti=AsyncMock())
    monkeypatch.setattr(auth, "PostgresAuthService", lambda session: service)
    monkeypatch.setattr(auth, "hash_password", lambda raw: "hashed-random-password")
    monkeypatch.setattr(auth, "create_access_token", lambda uid, session_id: "access-jwt")
    monkeypatch.setattr(auth, "create_refresh_token", lambda uid: ("refresh-jwt","jti"))
    session = AsyncMock()
    response = await auth.google_callback(request("code=c&state=state", "bc_google_oauth=state.verifier"),session)
    assert response.headers["location"].endswith(expected)
    assert client.post.call_args.kwargs["data"]["code_verifier"] == "verifier"
    if expected == "/dashboard":
        assert service.create_user.call_args.kwargs["password_hash"] == "hashed-random-password"
        cookies = [v.decode() for k,v in response.raw_headers if k == b"set-cookie"]
        assert any(c.startswith("pp_token=access-jwt") for c in cookies)
        assert any(c.startswith("pp_refresh_token=refresh-jwt") for c in cookies)
        session.commit.assert_awaited_once()
    else:
        service.create_user.assert_not_awaited()
        service.set_refresh_jti.assert_not_awaited()


def test_plain_supabase_url_normalized(monkeypatch):
    monkeypatch.setattr(database,"SUPABASE_DB_URL","postgresql://example:secret@pooler.supabase.com:5432/postgres")
    assert database._build_database_url().startswith("postgresql+asyncpg://")


def test_production_database_url_required(monkeypatch):
    monkeypatch.setattr(database.settings, "APP_ENVIRONMENT", "production")
    monkeypatch.setattr(database, "SUPABASE_DB_URL", None)
    with pytest.raises(RuntimeError, match="SUPABASE_DB_URL"):
        database._build_database_url()


@pytest.mark.asyncio
async def test_production_startup_only_checks_database(monkeypatch):
    monkeypatch.setattr(database.settings, "APP_ENVIRONMENT", "production")
    conn = AsyncMock()
    context = AsyncMock()
    context.__aenter__.return_value = conn
    engine = SimpleNamespace(connect=lambda: context, begin=lambda: pytest.fail("production startup attempted DDL"))
    monkeypatch.setattr(database, "get_engine", lambda: engine)
    await database.init_db()
    conn.execute.assert_awaited_once()
    assert str(conn.execute.call_args.args[0]) == "SELECT 1"
    conn.run_sync.assert_not_awaited()
