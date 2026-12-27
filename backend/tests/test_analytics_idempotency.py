"""Atomic, owner/event-scoped deduplication for consented analytics."""

from pathlib import Path
from unittest.mock import AsyncMock
from uuid import UUID

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
import pytest

from app.services import founder_analytics


class _Result:
    def __init__(self, row_id):
        self.row_id = row_id

    def scalar_one_or_none(self):
        return self.row_id


class _Session:
    def __init__(self, row_id):
        self.row_id = row_id
        self.calls = []

    async def execute(self, statement, params):
        self.calls.append((str(statement), params))
        return _Result(self.row_id)


@pytest.mark.asyncio
@pytest.mark.parametrize("layout", ["legacy", "canonical"])
async def test_keyed_page_insert_uses_atomic_conflict_and_preserves_layout(monkeypatch, layout):
    session = _Session(UUID("00000000-0000-0000-0000-000000000123"))
    monkeypatch.setattr(founder_analytics, "event_layout", AsyncMock(return_value=layout))

    inserted = await founder_analytics.record_page(
        session,
        path="/dashboard",
        user_id=UUID("00000000-0000-0000-0000-000000000001"),
        device="desktop",
        source="direct",
        country="IN",
        idempotency_key=" page-retry-1 ",
    )

    sql, params = session.calls[0]
    assert inserted is True
    assert "ON CONFLICT DO NOTHING RETURNING id" in sql
    assert ("event,path,user_id,meta,timestamp,date,hour" in sql) is (layout == "legacy")
    assert ("event_type,user_id,properties,created_at" in sql) is (layout == "canonical")
    assert '"idempotency_key": "page-retry-1"' in params["meta"]


@pytest.mark.asyncio
async def test_duplicate_key_returns_false_without_second_persisted_event(monkeypatch):
    session = _Session(None)
    monkeypatch.setattr(founder_analytics, "event_layout", AsyncMock(return_value="canonical"))

    inserted = await founder_analytics.record_event(
        session,
        event="lesson_started",
        properties={"path": "/lessons", "lesson_id": "java-1"},
        user_id=UUID("00000000-0000-0000-0000-000000000001"),
        idempotency_key="event-retry-1",
    )

    assert inserted is False
    assert len(session.calls) == 1
    assert "ON CONFLICT DO NOTHING RETURNING id" in session.calls[0][0]
    assert '"idempotency_key": "event-retry-1"' in session.calls[0][1]["props"]


def test_migration_has_owner_event_scoped_partial_indexes():
    migration = (
        Path(__file__).parents[1]
        / "supabase/migrations/20261227120000_analytics_event_idempotency.sql"
    ).read_text()

    assert "uq_analytics_events_legacy_event_user_idempotency" in migration
    assert "uq_analytics_events_canonical_event_user_idempotency" in migration
    assert "COALESCE(user_id, '00000000-0000-0000-0000-000000000000'::uuid)" in migration
    assert "NULLIF(meta->>'idempotency_key', '')" in migration
    assert "NULLIF(properties->>'idempotency_key', '')" in migration


@pytest.mark.asyncio
async def test_journey_signal_propagates_key_to_canonical_event(monkeypatch):
    record_event = AsyncMock(return_value=False)
    monkeypatch.setattr(founder_analytics, "record_event", record_event)

    inserted = await founder_analytics.record_journey_signal(
        object(),
        event=founder_analytics.REPAIR_RETEST_COMPLETED,
        properties={"repair_id": "r1", "attempt_id": "a1"},
        user_id=None,
        analytics_consent="granted",
        idempotency_key="retest-retry-1",
    )

    assert inserted is False
    assert record_event.await_args.kwargs["idempotency_key"] == "retest-retry-1"


@pytest.mark.asyncio
async def test_track_returns_deduplicated_ack_for_a_consented_retry(monkeypatch):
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

    recorded = AsyncMock(side_effect=[True, False])
    monkeypatch.setattr(analytics, "record_event", recorded)
    app.dependency_overrides[get_session] = fake_session
    app.dependency_overrides[optional_get_current_user] = current_user

    payload = {
        "event": "lesson_started",
        "properties": {"lesson_id": "java-1"},
        "analytics_consent": "granted",
        "idempotency_key": "lesson-retry-1",
    }
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        first = await client.post("/api/v1/analytics/track", json=payload)
        second = await client.post("/api/v1/analytics/track", json=payload)

    assert first.json() == {"accepted": True, "deduplicated": False}
    assert second.json() == {"accepted": True, "deduplicated": True}
    assert recorded.await_count == 2
    assert all(call.kwargs["idempotency_key"] == "lesson-retry-1" for call in recorded.await_args_list)
