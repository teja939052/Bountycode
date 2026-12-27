"""SQL-contract tests for the bounded question analytics projections.

These tests use a fake async session intentionally.  They exercise the exact
statements passed to ``session.execute`` without connecting to PostgreSQL or
touching a live database.
"""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy.dialects import postgresql

from app.services import question_analytics as analytics


NOW = datetime(2026, 12, 27, 12, 0, tzinfo=timezone.utc)


class _FakeResult:
    def __init__(self, row=None, rows=()):
        self._row = row
        self._rows = list(rows)

    def mappings(self):
        return self

    def one(self):
        return self._row

    def all(self):
        return self._rows


class _FakeSession:
    def __init__(self, responses):
        self.responses = responses
        self.statements = []

    async def execute(self, statement):
        name = statement.get_execution_options()["question_analytics_query"]
        self.statements.append(statement)
        response = self.responses[name]
        if isinstance(response, tuple) and len(response) == 2 and response[0] == "rows":
            return _FakeResult(rows=response[1])
        return _FakeResult(row=response)


def _responses(*, distinct_students=None):
    responses = {
        "attempt_summary": {
            "attempt_count": 6,
            "distinct_questions": 2,
            "passed_count": 4,
            "first_at": NOW - timedelta(days=10),
            "last_at": NOW - timedelta(days=1),
            "pace_samples": 6,
            "average_seconds": 52.5,
            "median_seconds": 52.5,
            "quality_observed": 6,
            "versioned_attempts": 6,
            "server_graded_attempts": 6,
            "source_tagged_attempts": 6,
        },
        "activity_breakdown": ("rows", [{"activity_type": "practice", "count": 6}]),
        "question_summary": {
            "questions_considered": 2,
            "difficult_questions": 1,
            "eligible_questions": 1,
            "retained_questions": 1,
        },
        "question_details": ("rows", [{
            "question_id": "q-hard",
            "attempts": 3,
            "accuracy": 1 / 3,
            "average_score": 3,
        }]),
        "skill_summary": {"skills": 1, "average_delta": 5},
        "skill_details": ("rows", [{
            "skill_id": "arrays",
            "attempts": 3,
            "first_score": 3,
            "last_score": 8,
            "delta": 5,
        }]),
        "misconception_summary": {
            "observed_codes": 1,
            "repeated_misconceptions": 1,
            "repeated_occurrences": 2,
        },
        "misconception_details": ("rows", [{
            "code": "CONCEPT_GAP",
            "occurrences": 2,
            "questions": 1,
        }]),
        "repair_summary": {"repair_pairs": 1, "improved_pairs": 1},
        "repair_details": ("rows", [{
            "repair_id": "repair-1",
            "attempts": 3,
            "before_score": 3,
            "after_score": 8,
            "delta": 5,
            "improved": True,
        }]),
        "submission_summary": {"submissions": 2, "failures": 1},
        "latency_summary": {"samples": 2, "average_ms": 150, "median_ms": 150},
        "sync_breakdown": ("rows", [{
            "status": "acked",
            "observed_events": 1,
            "last_observed_at": NOW - timedelta(hours=3),
        }]),
    }
    if distinct_students is not None:
        responses["distinct_students"] = {"distinct_students": distinct_students}
    return responses


def _detail_statements(session):
    names = {"question_details", "skill_details", "misconception_details", "repair_details"}
    return [
        statement
        for statement in session.statements
        if statement.get_execution_options().get("question_analytics_query") in names
    ]


@pytest.mark.asyncio
async def test_student_projection_executes_sql_aggregates_and_bounds_details():
    user_id = uuid4()
    session = _FakeSession(_responses())

    result = await analytics.get_question_analytics(
        session,
        user_id,
        now=NOW,
        detail_page=3,
        detail_page_size=7,
    )

    assert result["metrics"]["attempts"]["count"] == 6
    assert result["metrics"]["accuracy"]["passed"] == 4
    assert result["metrics"]["pace"]["average_seconds"] == pytest.approx(52.5)
    assert result["metrics"]["difficult_questions"]["questions"][0]["question_id"] == "q-hard"
    assert result["metrics"]["repeated_misconceptions"]["misconceptions"][0]["code"] == "CONCEPT_GAP"
    assert result["metrics"]["repair_effectiveness"]["improved_pairs"] == 1
    assert result["metrics"]["latency"]["average_ms"] == pytest.approx(150)

    details = _detail_statements(session)
    assert len(details) == 4
    for statement in details:
        compiled = statement.compile(dialect=postgresql.dialect())
        assert "LIMIT" in str(compiled).upper()
        assert "OFFSET" in str(compiled).upper()
        assert 7 in compiled.params.values()
        assert 14 in compiled.params.values()


