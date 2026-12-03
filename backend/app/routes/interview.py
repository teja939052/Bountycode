"""Interview routes — PostgreSQL-backed, no MongoDB."""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
from app.middleware.auth import get_current_user
from app.database import get_session
from app.models.interview import InterviewSession
from app.services.skill_assessment import get_user_skills
from app.services.interview_progression import next_question as progression_next_question

router = APIRouter(prefix="/api/v1/interview", tags=["interview"])


@router.post("/start")
async def start_interview(user=Depends(get_current_user)):
    """Start a new interview session with package-progression first question."""
    async with get_session() as session:
        interview = InterviewSession(
            user_id=user["id"],
            role="software_engineer",
            difficulty="medium",
            status="in_progress",
        )
        session.add(interview)
        await session.commit()
        await session.refresh(interview)

    # Get user's skills for progression-based first question
    skills = await get_user_skills(str(user["id"]))
    skill_state = {}
    for s in skills:
        mp = s.get("mastery_probability")
        if s.get("status") == "insufficient_evidence":
            mp = None
        skill_state[s["skill_id"]] = (mp if mp is not None else 0.0, 0)

    first_q = progression_next_question(
        user_id=str(user["id"]),
        role="software_engineer",
        company="",
        skills=skill_state,
        answered=[],
        time_budget_seconds=1800,
        seed=42,
    )

    return {
        "interview_id": str(interview.id),
        "status": interview.status,
        "first_question": first_q,
    }


@router.get("/{interview_id}/result")
async def get_interview_result(interview_id: str, user=Depends(get_current_user)):
    """Get interview results."""
    async with get_session() as session:
        result = await session.execute(
            select(InterviewSession).where(
                InterviewSession.id == interview_id,
                InterviewSession.user_id == user["id"],
            )
        )
        interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    return {
        "interview_id": str(interview.id),
        "status": interview.status,
        "score": interview.score,
        "feedback": interview.feedback,
    }


@router.post("/{interview_id}/answer")
async def submit_answer(
    interview_id: str,
    question: str,
    answer: str,
    time_taken: int,
    is_follow_up: bool = False,
    user=Depends(get_current_user),
):
    """Submit an answer to an interview question."""
    async with get_session() as session:
        result = await session.execute(
            select(InterviewSession).where(
                InterviewSession.id == interview_id,
                InterviewSession.user_id == user["id"],
            )
        )
        interview = result.scalar_one_or_none()
        if not interview:
            raise HTTPException(status_code=404, detail="Interview not found")

    # Get next question via package progression
    skills = await get_user_skills(str(user["id"]))
    skill_state = {}
    for s in skills:
        mp = s.get("mastery_probability")
        if s.get("status") == "insufficient_evidence":
            mp = None
        skill_state[s["skill_id"]] = (mp if mp is not None else 0.0, 0)

    next_q = progression_next_question(
        user_id=str(user["id"]),
        role="software_engineer",
        company="",
        skills=skill_state,
        answered=[question],
        time_budget_seconds=1800,
        seed=42,
    )

    return {
        "interview_id": interview_id,
        "question": question,
        "answer": answer,
        "status": "recorded",
        "next_question": next_q,
    }
