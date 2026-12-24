from unittest.mock import AsyncMock
import pytest
from fastapi import HTTPException
from app.routes import health
from app.services.health_checker import HealthChecker
from app import database

@pytest.mark.asyncio
async def test_readiness_is_truthful(monkeypatch):
    monkeypatch.setattr(health,"ping_db",AsyncMock(return_value=True))
    assert await health.readiness()=={"ready":True}
    monkeypatch.setattr(health,"ping_db",AsyncMock(return_value=False))
    with pytest.raises(HTTPException) as exc:
        await health.readiness()
    assert exc.value.status_code==503
    monkeypatch.setattr(health,"ping_db",AsyncMock(side_effect=RuntimeError("private connection details")))
    with pytest.raises(HTTPException) as exc:
        await health.readiness()
    assert exc.value.status_code==503 and "private" not in exc.value.detail

@pytest.mark.asyncio
async def test_failed_database_probe_is_unhealthy(monkeypatch):
    monkeypatch.setattr(database,"ping_db",AsyncMock(return_value=False))
    assert (await HealthChecker().check_database())["status"]=="unhealthy"


@pytest.mark.asyncio
async def test_rejected_credentials_stop_startup_without_retry(monkeypatch):
    from asyncpg.exceptions import InvalidPasswordError
    from app import main

    initialize = AsyncMock(side_effect=InvalidPasswordError("private credentials"))
    monkeypatch.setattr(main, "init_db", initialize)
    for name in ("close_db", "close_job_queue", "close_code_execution_worker", "close_http_client"):
        monkeypatch.setattr(main, name, AsyncMock())
    with pytest.raises(RuntimeError, match="SUPABASE_DB_URL") as exc:
        async with main.lifespan(main.app):
            pytest.fail("An unauthenticated database cannot serve traffic")
    assert "private credentials" not in str(exc.value)
    initialize.assert_awaited_once()


@pytest.mark.asyncio
async def test_startup_retries_transient_outage_without_scanning_catalog(monkeypatch):
    from app import main
    from app.services import question_store
    import httpx

    initialize = AsyncMock(side_effect=[ConnectionError(), None])
    scan = AsyncMock()
    monkeypatch.setattr(main, "init_db", initialize)
    monkeypatch.setattr(question_store, "count_trusted_questions", scan)
    for name in ("init_cache", "init_feature_flags", "run_migrations", "ping_db",
                 "init_job_queue", "init_code_execution_worker", "_analytics_rollup_worker",
                 "close_db", "close_job_queue", "close_code_execution_worker", "close_http_client"):
        monkeypatch.setattr(main, name, AsyncMock())
    async with main.lifespan(main.app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app),
                                     base_url="http://test") as client:
            response = await client.get("/api/v1/health/live")
        assert response.status_code == 200
        assert response.json()["alive"] is True
    assert initialize.await_count == 2
    main.ping_db.assert_not_awaited()
    scan.assert_not_awaited()
