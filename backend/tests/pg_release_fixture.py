"""Release test fixture: an isolated, disposable PostgreSQL schema.

Requires an explicitly configured local bountycode_test database. Uses ORM
schema creation, not production migration certification. No app singleton,
production connection, or environment mutation is used.
"""
import os
from urllib.parse import urlsplit
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models import Base
from app.models.identity import User


@pytest_asyncio.fixture
async def release_pg():
    url = os.environ.get("BOUNTYCODE_TEST_DATABASE_URL") or os.environ.get("SUPABASE_DB_URL", "")
    parsed = urlsplit(url)
    if (parsed.scheme != "postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1", "localhost"}
            or parsed.path != "/bountycode_test" or parsed.query or parsed.fragment
            or not parsed.username):
        pytest.fail("Set an explicit local PostgreSQL bountycode_test URL; production access is forbidden")
    engine = create_async_engine(url, connect_args={"server_settings": {
        "statement_timeout": "20000", "lock_timeout": "10000"}})
    schema = "release_reward_" + uuid4().hex
    try:
        async with engine.connect() as conn:
            outer = await conn.begin()
            try:
                assert (await conn.execute(text("SELECT current_database()"))).scalar_one() == "bountycode_test"
                await conn.execute(text("CREATE SCHEMA " + schema))
                await conn.execute(text("SET LOCAL search_path TO " + schema))
                assert (await conn.execute(text("SELECT current_schema()"))).scalar_one() == schema
                assert (await conn.execute(text("SELECT current_schemas(false)"))).scalar_one() == [schema]
                assert all(table.schema is None for table in Base.metadata.tables.values())
                await conn.run_sync(lambda sync: Base.metadata.create_all(sync, checkfirst=False))
                actual = set((await conn.execute(text(
                    "SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname = :schema"
                ), {"schema": schema})).scalars().all())
                assert {table.name for table in Base.metadata.tables.values()} <= actual
                factory = async_sessionmaker(bind=conn, expire_on_commit=False, join_transaction_mode="create_savepoint")
                async with factory.begin() as db:
                    user = User(email=uuid4().hex + "@example.invalid", name="Release fixture", password_hash="fixture")
                    db.add(user)
                    await db.flush()
                    uid = user.id
                yield factory, uid
            finally:
                await outer.rollback()
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def isolated_pg_engine():
    """Committed disposable schema for genuine cross-connection transaction tests."""
    url = os.environ.get("BOUNTYCODE_TEST_DATABASE_URL") or os.environ.get("SUPABASE_DB_URL", "")
    parsed = urlsplit(url)
    if (parsed.scheme != "postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1", "localhost"}
            or parsed.path != "/bountycode_test" or parsed.query or parsed.fragment or not parsed.username):
        pytest.fail("Set an explicit local PostgreSQL bountycode_test URL; production access is forbidden")
    schema = "integration_test_" + uuid4().hex
    engine = create_async_engine(url, connect_args={"server_settings": {
        "search_path": schema, "statement_timeout": "20000", "lock_timeout": "10000"
    }})
    created = False
    try:
        async with engine.begin() as conn:
            assert (await conn.execute(text("SELECT current_database()"))).scalar_one() == "bountycode_test"
            await conn.execute(text("CREATE SCHEMA " + schema))
            assert (await conn.execute(text("SELECT current_schemas(false)"))).scalar_one() == [schema]
            assert all(table.schema is None for table in Base.metadata.tables.values())
            await conn.run_sync(lambda sync: Base.metadata.create_all(sync, checkfirst=False))
        created = True
        yield engine
    finally:
        if created:
            async with engine.begin() as conn:
                await conn.execute(text("DROP SCHEMA " + schema + " CASCADE"))
        await engine.dispose()
