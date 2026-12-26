"""Spaced repetition service — PostgreSQL-backed, no MongoDB."""
from datetime import datetime, timezone
from typing import Dict, List, Optional
from uuid import UUID


class CardState:
    """Simple SM-2 card state."""
    def __init__(self, concept_id: str, user_id: str):
        self.concept_id = concept_id
        self.user_id = user_id
        self.interval = 0
        self.repetitions = 0
        self.ease_factor = 2.5
        self.next_review = datetime.now(timezone.utc)


class SpacedRepetitionEngine:
    """SM-2 spaced repetition engine."""

    def __init__(self, user_id: Optional[str] = None):
        self.user_id = user_id

    def create_new_card(self, concept_id: str, user_id: str) -> CardState:
        """Create a new card state."""
        return CardState(concept_id=concept_id, user_id=user_id)

    def review(self, state: CardState, grade: str) -> CardState:
        """Process a review and update card state."""
        from datetime import timedelta

        if grade == "good":
            state.repetitions += 1
            if state.repetitions == 1:
                state.interval = 1
            elif state.repetitions == 2:
                state.interval = 6
            else:
                state.interval = int(state.interval * state.ease_factor)
        else:
            state.repetitions = 0
            state.interval = 1
        state.next_review = datetime.now(timezone.utc) + timedelta(days=state.interval)
        return state


def deserialize_state(card: dict) -> dict:
    """Deserialize a persisted review-card row into the engine state shape."""
    if not card:
        return CardState(concept_id="", user_id="")
    state = CardState(
        concept_id=str(card.get("problem_id") or card.get("concept_id") or ""),
        user_id=str(card.get("user_id") or ""),
    )
    state.interval = int(card.get("interval", 0) or 0)
    state.repetitions = int(card.get("repetitions", 0) or 0)
    state.ease_factor = float(card.get("ease_factor", 2.5) or 2.5)
    if state.ease_factor > 10:
        state.ease_factor /= 1000.0
    next_review = card.get("next_review")
    if isinstance(next_review, str):
        state.next_review = datetime.fromisoformat(next_review.replace("Z", "+00:00"))
    elif isinstance(next_review, datetime):
        state.next_review = next_review
    return state


class ReviewGrade:
    GOOD = "good"
    AGAIN = "again"


async def get_review_cards(
    user_id: str,
) -> list:
    """Get the user's persisted review cards."""
    from app.database import get_session_factory
    from app.repositories.learning import ReviewCardRepository

    async with get_session_factory()() as session:
        cards = await ReviewCardRepository(session).get_all_cards(UUID(str(user_id)))
        return [
            {
                "id": str(card.id),
                "problem_id": card.problem_id,
                "next_review": card.next_review,
                "difficulty": card.difficulty,
                "interval": card.interval,
                "repetitions": card.repetitions,
                "ease_factor": card.ease_factor / 1000.0,
                "user_id": str(card.user_id),
            }
            for card in cards
        ]


async def record_review(
    user_id: str,
    card_id: str,
    score: float,
) -> dict:
    """Record a review against the durable PostgreSQL card."""
    from app.database import get_session_factory
    from app.repositories.learning import ReviewCardRepository

    if not 0 <= float(score) <= 3:
        raise ValueError("score must be between 0 and 3")
    async with get_session_factory()() as session:
        repo = ReviewCardRepository(session)
        user_uuid = UUID(str(user_id))
        existing = await repo.get_by_user_and_problem(user_uuid, card_id)
        state = deserialize_state({
            "problem_id": card_id,
            "user_id": user_id,
            "interval": existing.interval if existing else 0,
            "repetitions": existing.repetitions if existing else 0,
            "ease_factor": existing.ease_factor if existing else 2500,
            "next_review": existing.next_review if existing else datetime.now(timezone.utc),
        })
        state = SpacedRepetitionEngine().review(
            state, ReviewGrade.GOOD if float(score) >= 2 else ReviewGrade.AGAIN
        )
        card = await repo.create_or_update(
            user_id=user_uuid,
            problem_id=card_id,
            next_review=state.next_review,
            difficulty="medium",
            interval=state.interval,
            repetitions=state.repetitions,
            ease_factor=round(state.ease_factor * 1000),
        )
        await session.commit()
        return {
            "user_id": user_id,
            "card_id": str(card.id),
            "concept_id": card.problem_id,
            "score": score,
            "next_review": card.next_review.isoformat(),
            "interval": card.interval,
            "repetitions": card.repetitions,
        }


async def get_due_cards(
    review_states: list = None,
    limit: int = 50,
) -> list:
    """Get due engine states from a persisted-card projection."""
    now = datetime.now(timezone.utc)
    return [
        state for state in (review_states or [])
        if getattr(state, "next_review", now) <= now
    ][:limit]


async def get_all_review_cards(user_id: str) -> dict:
    """Compatibility alias used by the Academy plan."""
    return await get_review_cards(user_id)
