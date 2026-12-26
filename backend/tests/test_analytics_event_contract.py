"""Frontend analytics payloads must be accepted by the telemetry route."""

from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.routes.analytics import PageViewEvent


def test_learning_event_payload_accepts_properties_without_a_page_path():
    payload = PageViewEvent(
        event="lesson_started",
        properties={"lesson_id": "variables_basics", "code_length": 12},
        timestamp="2026-12-26T00:00:00Z",
    )

    assert payload.event == "lesson_started"
    assert payload.path == ""
    assert payload.properties["lesson_id"] == "variables_basics"


def test_page_view_payload_keeps_path_contract():
    payload = PageViewEvent(event="page_view", path="/dashboard", analytics_consent="granted")
    assert payload.path == "/dashboard"
    assert payload.analytics_consent == "granted"


@pytest.mark.asyncio
async def test_telemetry_requires_explicit_analytics_consent(monkeypatch):
    from app.database import get_session
    from app.middleware.auth import optional_get_current_user
    from app.routes import analytics

    app = FastAPI()
    app.include_router(analytics.router)
    session = object()

    async def fake_session():
        yield session

    async def anonymous():
        return None

    recorded = AsyncMock()
    monkeypatch.setattr(analytics, "record_page", recorded)
    app.dependency_overrides[get_session] = fake_session
    app.dependency_overrides[optional_get_current_user] = anonymous
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        denied = await client.post("/api/v1/analytics/track", json={"event": "page_view", "path": "/dashboard"})
        accepted = await client.post("/api/v1/analytics/track", json={
            "event": "page_view", "path": "/dashboard", "analytics_consent": "granted",
        })
    assert denied.json() == {"accepted": False}
    assert accepted.json() == {"accepted": True}
    recorded.assert_awaited_once()
