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
