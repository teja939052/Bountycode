"""Regression tests for durable spaced-repetition scheduling."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.services import spaced_repetition as srs


def test_first_successful_reviews_follow_all_learning_steps(monkeypatch):
    clock = [datetime(2026, 11, 6, 9, 0, tzinfo=timezone.utc)]
    monkeypatch.setattr(srs, "utcnow", lambda: clock[0])

    engine = srs.SpacedRepetitionEngine()
    state = engine.create_new_card("quantitative.percentages", "user-1")

    state = engine.review(state, srs.ReviewGrade.GOOD)
    assert state.learning_step == 1
    assert state.interval == 0
    assert state.next_review == clock[0] + timedelta(minutes=10)

    clock[0] = state.next_review
    state = engine.review(state, srs.ReviewGrade.GOOD)
    assert state.learning_step == 2
    assert state.interval == 0
    assert state.next_review == clock[0] + timedelta(days=1)

    clock[0] = state.next_review
    state = engine.review(state, srs.ReviewGrade.GOOD)
    assert state.learning_step == 3
    assert state.interval == 3
    assert state.repetitions == 1
    assert state.next_review == clock[0] + timedelta(days=3)


def test_deserialize_preserves_legacy_problem_card_due_date():
    raw = {
        "_id": "mongo-id",
        "problem_id": "arrays:two-pointers",
        "user_id": "user-2",
        "interval_days": 7,
        "review_count": 4,
        "ease_factor": 2.35,
        "learning_step": 3,
        "total_reviews": 6,
        "lapses": 1,
        "last_reviewed": "2026-11-01T08:00:00+05:30",
        "next_review": "2026-11-08T08:00:00+05:30",
        "created_at": "2026-10-20T08:00:00+05:30",
        "updated_at": "2026-11-01T08:00:00+05:30",
        "difficulty": "medium",
    }

    state = srs.deserialize_state(raw)

    assert state.concept_id == "arrays:two-pointers"
    assert state.user_id == "user-2"
    assert state.interval == 7
    assert state.repetitions == 4
    assert state.ease_factor == 2.35
    assert state.next_review == datetime(2026, 11, 8, 2, 30, tzinfo=timezone.utc)
    assert state.last_reviewed == datetime(2026, 11, 1, 2, 30, tzinfo=timezone.utc)


def test_due_card_selection_does_not_reset_future_dates(monkeypatch):
    now = datetime(2026, 11, 6, 9, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(srs, "utcnow", lambda: now)
    due = srs.deserialize_state({
        "concept_id": "verbal.reading",
        "user_id": "user-3",
        "next_review": now - timedelta(minutes=1),
    })
    future = srs.deserialize_state({
        "concept_id": "quantitative.ratio",
        "user_id": "user-3",
        "next_review": now + timedelta(days=2),
    })

    selected = srs.get_due_cards([future, due], limit=10)

    assert [card.concept_id for card in selected] == ["verbal.reading"]


@pytest.mark.asyncio
async def test_study_engine_projects_due_postgres_cards(monkeypatch):
    """The study adapter reads due cards from the canonical SQL repository."""
    from app.services import study_engine

    now = datetime(2026, 11, 6, 9, 0, tzinfo=timezone.utc)
    cards = [
        SimpleNamespace(
            id=uuid4(),
            problem_id="arrays:two-pointers",
            next_review=now - timedelta(minutes=5),
        )
    ]

    class Repo:
        def __init__(self, _session):
            pass

        async def get_due_cards(self, _user_id, limit=5):
            assert limit == 10
            return cards

    class SessionContext:
        async def __aenter__(self):
            return object()

        async def __aexit__(self, *_args):
            return False

    monkeypatch.setattr(study_engine, "get_session_factory", lambda: lambda: SessionContext())
    monkeypatch.setattr(study_engine, "ReviewCardRepository", Repo)

    due = await study_engine._get_due_reviews(str(uuid4()), limit=10)

    assert due == [
        {
            "card_id": str(cards[0].id),
            "problem_id": "arrays:two-pointers",
            "next_review": (now - timedelta(minutes=5)).isoformat(),
        }
    ]


@pytest.mark.asyncio
async def test_study_engine_projects_canonical_learning_sessions(monkeypatch):
    """The compatibility adapter delegates session reads to PostgreSQL."""
    from app.services import study_engine

    rows = [
        SimpleNamespace(
            id=uuid4(),
            lesson_id="foundation.variables",
            state="presenting",
            current_step_index=2,
            completed=False,
        )
    ]

    class Repo:
        def __init__(self, _session):
            pass

        async def get_by_user(self, _user_id, limit=100):
            assert limit == 100
            return rows

    class SessionContext:
        async def __aenter__(self):
            return object()

        async def __aexit__(self, *_args):
            return False

    monkeypatch.setattr(study_engine, "get_session_factory", lambda: lambda: SessionContext())
    monkeypatch.setattr(study_engine, "LearningSessionRepository", Repo)

    sessions = await study_engine.get_study_sessions(str(uuid4()))

    assert sessions == [
        {
            "session_id": str(rows[0].id),
            "lesson_id": "foundation.variables",
            "state": "presenting",
            "current_step_index": 2,
            "completed": False,
        }
    ]
