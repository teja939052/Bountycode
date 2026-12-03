"""Study routes — today's plan and activity recording.

Provides the /api/v1/study/today endpoint used as the fallback today-plan
source by the frontend. Uses the real daily planner and skill assessment
services (Session 2 intelligence layer).

The /activity endpoint is server-authoritative: clients submit a reference
to a completed server-graded attempt plus their supported action. The server
resolves correctness, scores, and rewards from the authoritative attempt
record — never from client-supplied values.

For backward compatibility with existing frontend consumers, the endpoint
also accepts the legacy format (activity_type, score, activity_data,
award_reward) and forwards it through the canonical pipeline.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional
from uuid import UUID, uuid4

from app.middleware.auth import get_current_user
from app.services.daily_planner import get_daily_plan

router = APIRouter(prefix="/api/v1/study", tags=["study"])


class ActivityRecord(BaseModel):
    """Client submits a reference to a completed server-graded attempt.

    The server resolves score, correctness, and rewards from the attempt
    record — the client cannot fabricate them.

    Legacy fields (activity_type, score, activity_data, award_reward) are
    accepted for backward compatibility but are not authoritative.
    """
    attempt_id: Optional[str] = None
    activity_type: str = "practice"
    action: str = "submit"
    score: Optional[float] = None
    activity_data: Dict[str, Any] = {}
    award_reward: bool = True
    metadata: Dict[str, Any] = {}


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
async def get_study_today(user=Depends(get_current_user), budget_minutes: Optional[int] = None):
    """Get today's personalized study plan.

    Returns tasks from the daily planner (new learning, practice, DSA,
    aptitude, revision, reviews, repairs) with a clear next action.
    """
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    if budget_minutes is not None and not 0 <= budget_minutes <= 720:
        raise HTTPException(status_code=422, detail="Study budget must be between 0 and 720 minutes")
    plan = await get_daily_plan(str(uid), study_budget_minutes=budget_minutes)
    return {
        "success": True,
        "data": plan,
        "source": "daily_planner",
    }


@router.post("/activity")
async def record_study_activity(activity: ActivityRecord, user=Depends(get_current_user)):
    """Record a learning activity through the canonical pipeline.

    Server-authoritative when attempt_id is provided: resolves score and
    correctness from the referenced attempt record.

    Legacy mode (no attempt_id): forwards activity_type, score, and
    metadata through record_learning_activity for downstream validation.
    Clients cannot set mastery outcomes or fabricate rewards.
    """
    from app.services.adaptive_learning import record_learning_activity

    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    event: Dict[str, Any] = {
        "activity_type": activity.activity_type,
        "action": activity.action,
        "activity_data": {**activity.activity_data, **activity.metadata},
        # award_reward is resolved server-side from attempt evidence
    }

    if activity.attempt_id:
        # Validate attempt_id is a valid UUID
        try:
            UUID(activity.attempt_id)
        except (ValueError, AttributeError):
            raise HTTPException(status_code=400, detail="Invalid attempt_id")
        event["attempt_id"] = activity.attempt_id
    elif activity.score is not None:
        # Legacy: score provided but not authoritative — downstream validates
        event["score"] = activity.score
        event["award_reward"] = activity.award_reward

    result = await record_learning_activity(str(uid), event)
    return {"success": True, "result": result}
