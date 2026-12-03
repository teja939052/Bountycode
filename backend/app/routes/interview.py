"""Interview routes: fail closed until the reviewed catalog and durable turns are connected."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from app.middleware.auth import get_current_user
from app.database import get_session_factory
from app.models.interview import InterviewSession

router = APIRouter(prefix="/api/v1/interview", tags=["interview"])

@router.post("/start")
async def start_interview(user=Depends(get_current_user)):
    # Do not create orphan sessions before a reviewed first question exists.
    raise HTTPException(503, "Reviewed interview catalog and durable turn storage are not connected")

@router.get("/{interview_id}/result")
async def get_interview_result(interview_id: UUID, user=Depends(get_current_user)):
    async with get_session_factory()() as session:
        interview = (await session.execute(select(InterviewSession).where(
            InterviewSession.id == interview_id,
            InterviewSession.user_id == UUID(str(user["id"])),
        ))).scalar_one_or_none()
        if interview is None:
            raise HTTPException(404, "Interview not found")
        return {"interview_id": str(interview.id), "status": interview.status,
                "score": interview.score, "feedback": interview.feedback}

@router.post("/{interview_id}/answer")
async def submit_answer(interview_id: UUID, user=Depends(get_current_user)):
    raise HTTPException(503, "Durable server-owned interview turns are not connected")
