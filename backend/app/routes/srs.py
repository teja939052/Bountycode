"""Durable spaced-repetition endpoints backed by PostgreSQL review_cards."""

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.middleware.auth import get_current_user
from app.models.learning import ReviewCard
from app.repositories.learning import ReviewCardRepository
from app.services.spaced_repetition import ReviewGrade, SpacedRepetitionEngine, deserialize_state

router = APIRouter(prefix="/api/v1/srs", tags=["srs"])


class InitializeSRSRequest(BaseModel):
    concept_ids: Optional[list[str]] = None


class ReviewRequest(BaseModel):
    concept_id: str = Field(min_length=1, max_length=255)
    grade: int = Field(ge=0, le=3)


class BulkReviewRequest(BaseModel):
    reviews: list[ReviewRequest] = Field(default_factory=list, max_length=50)


def _card_payload(card: ReviewCard) -> dict:
    return {
        "id": str(card.id),
        "card_id": str(card.id),
        "concept_id": card.problem_id,
        "problem_id": card.problem_id,
        "difficulty": card.difficulty,
        "interval": card.interval,
        "repetitions": card.repetitions,
        "ease_factor": card.ease_factor / 1000.0,
        "next_review": card.next_review.isoformat() if card.next_review else None,
    }


async def _apply_review(repo: ReviewCardRepository, user_id: UUID, request: ReviewRequest) -> dict:
    existing = await repo.get_by_user_and_problem(user_id, request.concept_id)
    state = deserialize_state({
        "problem_id": request.concept_id,
        "user_id": str(user_id),
        "interval": existing.interval if existing else 0,
        "repetitions": existing.repetitions if existing else 0,
        "ease_factor": existing.ease_factor if existing else 2500,
        "next_review": existing.next_review if existing else datetime.now(timezone.utc),
    })
    state = SpacedRepetitionEngine().review(
        state, ReviewGrade.GOOD if request.grade >= 2 else ReviewGrade.AGAIN
    )
    card = await repo.create_or_update(
        user_id=user_id,
        problem_id=request.concept_id,
        next_review=state.next_review,
        difficulty="medium",
        interval=state.interval,
        repetitions=state.repetitions,
        ease_factor=round(state.ease_factor * 1000),
    )
    return _card_payload(card)


@router.post("/initialize")
async def initialize_srs(
    body: InitializeSRSRequest,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Create missing cards for explicit concepts; never invent content."""
    user_id = UUID(str(user["id"]))
    repo = ReviewCardRepository(session)
    initialized = []
    for concept_id in dict.fromkeys(body.concept_ids or []):
        existing = await repo.get_by_user_and_problem(user_id, concept_id)
        if existing:
            initialized.append(_card_payload(existing))
            continue
        card = await repo.create_or_update(
            user_id=user_id,
            problem_id=concept_id,
            next_review=datetime.now(timezone.utc),
            difficulty="medium",
            interval=0,
            repetitions=0,
            ease_factor=2500,
        )
        initialized.append(_card_payload(card))
    return {"initialized": initialized, "count": len(initialized)}


@router.post("/review")
async def review_concept(
    body: ReviewRequest,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    card = await _apply_review(ReviewCardRepository(session), UUID(str(user["id"])), body)
    return {"reviewed": True, "card": card}


@router.post("/review/bulk")
async def review_bulk(
    body: BulkReviewRequest,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    repo = ReviewCardRepository(session)
    user_id = UUID(str(user["id"]))
    cards = [await _apply_review(repo, user_id, item) for item in body.reviews]
    return {"reviewed": len(cards), "cards": cards}


@router.get("/due")
async def get_due_cards(
    limit: int = Query(20, ge=1, le=100),
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    cards = await ReviewCardRepository(session).get_due_cards(UUID(str(user["id"])), limit=limit)
    return {"cards": [_card_payload(card) for card in cards], "due_count": len(cards)}


@router.get("/stats")
async def get_srs_stats(user=Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    user_id = UUID(str(user["id"]))
    repo = ReviewCardRepository(session)
    due = await repo.count_due(user_id)
    total = await session.scalar(select(func.count(ReviewCard.id)).where(ReviewCard.user_id == user_id))
    return {"total_cards": int(total or 0), "due_cards": due, "reviewed_cards": max(0, int(total or 0) - due)}


@router.get("/concepts")
async def get_all_concepts(user=Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    cards = await ReviewCardRepository(session).get_all_cards(UUID(str(user["id"])))
    return {"concepts": [_card_payload(card) for card in cards]}


@router.get("/forecast")
async def get_forecast(
    days: int = Query(30, ge=1, le=365),
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    now = datetime.now(timezone.utc)
    horizon = now + timedelta(days=days)
    cards = await ReviewCardRepository(session).get_all_cards(UUID(str(user["id"])))
    buckets = Counter(
        card.next_review.date().isoformat()
        for card in cards
        if card.next_review and now <= card.next_review <= horizon
    )
    return {"days": days, "forecast": [{"date": date, "count": count} for date, count in sorted(buckets.items())]}


@router.get("/cards")
async def list_review_cards(user=Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    cards = await ReviewCardRepository(session).get_all_cards(UUID(str(user["id"])))
    return {"cards": [_card_payload(card) for card in cards]}
