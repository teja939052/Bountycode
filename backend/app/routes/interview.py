"""Legacy interview entry points. Do not fabricate interview questions or evidence."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.middleware.auth import get_current_user
from app.database import get_session
from app.models.interview import InterviewSession

router = APIRouter(prefix="/api/v1/interview", tags=["interview"])


def owner_id(user):
    try:
        return UUID(str(user["id"]))
    except (KeyError, ValueError, TypeError):
        raise HTTPException(401, "Unauthenticated")


@router.post("/start")
async def start_interview(user=Depends(get_current_user)):
    owner_id(user)
    # The legacy question-store adapter returns no reviewed questions.
    # Do not create an empty session or return fabricated questions.
    raise HTTPException(503, "Reviewed interview catalog integration is unavailable")


@router.get("/{interview_id}/result")
async def get_interview_result(interview_id: UUID, user=Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(InterviewSession).where(
        InterviewSession.id == interview_id, InterviewSession.user_id == owner_id(user)))
    interview = result.scalar_one_or_none()
    if interview is None:
        raise HTTPException(404, "Interview not found")
    return {"interview_id": str(interview.id), "status": interview.status,
            "score": interview.score, "feedback": None}


@router.post("/{interview_id}/answer")
async def submit_answer(interview_id: UUID, user=Depends(get_current_user)):
    owner_id(user)
    raise HTTPException(503, "Reviewed interview session progression is unavailable")
