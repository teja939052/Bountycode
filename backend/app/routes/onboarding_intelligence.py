"""Intelligent onboarding routes.

Provides /api/v1/onboarding/intelligent-start for short adaptive diagnostic
+ learner profiling. Collects only the information needed to personalize
the journey.
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from app.middleware.auth import get_current_user
from app.services.onboarding_intelligence import start_onboarding

router = APIRouter(prefix="/api/v1/onboarding", tags=["onboarding-intelligence"])


class IntelligentStartRequest(BaseModel):
    preparation_level: str  # absolute_beginner | intermediate | placement_focused
    primary_language: str  # python | c | cpp | java
    target_companies: Optional[List[str]] = None
    deadline_days: Optional[int] = None
    study_time_minutes_per_day: Optional[int] = None
    study_days_per_week: Optional[int] = None
    previous_preparation: Optional[str] = None
    career_goals: Optional[List[str]] = None
    diagnostic_answers: Optional[Dict[str, Any]] = None


@router.post("/intelligent-start")
async def intelligent_start(
    request: IntelligentStartRequest,
    user=Depends(get_current_user),
):
    """Start intelligent onboarding.

    Returns the learner profile, diagnostic questions (if needed), and
    first lesson recommendation. Absolute beginners skip the diagnostic.
    """
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    result = await start_onboarding(
        user_id=str(uid),
        preparation_level=request.preparation_level,
        primary_language=request.primary_language,
        target_companies=request.target_companies,
        deadline_days=request.deadline_days,
        study_time_minutes_per_day=request.study_time_minutes_per_day,
        study_days_per_week=request.study_days_per_week,
        previous_preparation=request.previous_preparation,
        career_goals=request.career_goals,
        diagnostic_answers=request.diagnostic_answers,
    )
    return {"success": True, **result}
