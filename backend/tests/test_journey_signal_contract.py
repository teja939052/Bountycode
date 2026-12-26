"""Consent and reconciliation contracts for the canonical journey telemetry."""

from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.services import founder_analytics


def test_repair_retest_signal_keeps_only_opaque_identifiers():
    normalized = founder_analytics.normalize_journey_signal(
        founder_analytics.REPAIR_RETEST_COMPLETED,
        {"repair_id": " repair-1 ", "attempt_id": "attempt-1", "passed": True},
    )

    assert normalized == {
        "repair_id": "repair-1",
        "attempt_id": "attempt-1",
        "journey_signal_version": "v1",
    }


def test_repair_retest_signal_rejects_missing_identity():
    assert founder_analytics.normalize_journey_signal(
        founder_analytics.REPAIR_RETEST_COMPLETED,
        {"repair_id": "repair-1"},
    ) is None


@pytest.mark.asyncio
async def test_journey_signal_requires_consent_and_reuses_event_ledger(monkeypatch):
    record_event = AsyncMock()
    monkeypatch.setattr(founder_analytics, "record_event", record_event)

    assert not await founder_analytics.record_journey_signal(
        object(),
        event=founder_analytics.REPAIR_RETEST_COMPLETED,
        properties={"repair_id": "r1", "attempt_id": "a1"},
        user_id=None,
        analytics_consent=None,
    )
    record_event.assert_not_awaited()

    assert await founder_analytics.record_journey_signal(
        object(),
        event=founder_analytics.REPAIR_RETEST_COMPLETED,
        properties={"repair_id": "r1", "attempt_id": "a1", "passed": True},
        user_id=None,
        analytics_consent="granted",
    )
    record_event.assert_awaited_once()
    assert record_event.await_args.kwargs["properties"] == {
        "repair_id": "r1",
        "attempt_id": "a1",
        "journey_signal_version": "v1",
    }


@pytest.mark.parametrize(
    ("server", "observed", "status", "difference"),
    [(3, 3, "matched", 0), (3, 2, "needs_reconciliation", 1)],
)
def test_reconciliation_keeps_server_count_authoritative(server, observed, status, difference):
    result = founder_analytics.reconcile_journey_signal_counts(server, observed)

    assert result["server_authoritative_retests"] == server
    assert result["repair_retest_completed_observed"] == observed
    assert result["status"] == status
    assert result["difference"] == difference
    assert result["consent_required"] is True


@pytest.mark.asyncio
async def test_analytics_route_persists_signal_only_after_explicit_consent(monkeypatch):
    from app.database import get_session
    from app.middleware.auth import optional_get_current_user
    from app.routes import analytics

    app = FastAPI()
    app.include_router(analytics.router)
    session = object()

    async def fake_session():
        yield session

    async def current_user():
        return {"id": "00000000-0000-0000-0000-000000000001"}

    recorded = AsyncMock(return_value=True)
    monkeypatch.setattr(analytics, "record_journey_signal", recorded)
    app.dependency_overrides[get_session] = fake_session
    app.dependency_overrides[optional_get_current_user] = current_user

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        denied = await client.post(
            "/api/v1/analytics/track",
            json={
                "event": founder_analytics.REPAIR_RETEST_COMPLETED,
                "properties": {"repair_id": "r1", "attempt_id": "a1"},
            },
        )
        accepted = await client.post(
            "/api/v1/analytics/track",
            json={
                "event": founder_analytics.REPAIR_RETEST_COMPLETED,
                "properties": {"repair_id": "r1", "attempt_id": "a1"},
                "analytics_consent": "granted",
            },
        )

    assert denied.json() == {"accepted": False}
    assert accepted.json() == {"accepted": True}
    recorded.assert_awaited_once()
