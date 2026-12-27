"""Static PostgreSQL performance and privacy contracts for question analytics.

These tests compile the canonical SQL and inspect the additive migration.  They
intentionally do not connect to PostgreSQL, fabricate query plans, or assert
throughput numbers.
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID

from sqlalchemy.dialects import postgresql

from app.services import question_analytics as analytics


NOW = datetime(2026, 12, 27, 12, 0, tzinfo=timezone.utc)
USER_ID = UUID("00000000-0000-0000-0000-000000000001")
CUTOFF = NOW - timedelta(days=30)
MIGRATION = (
    Path(__file__).parents[1]
    / "supabase/migrations/20261227130000_question_analytics_performance.sql"
)


def _student_statements():
    """Build every SQL statement used by the student projection."""
    return [
        analytics._attempt_summary_statement(USER_ID, cutoff=CUTOFF, current=NOW),
        analytics._activity_breakdown_statement(USER_ID, cutoff=CUTOFF, current=NOW),
        analytics._question_summary_statement(USER_ID, cutoff=CUTOFF, current=NOW),
        analytics._question_details_statement(
            USER_ID, cutoff=CUTOFF, current=NOW, limit=10, offset=0
        ),
        analytics._skill_summary_statement(USER_ID, cutoff=CUTOFF, current=NOW),
        analytics._skill_details_statement(
            USER_ID, cutoff=CUTOFF, current=NOW, limit=10, offset=0
        ),
        analytics._misconception_summary_statement(USER_ID, cutoff=CUTOFF, current=NOW),
        analytics._misconception_details_statement(
            USER_ID, cutoff=CUTOFF, current=NOW, limit=10, offset=0
        ),
        analytics._repair_summary_statement(USER_ID, cutoff=CUTOFF, current=NOW),
        analytics._repair_details_statement(
            USER_ID, cutoff=CUTOFF, current=NOW, limit=10, offset=0
        ),
        analytics._submission_summary_statement(USER_ID, cutoff=CUTOFF, current=NOW),
        analytics._latency_summary_statement(USER_ID, cutoff=CUTOFF, current=NOW),
        analytics._sync_breakdown_statement(USER_ID, cutoff=CUTOFF, current=NOW),
    ]


def _sql(statement):
    return str(statement.compile(dialect=postgresql.dialect())).upper()


def test_migration_adds_only_owner_time_indexes_for_canonical_sources():
    migration = MIGRATION.read_text()

    expected_indexes = {
        "ix_learning_attempts_user_id_created_at": "ON PUBLIC.LEARNING_ATTEMPTS (USER_ID, CREATED_AT)",
        "ix_coding_submissions_user_id_submitted_at": "ON PUBLIC.CODING_SUBMISSIONS (USER_ID, SUBMITTED_AT)",
        "ix_analytics_events_user_id_created_at": "ON PUBLIC.ANALYTICS_EVENTS (USER_ID, CREATED_AT)",
    }

    for name, definition in expected_indexes.items():
        assert f"CREATE INDEX IF NOT EXISTS {name}" in migration
        assert definition in migration.upper()

    assert "CREATE UNIQUE INDEX" not in migration.upper()
    assert not any(
        keyword in migration.upper()
        for keyword in ("ALTER TABLE", "DROP ", "DELETE ", "INSERT ", "UPDATE ")
    )


def test_student_learning_queries_keep_account_and_window_predicates():
    learning_sql = [
        _sql(statement)
        for statement in _student_statements()
        if "LEARNING_ATTEMPTS" in _sql(statement)
    ]

    assert len(learning_sql) == 10
    for sql in learning_sql:
        assert "LEARNING_ATTEMPTS.USER_ID =" in sql
        assert "LEARNING_ATTEMPTS.CREATED_AT >=" in sql
        assert "LEARNING_ATTEMPTS.CREATED_AT <=" in sql


def test_student_submission_and_telemetry_queries_keep_owner_scope():
    submission_sql = _sql(
        analytics._submission_summary_statement(USER_ID, cutoff=CUTOFF, current=NOW)
    )
    assert "CODING_SUBMISSIONS.USER_ID =" in submission_sql
    assert "CODING_SUBMISSIONS.SUBMITTED_AT >=" in submission_sql
    assert "CODING_SUBMISSIONS.SUBMITTED_AT <=" in submission_sql

    for statement in (
        analytics._latency_summary_statement(USER_ID, cutoff=CUTOFF, current=NOW),
        analytics._sync_breakdown_statement(USER_ID, cutoff=CUTOFF, current=NOW),
    ):
        compiled = statement.compile(dialect=postgresql.dialect())
        sql = str(compiled).upper()
        params = {str(value).lower() for value in compiled.params.values()}

        assert "ANALYTICS_EVENTS.USER_ID =" in sql
        assert "ANALYTICS_EVENTS.CREATED_AT >=" in sql
        assert "ANALYTICS_EVENTS.CREATED_AT <=" in sql
        assert "analytics_consent" in params
        assert "granted" in params
