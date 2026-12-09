"""Google provider OAuth no longer belongs to FastAPI.

Password-only legacy sessions remain available during staged Supabase migration.
"""
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.routes import auth
from app import database


def test_legacy_google_routes_are_removed():
    paths = {route.path for route in auth.router.routes}
    assert "/api/v1/auth/google" not in paths
    assert "/api/v1/auth/google/callback" not in paths
    assert "/api/v1/auth/supabase/session" in paths
    assert "/api/v1/auth/supabase/claim" in paths


def test_plain_supabase_url_normalized(monkeypatch):
    monkeypatch.setattr(database, "SUPABASE_DB_URL", "postgresql://example:secret@pooler.supabase.com:5432/postgres")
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
