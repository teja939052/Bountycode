"""Canonical PostgreSQL authentication contract tests.

The former version of this module called the removed MongoDB ``users_collection``
API. These tests exercise the current FastAPI routes against PostgreSQL when
``BOUNTYCODE_TEST_DATABASE_URL`` is provided by disposable CI.
"""

import os
from uuid import uuid4

import asyncpg
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.database import _build_database_url
from app.main import app
from app.middleware.rate_limiter import clear_login_attempts


pytestmark = pytest.mark.skipif(
    not os.getenv("BOUNTYCODE_TEST_DATABASE_URL"),
    reason="Canonical auth contracts require disposable PostgreSQL",
)


@pytest.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as value:
        yield value


@pytest_asyncio.fixture(scope="module", autouse=True)
async def cleanup_auth_users_after_module():
    """Remove the module's disposable users only after all requests finish.

    FastAPI may finish the response body before the dependency's session
    cleanup has returned its connection to the pool.  Deleting after every
    test can therefore race the next request and poison a pooled asyncpg
    connection.  The database itself is disposable in CI, so one independent
    cleanup after the module gives isolation without creating that race.
    """
    yield
    database_url = _build_database_url().replace(
        "postgresql+asyncpg://", "postgresql://", 1
    )
    connection = await asyncpg.connect(database_url)
    try:
        await connection.execute(
            "DELETE FROM users WHERE email LIKE $1",
            "auth-p0e-%@example.com",
        )
    finally:
        await connection.close()


@pytest.fixture
async def email_for_test():
    marker = f"auth-p0e-{uuid4().hex}"

    def make(suffix: str = "user") -> str:
        return f"{marker}-{suffix}@example.com"

    yield make


async def register(client: AsyncClient, email: str, name: str = "Test User"):
    return await client.post(
        "/api/v1/auth/register",
        json={"email": email, "name": name, "password": "SecurePass123!"},
    )


@pytest.mark.asyncio
async def test_register_persists_a_postgres_user(client, email_for_test):
    response = await register(client, email_for_test())

    assert response.status_code == 200
    data = response.json()
    assert data["user"]["email"] == email_for_test()
    assert data["user"]["plan"] == "free"
    assert data["token"]


@pytest.mark.asyncio
async def test_register_rejects_duplicate_email(client, email_for_test):
    email = email_for_test("duplicate")
    assert (await register(client, email)).status_code == 200

    response = await register(client, email, "Second User")

    assert response.status_code == 400
    assert response.json()["detail"] == "Email already registered"


@pytest.mark.asyncio
async def test_login_returns_a_server_signed_session(client, email_for_test):
    email = email_for_test("login")
    assert (await register(client, email)).status_code == 200

    response = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "SecurePass123!"},
    )

    assert response.status_code == 200
    assert response.json()["user"]["email"] == email
    assert response.json()["token"]
    assert "pp_access_token" in response.cookies


@pytest.mark.asyncio
async def test_login_rejects_invalid_credentials(client, email_for_test):
    email = email_for_test("invalid")
    assert (await register(client, email)).status_code == 200

    response = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "WrongPassword123!"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


@pytest.mark.asyncio
async def test_me_reads_the_authenticated_postgres_user(client, email_for_test):
    email = email_for_test("me")
    registration = await register(client, email)
    token = registration.json()["token"]

    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["email"] == email
    assert response.json()["name"] == "Test User"
    assert "usage" in response.json()


@pytest.mark.asyncio
async def test_logout_clears_the_access_cookie(client, email_for_test):
    email = email_for_test("logout")
    registration = await register(client, email)
    token = registration.json()["token"]

    response = await client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json() == {"message": "Logged out"}
    assert "pp_access_token=" in response.headers.get("set-cookie", "")


@pytest.mark.asyncio
async def test_login_lockout_is_server_enforced(client, email_for_test):
    email = email_for_test("lockout")
    assert (await register(client, email)).status_code == 200
    clear_login_attempts(email)

    responses = []
    for index in range(6):
        responses.append(await client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": f"WrongPassword{index}!"},
        ))

    assert responses[-1].status_code == 429


@pytest.mark.asyncio
async def test_health_reports_database_backed_service(client):
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"]
    assert "version" in response.json()


@pytest.mark.asyncio
async def test_protected_routes_reject_missing_auth(client):
    assert (await client.get("/api/v1/questions/browse")).status_code == 401
    assert (await client.get("/api/v1/gamification/profile")).status_code == 401


@pytest.mark.asyncio
async def test_protected_route_accepts_a_valid_bearer_token(client, email_for_test):
    email = email_for_test("protected")
    registration = await register(client, email)

    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {registration.json()['token']}"},
    )

    assert response.status_code == 200
    assert response.json()["email"] == email
