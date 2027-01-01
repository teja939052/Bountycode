"""Spaced repetition service — PostgreSQL-backed, no MongoDB."""
from datetime import datetime, timezone
from typing import Dict, List, Optional


def should_update_review_schedule(next_review: Optional[datetime], *,
                                  verified_retention: bool, now: datetime) -> bool:
    """First independent evidence starts a schedule; only due verified retrieval moves it.

    Ordinary checks, transfer and repair retests are evidence in their respective
    contexts, not completed delayed reviews. An overdue card remains due when
    there is no eligible retention family.
    """
    if now.utcoffset() is None:
        raise ValueError("Review clock must be timezone-aware")
    if next_review is None:
        return True
    if next_review.utcoffset() is None:
        raise ValueError("Persisted review date must be timezone-aware")
    return verified_retention and next_review <= now


def utcnow() -> datetime:
    """Injectable server clock for deterministic review scheduling."""
    return datetime.now(timezone.utc)


def _parse_due(value) -> Optional[datetime]:
    """Normalize persisted ISO/UTC dates; do not invent a due date."""
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if not isinstance(value, datetime):
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class DueCardList(list):
    """Compatibility projection for synchronous and older async callers."""

    def __await__(self):
        async def _value():
            return self
        return _value().__await__()


class CardState:
    """Simple SM-2 card state."""
    def __init__(self, concept_id: str, user_id: str):
        self.concept_id = concept_id
        self.user_id = user_id
        self.interval = 0
        self.repetitions = 0
        self.ease_factor = 2.5
        self.next_review = utcnow()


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
        state.next_review = utcnow() + timedelta(days=state.interval)
        return state


def deserialize_state(card: dict) -> CardState:
    """Rehydrate the canonical card projection without resetting its due time.

    Legacy field names are accepted for existing persisted projections. An
    absent or invalid due date remains unknown, not immediately due. Optional
    historical learning-step fields are preserved for reconciliation; this
    function does not change the current scheduling policy.
    """
    card = card or {}
    state = CardState(
        concept_id=str(card.get("problem_id") or card.get("concept_id") or ""),
        user_id=str(card.get("user_id") or ""),
    )
    state.interval = int(card.get("interval", card.get("interval_days", 0)) or 0)
    state.repetitions = int(card.get("repetitions", card.get("review_count", 0)) or 0)
    ease = float(card.get("ease_factor", 2.5) or 2.5)
    state.ease_factor = ease / 1000.0 if ease > 10 else ease
    state.learning_step = int(card.get("learning_step", 0) or 0)
    state.total_reviews = int(card.get("total_reviews", card.get("review_count", 0)) or 0)
    state.lapses = int(card.get("lapses", 0) or 0)
    state.last_reviewed = _parse_due(card.get("last_reviewed"))
    state.next_review = _parse_due(card.get("next_review"))
    return state


class ReviewGrade:
    GOOD = "good"
    AGAIN = "again"


async def get_review_cards(
    user_id: str,
) -> list:
    """Get user's review cards."""
    return {"user_id": user_id, "cards": []}


async def record_review(
    user_id: str,
    card_id: str,
    score: float,
) -> dict:
    """Record a review for a card."""
    return {"user_id": user_id, "card_id": card_id, "score": score, "next_review": None}


def get_due_cards(
    review_states: list = None,
    limit: int = 50,
) -> list:
    """Select only genuinely due cards, ordered oldest first, without writes.

    Input is an already ownership-scoped persisted projection. Authentication
    and DB queries remain the caller's responsibility. No card is promoted to
    due solely because a date was missing or invalid.
    """
    if type(limit) is not int or limit < 0:
        raise ValueError("limit must be a non-negative integer")
    now = utcnow()
    due_cards = []
    for card in review_states or []:
        if isinstance(card, dict):
            due = _parse_due(card.get("next_review"))
            key = str(card.get("problem_id") or card.get("concept_id") or "")
        else:
            due = _parse_due(getattr(card, "next_review", None))
            key = str(getattr(card, "concept_id", ""))
        if due is not None and due <= now:
            due_cards.append((due, key, card))
    due_cards.sort(key=lambda entry: (entry[0], entry[1]))
    return DueCardList([row[2] for row in due_cards[:limit]])


async def get_all_review_cards(user_id: str) -> dict:
    """Stub for get_all_review_cards."""
    return {"user_id": user_id}
