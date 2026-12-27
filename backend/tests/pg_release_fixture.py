"""PostgreSQL release fixtures.

``release_pg`` remains the lightweight ORM fixture used by legacy release
checks.  ``canonical_release_pg`` is for release-gate tests that must exercise
the versioned Supabase schema.  It only accepts the disposable local
``bountycode_test`` database and bootstraps the checked-in migrations there;
production credentials and the application singleton are never used.
"""
import os
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

import asyncpg
import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models import Base
from app.models.identity import User


MIGRATION_DIR = Path(__file__).parents[1] / "supabase" / "migrations"


def canonical_database_url() -> str:
    """Return the explicitly configured disposable PostgreSQL URL.

    The test contract permits either variable because CI and local release
    scripts use different names.  A missing URL remains an honest skip; any
    configured non-disposable target fails closed.
    """
    url = os.environ.get("BOUNTYCODE_TEST_DATABASE_URL") or os.environ.get(
        "SUPABASE_DB_URL", ""
    )
    if not url:
        pytest.skip(
            "PostgreSQL integration database is not configured; set "
            "BOUNTYCODE_TEST_DATABASE_URL or SUPABASE_DB_URL to an isolated "
            "local bountycode_test database"
        )
    parsed = urlsplit(url)
    scheme = parsed.scheme.removesuffix("+asyncpg")
    if (
        scheme != "postgresql"
        or parsed.hostname not in {"127.0.0.1", "localhost"}
        or parsed.path != "/bountycode_test"
        or parsed.query
        or parsed.fragment
        or not parsed.username
    ):
        pytest.fail(
            "PostgreSQL release gates accept only an isolated local "
            "bountycode_test URL; production or shared Supabase access is forbidden"
        )
    return url


def sqlalchemy_database_url(url: str) -> str:
    """Normalize a release URL for SQLAlchemy's asyncpg dialect."""
    if url.startswith("postgresql://"):
        return "postgresql+asyncpg://" + url[len("postgresql://") :]
    if url.startswith("postgres://"):
        return "postgresql+asyncpg://" + url[len("postgres://") :]
    return url


def asyncpg_database_url(url: str) -> str:
    """Normalize a release URL for a direct asyncpg migration connection."""
    if url.startswith("postgresql+asyncpg://"):
        return "postgresql://" + url[len("postgresql+asyncpg://") :]
    if url.startswith("postgres://"):
        return "postgresql://" + url[len("postgres://") :]
    return url


def migration_versions() -> list[str]:
    """Return the version keys stored by Supabase's migration history.

    Supabase CLI stores the numeric/timestamp prefix from a migration filename
    in ``schema_migrations.version``. Comparing full filename stems here makes
    a correctly migrated database look incomplete (for example, ``001`` versus
    ``001_initial_schema``).
    """
    return [path.stem.split("_", 1)[0] for path in sorted(MIGRATION_DIR.glob("*.sql"))]


def normalize_migration_version(value: str) -> str:
    """Accept CLI history and older local fixture history safely."""
    return value.split("_", 1)[0]


async def ensure_canonical_schema(url: str) -> None:
    """Apply checked-in Supabase migrations to a fresh release database.

    This deliberately bootstraps ``public``—the same schema addressed by the
    production migrations—instead of rewriting SQL into a test-only schema.
    Existing databases must already carry complete migration history; the
    helper will not guess at or repair a partially migrated/shared database.
    """
    migration_url = asyncpg_database_url(url)
    expected = migration_versions()
    conn = await asyncpg.connect(migration_url)
    try:
        await conn.execute(
            "CREATE SCHEMA IF NOT EXISTS supabase_migrations;"
            "CREATE TABLE IF NOT EXISTS supabase_migrations.schema_migrations ("
            "version VARCHAR(255) PRIMARY KEY, name VARCHAR(255) NOT NULL)"
        )
        history = {
            normalize_migration_version(row["version"])
            for row in await conn.fetch(
                "SELECT version FROM supabase_migrations.schema_migrations"
            )
        }
        users_exists = await conn.fetchval("SELECT to_regclass('public.users')")
        if users_exists:
            missing = [version for version in expected if version not in history]
            if missing:
                pytest.fail(
                    "Canonical PostgreSQL migration history is incomplete; "
                    f"missing {missing}. Recreate the disposable bountycode_test "
                    "database and apply migrations before running release gates."
                )
            return
        if history:
            pytest.fail(
                "Canonical migration history exists but public.users is missing; "
                "the disposable bountycode_test database is inconsistent."
            )

        # Supabase supplies these roles.  The local Docker database does not,
        # while the durable-learning migration revokes privileges from them.
        await conn.execute(
            "DO $$ BEGIN "
            "IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') "
            "THEN CREATE ROLE anon NOLOGIN; END IF; "
            "IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') "
            "THEN CREATE ROLE authenticated NOLOGIN; END IF; "
            "END $$;"
        )
        for path in sorted(MIGRATION_DIR.glob("*.sql")):
            await conn.execute(path.read_text(encoding="utf-8"))
            await conn.execute(
                "INSERT INTO supabase_migrations.schema_migrations(version, name) "
                "VALUES($1, $2)",
                path.stem.split("_", 1)[0],
                path.name,
            )

        applied = {
            normalize_migration_version(row["version"])
            for row in await conn.fetch(
                "SELECT version FROM supabase_migrations.schema_migrations"
            )
        }
        assert applied == set(expected), (
            "Canonical migration bootstrap did not apply exactly the checked-in "
            "migration set"
        )
    finally:
        await conn.close()


@pytest_asyncio.fixture
async def canonical_release_pg():
    """Use the checked-in Supabase schema in an isolated local database."""
    url = canonical_database_url()
    await ensure_canonical_schema(url)
    engine = create_async_engine(
        sqlalchemy_database_url(url),
        connect_args={
            "server_settings": {"statement_timeout": "20000", "lock_timeout": "10000"}
        },
    )
    try:
        async with engine.connect() as conn:
            outer = await conn.begin()
            try:
                assert (
                    await conn.execute(text("SELECT current_database()"))
                ).scalar_one() == "bountycode_test"
                assert (
                    await conn.execute(text("SELECT current_schema()"))
                ).scalar_one() == "public"
                factory = async_sessionmaker(
                    bind=conn,
                    expire_on_commit=False,
                    join_transaction_mode="create_savepoint",
                )
                async with factory.begin() as db:
                    user = User(
                        email=uuid4().hex + "@example.invalid",
                        name="Canonical release fixture",
                        password_hash="fixture",
                    )
                    db.add(user)
                    await db.flush()
                    user_id = user.id
                yield factory, user_id
            finally:
                await outer.rollback()
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def release_pg():
    url = os.environ.get("BOUNTYCODE_TEST_DATABASE_URL") or os.environ.get("SUPABASE_DB_URL", "")
    if not url:
        pytest.skip(
            "PostgreSQL integration database is not configured; set "
            "BOUNTYCODE_TEST_DATABASE_URL to an isolated local bountycode_test database"
        )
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
