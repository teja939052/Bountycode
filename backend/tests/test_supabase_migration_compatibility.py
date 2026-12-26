"""Verify the canonical Supabase migrations on a real disposable database.

This is deliberately separate from ``pg_release_fixture``.  That fixture
creates an isolated SQLAlchemy schema so service tests are cheap and clean;
this contract instead inspects the public schema after the versioned SQL
migrations have been applied by the Supabase CLI.
"""

import os
from pathlib import Path
from urllib.parse import urlsplit

import asyncpg
import pytest


MIGRATION_DIR = Path(__file__).parents[1] / "supabase" / "migrations"
EXPECTED_TABLE_COLUMNS = {
    "users": {
        "id",
        "email",
        "password_hash",
        "name",
        "google_id",
        "supabase_auth_user_id",
    },
    "question_metadata": {
        "question_id",
        "trust_status",
        "serving_status",
        "content_bank",
        "content_version",
        "content_hash",
        "canonical_skill_id",
        "estimated_minutes",
    },
    "learning_attempts": {"id", "user_id", "skill_id", "question_id", "evidence_type"},
    "learning_evidence": {"id", "attempt_id", "user_id", "evidence_type"},
    "repair_missions": {"id", "user_id", "skill_id", "status"},
    "review_cards": {"id", "user_id", "problem_id", "next_review"},
    "learning_sessions": {"id", "user_id", "lesson_id", "state"},
}


def _migration_url() -> str:
    url = os.environ.get("BOUNTYCODE_MIGRATION_DATABASE_URL", "")
    if not url:
        pytest.skip(
            "Migration compatibility is UNVERIFIED: set "
            "BOUNTYCODE_MIGRATION_DATABASE_URL to the disposable local "
            "bountycode_test database"
        )
    parsed = urlsplit(url)
    if (
        parsed.scheme != "postgresql"
        or parsed.hostname not in {"127.0.0.1", "localhost"}
        or parsed.path != "/bountycode_test"
        or parsed.query
        or parsed.fragment
        or parsed.username != "postgres"
    ):
        pytest.fail(
            "Migration certification only accepts the isolated local "
            "postgresql://postgres@.../bountycode_test database"
        )
    return url


@pytest.mark.integration
@pytest.mark.asyncio
async def test_canonical_migrations_match_release_schema():
    conn = await asyncpg.connect(_migration_url())
    try:
        applied = await conn.fetchval(
            "SELECT count(*) FROM supabase_migrations.schema_migrations"
        )
        expected = len(list(MIGRATION_DIR.glob("*.sql")))
        assert applied == expected, (
            f"Supabase migration history has {applied} rows; expected {expected} "
            "versioned migration files"
        )

        table_rows = await conn.fetch(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
            """
        )
        tables = {row["table_name"] for row in table_rows}
        missing_tables = set(EXPECTED_TABLE_COLUMNS) - tables
        assert not missing_tables, f"Migrated database is missing tables: {sorted(missing_tables)}"

        column_rows = await conn.fetch(
            """
            SELECT table_name, column_name
            FROM information_schema.columns
            WHERE table_schema = 'public'
            """
        )
        columns: dict[str, set[str]] = {}
        for row in column_rows:
            columns.setdefault(row["table_name"], set()).add(row["column_name"])
        missing_columns = {
            table: sorted(required - columns.get(table, set()))
            for table, required in EXPECTED_TABLE_COLUMNS.items()
            if required - columns.get(table, set())
        }
        assert not missing_columns, f"Migrated database is missing columns: {missing_columns}"

        # The residency rule is a release invariant: question content stays
        # in versioned files, while PostgreSQL stores only release metadata.
        assert not {"answer", "answers", "test_cases", "hidden_tests"} & columns["question_metadata"]

        rls_rows = await conn.fetch(
            """
            SELECT c.relname, c.relrowsecurity
            FROM pg_class AS c
            JOIN pg_namespace AS n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public'
              AND c.relname = ANY($1::text[])
            """,
            ["learning_sessions", "diagnostic_sessions", "retest_attempts"],
        )
        rls = {row["relname"]: row["relrowsecurity"] for row in rls_rows}
        assert rls == {
            "learning_sessions": True,
            "diagnostic_sessions": True,
            "retest_attempts": True,
        }, f"Durable repair tables are not all RLS-protected: {rls}"
    finally:
        await conn.close()
