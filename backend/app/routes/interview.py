"""Durable interview history. Mutations fail closed until reviewed turn storage exists."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from app.middleware.auth import get_current_user
from app.database import get_session
from app.repositories.assessments import InterviewSessionRepository

router = APIRouter(prefix="/api/v1/interview", tags=["interview"])

def _public(row):
    return {
        "interview_id": str(row.id),
        "status": row.status,
        "company": row.company,
        "interview_type": row.interview_type,
        "difficulty": row.difficulty,
        "score": row.score,
        "started_at": row.started_at.isoformat() if row.started_at else None,
        "completed_at": row.completed_at.isoformat() if row.completed_at else None,
    }

@router.get("/history")
async def history(user=Depends(get_current_user)):
    async with get_session() as session:
        rows = await InterviewSessionRepository(session).list_by_user(UUID(str(user["id"])))
        return [_public(row) for row in rows]

@router.get("/{interview_id}/result")
async def get_interview_result(interview_id: UUID, user=Depends(get_current_user)):
    async with get_session() as session:
        row = await InterviewSessionRepository(session).get_by_id_and_user(
            interview_id, UUID(str(user["id"]))
        )
        if row is None:
            raise HTTPException(status_code=404, detail="Interview not found")
        return _public(row)

@router.post("/start")
async def start_interview(user=Depends(get_current_user)):
    # No persisted reviewed question/turn identity exists in the current model.
    # Do not create an empty session or pretend an interview has started.
    raise HTTPException(status_code=503, detail="Reviewed interview session runtime is not available")

@router.post("/{interview_id}/answer")
async def submit_answer(interview_id: UUID, user=Depends(get_current_user)):
    raise HTTPException(status_code=503, detail="Reviewed interview session runtime is not available")
