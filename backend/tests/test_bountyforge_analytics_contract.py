"""Regression tests for the metrics-only BountyForge telemetry contract."""

import pytest
from pathlib import Path
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.database import get_session
from app.middleware.auth import optional_get_current_user
from app.routes import analytics
from app.routes.analytics import _safe_properties
from app.services import admin_analytics


def test_visual_evidence_removes_program_data_and_keeps_bounded_metrics():
    safe = _safe_properties({
        "language": "python",
        "engine": "quick",
        "eventCount": 9,
        "source": "print('must never persist')",
        "stdout": "must never persist",
        "stdin": "secret input",
        "oversized": "x" * 241,
    })

    assert safe == {
        "language": "python",
        "engine": "quick",
        "eventCount": 9,
    }


def test_visual_evidence_keeps_safe_boolean_and_drops_unknown_objects():
    safe = _safe_properties({
        "complete": True,
        "truncated": False,
        "nested": {"source": "not persisted"},
        "list": ["not persisted"],
    })

    assert safe == {"complete": True, "truncated": False}


@pytest.mark.asyncio
async def test_track_route_returns_accepted_and_persists_only_safe_evidence():
    app = FastAPI()
    app.include_router(analytics.router)

    class FakeSession:
        def __init__(self):
            self.added = []

        def add(self, item):
            self.added.append(item)

    session = FakeSession()

    async def session_override():
        yield session

    async def user_override():
        return {"id": "00000000-0000-0000-0000-000000000001"}

    app.dependency_overrides[get_session] = session_override
    app.dependency_overrides[optional_get_current_user] = user_override
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/v1/analytics/track", json={
            "event": "compiler_visual_evidence",
            "properties": {"language": "c", "event_count": 14, "source": "secret", "stdout": "42"},
        })

    assert response.status_code == 202
    assert response.json() == {"accepted": True}
    assert len(session.added) == 1
    assert session.added[0].event_type == "compiler_visual_evidence"
    assert session.added[0].properties == {"language": "c", "event_count": 14}


@pytest.mark.asyncio
async def test_visual_evidence_event_id_is_idempotent_for_reconnect_retries():
    app = FastAPI()
    app.include_router(analytics.router)

    class FakeResult:
        def scalar_one_or_none(self):
            return "already-recorded"

    class FakeSession:
        def __init__(self):
            self.added = []
            self.queries = 0

        def add(self, item):
            self.added.append(item)

        async def execute(self, _query):
            self.queries += 1
            return FakeResult()

    session = FakeSession()

    async def session_override():
        yield session

    async def user_override():
        return {"id": "00000000-0000-0000-0000-000000000001"}

    app.dependency_overrides[get_session] = session_override
    app.dependency_overrides[optional_get_current_user] = user_override
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/v1/analytics/track", json={
            "event": "compiler_visual_evidence",
            "properties": {"event_id": "reconnect-key", "language": "python", "event_count": 18},
        })

    assert response.status_code == 202
    assert response.json() == {"accepted": True, "deduplicated": True}
    assert session.queries == 1
    assert session.added == []


def test_visual_evidence_migration_uses_a_unique_event_key():
    migration = (
        Path(__file__).parents[1]
        / "alembic"
        / "versions"
        / "004_add_visual_evidence_idempotency.py"
    ).read_text()
    assert "CREATE UNIQUE INDEX uq_analytics_visual_evidence_event_key" in migration
    assert "COALESCE(user_id" in migration
    assert "properties->>'event_id'" in migration
    assert "properties ? 'event_id'" in migration


@pytest.mark.asyncio
async def test_compiler_visual_aggregation_reports_operational_rates():
    class ColumnsResult:
        def scalars(self):
            return iter(("event_type", "properties", "created_at"))

    class RowsResult:
        def mappings(self):
            class Mappings:
                def all(self):
                    return [{
                        "language": "python", "engine": "full", "runs": 4,
                        "cache_hits": 3, "worker_failures": 1,
                        "unsupported_constructs": 2, "avg_execution_ms": 180,
                        "avg_event_count": 9,
                    }]
            return Mappings()

    class FakeSession:
        async def execute(self, query, *_args, **_params):
            if "pg_attribute" in str(query):
                return ColumnsResult()
            return RowsResult()

    result = await admin_analytics.compiler_visual(FakeSession(), 7)
    assert result["totals"] == {
        "runs": 4,
        "cache_hits": 3,
        "worker_failures": 1,
        "unsupported_constructs": 2,
    }
    assert result["cache_hit_rate"] == 75.0
    assert result["worker_failure_rate"] == 25.0
    assert result["unsupported_construct_rate"] == 50.0
    assert result["by_language_engine"][0]["language"] == "python"
