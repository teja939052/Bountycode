from sqlalchemy import select
from sqlalchemy.dialects import postgresql

from app.models.content import QuestionMetadata
from app.services.question_store import _apply_metadata_filters


def _sql(query):
    statement = _apply_metadata_filters(select(QuestionMetadata), query)
    return str(statement.compile(dialect=postgresql.dialect()))


def test_common_filters_are_pushed_to_postgres_before_source_resolution():
    query = {
        "topic": "dynamic-programming",
        "difficulty": {"$in": ["medium", "hard"]},
        "company": {"$in": ["TCS", "Infosys"]},
        "skill_id": "dsa.dynamic_programming",
    }

    statement = _sql(query)

    assert "question_metadata.topic" in statement
    assert "question_metadata.difficulty" in statement
    assert "question_metadata.companies" in statement
    assert "question_metadata.canonical_skill_id" in statement


def test_filter_operator_is_still_fail_closed():
    try:
        _apply_metadata_filters(select(QuestionMetadata), {"topic": {"$ne": "arrays"}})
    except ValueError as exc:
        assert "unsupported question filter operator" in str(exc)
    else:  # pragma: no cover - makes the safety assertion explicit
        raise AssertionError("unsupported question filter operator was accepted")
