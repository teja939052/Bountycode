"""Owner-scoped review schedule; independent evidence remains server-owned."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.middleware.auth import get_current_user
from app.services.postgres_learning import PostgresLearningService

router = APIRouter(prefix="/api/v1/srs", tags=["srs"])


class ReviewCardView(BaseModel):
    """Persisted schedule metadata, never a grading key or retention verdict."""

    id: UUID
    problem_id: str
    difficulty: str
    interval: int
    repetitions: int
    next_review: datetime
    ease_factor: float


class ReviewCardsResponse(BaseModel):
    cards: list[ReviewCardView]


def _authenticated_id(user: dict) -> UUID:
    try:
        return UUID(str(user["id"]))
    except (KeyError, ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Unauthenticated") from None


@router.get("/cards", response_model=ReviewCardsResponse)
async def list_review_cards(
    response: Response,
    limit: int = Query(20, ge=1, le=100),
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Return the learner's persisted upcoming and due cards in due-date order."""
    user_id = _authenticated_id(user)
    response.headers["Cache-Control"] = "private, no-store"
    cards = await PostgresLearningService(session).get_review_cards(user_id, limit=limit)
    return {"cards": cards}


@router.get("/due", response_model=ReviewCardsResponse)
async def list_due_review_cards(
    response: Response,
    limit: int = Query(20, ge=1, le=100),
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Return only due cards (the existing learning-bridge client contract)."""
    user_id = _authenticated_id(user)
    response.headers["Cache-Control"] = "private, no-store"
    cards = await PostgresLearningService(session).get_due_reviews(user_id, limit=limit)
    return {"cards": cards}


@router.post("/cards/{card_id}/review", deprecated=True, status_code=409)
async def review_card(card_id: UUID, score: int, user=Depends(get_current_user)):
    """A client-provided score is not an accepted independent review result."""
    _authenticated_id(user)
    # Never inspect another learner's card or mutate a schedule from a client score.
    # The canonical accepted-evidence transaction owns review schedule writes.
    raise HTTPException(
        status_code=409,
        detail={
            "code": "verified_review_required",
            "message": "A server-graded eligible review is required; no review was recorded.",
        },
        headers={"Cache-Control": "private, no-store"},
    )
