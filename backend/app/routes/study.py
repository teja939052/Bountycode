"""Study routes — today's plan and activity recording.

Provides the /api/v1/study/today endpoint used as the fallback today-plan
source by the frontend. Uses the real daily planner and skill assessment
services (Session 2 intelligence layer).
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any

from app.middleware.auth import get_current_user
from app.services.daily_planner import get_daily_plan

router = APIRouter(prefix="/api/v1/study", tags=["study"])


class ActivityRecord(BaseModel):
    activity_type: str
    score: float
    activity_data: Dict[str, Any] = {}
    award_reward: bool = True


@router.get("/sessions")
async def list_study_sessions(user=Depends(get_current_user)):
    """List user's study sessions."""
    return {"sessions": []}


@router.post("/sessions")
async def create_study_session(
    subject: str,
    duration_minutes: int,
    user=Depends(get_current_user),
):
    """Create a new study session."""
    return {
        "session_id": str(user["id"]) + "-study-1",
        "subject": subject,
        "duration_minutes": duration_minutes,
        "started_at": None,
    }


@router.get("/today")
async def get_study_today(user=Depends(get_current_user)):
    """Get today's personalized study plan.

    Returns tasks from the daily planner (new learning, practice, DSA,
    aptitude, revision, reviews, repairs) with a clear next action.
    """
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    plan = await get_daily_plan(str(uid))
    return {
        "success": True,
        "data": plan,
        "source": "daily_planner",
    }


@router.post("/activity")
async def record_study_activity(activity: ActivityRecord, user=Depends(get_current_user)):
    """Record a learning activity through the canonical pipeline."""
    from app.services.adaptive_learning import record_learning_activity

    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    result = await record_learning_activity(str(uid), {
        "activity_type": activity.activity_type,
        "score": activity.score,
        "activity_data": activity.activity_data,
        "award_reward": activity.award_reward,
    })
    return {"success": True, "result": result}
