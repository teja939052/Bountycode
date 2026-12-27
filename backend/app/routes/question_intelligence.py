"""Question-to-mastery diagnosis and repair orchestration."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.middleware.auth import get_current_user
from app.database import get_session
from app.services.question_intelligence import QuestionIntelligenceService


router = APIRouter(
    prefix="/api/v1/question-intelligence",
    tags=["question-intelligence"],
)


@router.post("/attempts/{attempt_id}")
async def analyze_incorrect_attempt(
    attempt_id: UUID,
    user=Depends(get_current_user),
    session=Depends(get_session),
):
    """Diagnose one persisted incorrect attempt and return its repair gate.

    The body contains no diagnosis fields: all signals come from the owned
    server-persisted attempt/evidence. Repeating this request is safe and
    returns the same open repair obligation/retest projection.
    """
    user_id = user.get("id") or user.get("_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    result = await QuestionIntelligenceService(session).analyze_incorrect_attempt(
        user_id, attempt_id
    )
    if result.get("status") == "not_found":
        raise HTTPException(status_code=404, detail="Attempt not found")
    if result.get("status") == "not_incorrect":
        raise HTTPException(
            status_code=409,
            detail="Question intelligence requires an incorrect attempt",
        )
    return result
