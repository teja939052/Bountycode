"""Behavioral contracts for durable SRS transitions."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.routes import srs
from app.services.spaced_repetition import CardState, get_due_cards


class _ReviewRepo:
    def __init__(self, existing=None):
        self.existing = existing
        self.saved = []

    async def get_by_user_and_problem(self, user_id, problem_id):
        return self.existing

    async def create_or_update(self, **payload):
        card = SimpleNamespace(
            id=uuid4(),
            problem_id=payload["problem_id"],
            difficulty=payload["difficulty"],
            interval=payload["interval"],
            repetitions=payload["repetitions"],
            ease_factor=payload["ease_factor"],
            next_review=payload["next_review"],
        )
        self.saved.append(card)
        return card


@pytest.mark.asyncio
async def test_review_transition_persists_sm2_state():
    repo = _ReviewRepo()
    card = await srs._apply_review(repo, uuid4(), srs.ReviewRequest(concept_id="arrays", grade=3))

    assert card["concept_id"] == "arrays"
    # A first successful review is the canonical learning step.  It becomes
    # a counted SM-2 repetition only after the learning steps are completed.
    assert card["repetitions"] == 0
    assert card["interval"] == 0
    assert card["next_review"] is not None
    assert len(repo.saved) == 1


@pytest.mark.asyncio
async def test_due_projection_filters_future_cards():
    due = CardState("due", "student")
    due.next_review = datetime.now(timezone.utc) - timedelta(minutes=1)
    future = CardState("future", "student")
    future.next_review = datetime.now(timezone.utc) + timedelta(days=2)

    cards = await get_due_cards([due, future], limit=20)

    assert [card.concept_id for card in cards] == ["due"]