@pytest.mark.asyncio
async def test_founder_cohort_suppression_uses_one_count_query_and_preserves_states():
    session = _FakeSession({"distinct_students": {"distinct_students": 4}})

    result = await analytics.get_founder_question_analytics(
        session,
        now=NOW,
        consent_granted=False,
    )

    assert len(session.statements) == 1
    assert result["privacy"]["cohort_suppressed"] is True
    assert result["privacy"]["distinct_students_observed"] == 4
    assert result["privacy"]["telemetry_excluded_without_consent"] is True
    assert result["metrics"]["accuracy"]["status"] == "insufficient_data"
    assert result["metrics"]["latency"]["status"] == "insufficient_data"


@pytest.mark.asyncio
async def test_founder_projection_uses_aggregates_without_returning_student_ids():
    session = _FakeSession(_responses(distinct_students=5))

    result = await analytics.get_founder_question_analytics(
        session,
        now=NOW,
        consent_granted=True,
        detail_page=2,
        detail_page_size=5,
    )

    assert result["subject"] == "founder"
    assert result["metrics"]["attempts"]["count"] == 6
    assert result["privacy"]["cohort_suppressed"] is False
    assert result["privacy"]["distinct_students_observed"] == 5
    assert "user_id" not in result
    assert len(session.statements) == 14


def test_postgres_helpers_use_aggregate_sql_and_page_detail_queries():
    cutoff = NOW - timedelta(days=30)
    user_id = uuid4()
    statements = [
        analytics._attempt_summary_statement(user_id, cutoff=cutoff, current=NOW),
        analytics._activity_breakdown_statement(user_id, cutoff=cutoff, current=NOW),
        analytics._question_summary_statement(user_id, cutoff=cutoff, current=NOW),
        analytics._question_details_statement(
            user_id, cutoff=cutoff, current=NOW, limit=11, offset=22
        ),
        analytics._skill_summary_statement(user_id, cutoff=cutoff, current=NOW),
        analytics._skill_details_statement(
            user_id, cutoff=cutoff, current=NOW, limit=11, offset=22
        ),
        analytics._misconception_summary_statement(user_id, cutoff=cutoff, current=NOW),
        analytics._misconception_details_statement(
            user_id, cutoff=cutoff, current=NOW, limit=11, offset=22
        ),
        analytics._repair_summary_statement(user_id, cutoff=cutoff, current=NOW),
        analytics._repair_details_statement(
            user_id, cutoff=cutoff, current=NOW, limit=11, offset=22
        ),
    ]
    sql = [str(statement.compile(dialect=postgresql.dialect())).upper() for statement in statements]

    assert any("COUNT" in item and "SUM" in item and "AVG" in item for item in sql)
    assert sum("GROUP BY" in item for item in sql) >= 6
    for item in sql[3::2]:
        assert "LIMIT" in item and "OFFSET" in item


def test_founder_rollups_partition_retention_and_skill_progress_per_student():
    cutoff = NOW - timedelta(days=30)
    founder_question_sql = str(
        analytics._question_summary_statement(None, cutoff=cutoff, current=NOW).compile(
            dialect=postgresql.dialect()
        )
    ).upper()
    founder_skill_sql = str(
        analytics._skill_summary_statement(None, cutoff=cutoff, current=NOW).compile(
            dialect=postgresql.dialect()
        )
    ).upper()

    assert "PARTITION BY LEARNING_ATTEMPTS.USER_ID, LEARNING_ATTEMPTS.QUESTION_ID" in founder_question_sql
    assert "GROUP BY QUESTION_ATTEMPTS_RANKED.USER_ID, QUESTION_ATTEMPTS_RANKED.QUESTION_ID" in founder_question_sql
    assert "PARTITION BY LEARNING_ATTEMPTS.USER_ID, LEARNING_ATTEMPTS.SKILL_ID" in founder_skill_sql
    assert "GROUP BY SKILL_ATTEMPTS_RANKED.USER_ID, SKILL_ATTEMPTS_RANKED.SKILL_ID" in founder_skill_sql


@pytest.mark.asyncio
async def test_founder_projection_keeps_a_different_students_pass_out_of_retention():
    session = _FakeSession(_responses(distinct_students=5))

    result = await analytics.get_founder_question_analytics(
        session,
        now=NOW,
        consent_granted=True,
    )

    question_summary = next(
        statement
        for statement in session.statements
        if statement.get_execution_options().get("question_analytics_query") == "question_summary"
    )
    compiled = str(question_summary.compile(dialect=postgresql.dialect())).upper()

    # The fake response represents one retained student-question pair.  The
    # SQL must form that pair before the cohort summary, so another student's
    # later pass cannot change the first student's latest_passed value.
    assert result["metrics"]["retention"]["retained_questions"] == 1
    assert "LEARNING_ATTEMPTS.USER_ID" in compiled
    assert "QUESTION_ATTEMPTS_RANKED.USER_ID" in compiled


def test_detail_page_validation_keeps_the_database_query_bounded():
    with pytest.raises(ValueError):
        analytics._pagination(1, 101)
    with pytest.raises(ValueError):
        analytics._pagination(0, 10)
    assert analytics._pagination(2, 25) == (25, 25)
