"""Language planner routes.

Endpoints:
- POST   /api/v1/language-planner/daily-plan  — generate language daily plan
- POST   /api/v1/language-planner/roadmap     — generate language roadmap
"""

from fastapi import APIRouter, Depends, HTTPException, Body
from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional

from app.middleware.auth import get_current_user
from app.services.language_planner import (
    get_language_daily_plan,
    get_language_roadmap,
    LanguageDailyPlan,
    LanguageRoadmap,
)

router = APIRouter(prefix="/api/v1/language-planner", tags=["language-planner"])


class DailyPlanRequest(BaseModel):
    user_id: str = Field(..., description="Student user ID")
    language: str = Field(..., description="Programming language: c, cpp, python, java")
    study_budget_minutes: Optional[int] = Field(
        None, description="Available study time in minutes"
    )
    target_date: Optional[str] = Field(
        None, description="Target date (ISO format, defaults to today)"
    )


class RoadmapRequest(BaseModel):
    language: str = Field(..., description="Programming language")
    skill_graph: Dict[str, Any] = Field(..., description="Skill graph with categories")
    timeline_days: int = Field(30, ge=1, le=365, description="Roadmap timeline in days")
    daily_minutes: int = Field(60, ge=10, le=480, description="Daily study minutes")


@router.post("/daily-plan")
async def language_daily_plan(
    request: DailyPlanRequest,
    user=Depends(get_current_user),
):
    """Generate a language-specific daily plan."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    # Verify user owns the requested user_id
    if request.user_id != uid:
        raise HTTPException(status_code=403, detail="Access denied")

    try:
        result = await get_language_daily_plan(
            user_id=request.user_id,
            language=request.language,
            study_budget_minutes=request.study_budget_minutes,
            target_date=request.target_date,
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/roadmap")
async def language_roadmap(
    request: RoadmapRequest,
    user=Depends(get_current_user),
):
    """Generate a language learning roadmap."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    try:
        result = get_language_roadmap(
            language=request.language,
            skill_graph=request.skill_graph,
            timeline_days=request.timeline_days,
            daily_minutes=request.daily_minutes,
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
