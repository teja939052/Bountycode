"""Admin API authorization and founder analytics integration; no live credentials."""
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.database import get_session_no_commit
from app.middleware.auth import get_current_user
from app.routes import analytics_admin
from app.services.founder_analytics import clean_page, _ratio


def test_page_view_allowlist_strips_parameters_and_blocks_private_routes():
    assert clean_page("/prepare", "companies") == "/prepare/companies"
    assert clean_page("/lessons/student-identifier?token=sensitive") == "/lessons"
    assert clean_page("/admin") is None
    assert clean_page("/reset-password/secret") is None
    assert clean_page("//untrusted.example") is None


def test_founder_metric_ratios_are_null_when_the_denominator_is_missing():
    assert _ratio(3, 10) == 0.3
    assert _ratio(3, 0) is None
    assert _ratio(None, 10) is None


@pytest.mark.asyncio
async def test_founder_analytics_require_server_derived_admin(monkeypatch):
    app = FastAPI()
    app.include_router(analytics_admin.router)

    async def empty_session():
        yield object()

    app.dependency_overrides[get_session_no_commit] = empty_session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for claims in (
            {"id": "test", "role": "admin", "is_admin": False},
            {"id": "test", "role": None, "is_admin": True},
            {"id": "test", "role": None, "is_admin": False},
        ):
            async def student():
                return claims
            app.dependency_overrides[get_current_user] = student
            denied = await client.get("/api/v1/analytics/admin/overview")
            assert denied.status_code == 403

        async def owner():
            return {"id": "test", "role": "admin", "is_admin": True}
        app.dependency_overrides[get_current_user] = owner
        overview = AsyncMock(return_value={"metrics": {"registered_users": 32}, "daily": []})
        monkeypatch.setattr(analytics_admin, "founder_overview", overview)
        allowed = await client.get("/api/v1/analytics/admin/overview?days=30")
        assert allowed.status_code == 200
        assert allowed.headers["cache-control"] == "private, no-store"
        assert allowed.json()["metrics"]["registered_users"] == 32
        overview.assert_awaited_once()

        invalid_window = await client.get("/api/v1/analytics/admin/overview?days=999")
        assert invalid_window.status_code == 422
