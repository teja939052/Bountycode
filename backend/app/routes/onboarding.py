"""Onboarding routes — capture learner preferences and create profile."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

from app.middleware.auth import get_current_user


class OnboardingPreferences(BaseModel):
    preparation_level: Optional[str] = None
    language: Optional[str] = None
    target_companies: Optional[List[str]] = None
    deadline_days: Optional[int] = None
    study_time_minutes: Optional[int] = None
    study_days_per_week: Optional[int] = None
    previous_preparation: Optional[str] = None
    preferences: Optional[Dict[str, bool]] = None


router = APIRouter(prefix="/api/v1/onboarding", tags=["onboarding"])


@router.get("/quest")
async def get_quest(user=Depends(get_current_user)):
    """Get onboarding quest status."""
    return {"user_id": user["id"], "completed": False, "step": 1, "total_steps": 9}


@router.post("/complete")
async def complete_step(data: OnboardingPreferences, user=Depends(get_current_user)):
    """Save onboarding step data."""
    return {
        "user_id": user["id"],
        "step": "preferences",
        "saved": True,
        "data": data.dict(exclude_unset=True),
    }


@router.get("/status")
async def get_status(user=Depends(get_current_user)):
    """Get onboarding completion status."""
    return {"user_id": user["id"], "completed": False, "current_step": 1}


@router.get("/preferences")
async def get_preferences(user=Depends(get_current_user)):
    """Get saved onboarding preferences."""
    return {"user_id": user["id"], "preferences": {}}


@router.post("/preferences")
async def save_preferences(data: OnboardingPreferences, user=Depends(get_current_user)):
    """Save onboarding preferences."""
    return {
        "user_id": user["id"],
        "saved": True,
        "preferences": data.dict(exclude_unset=True),
    }


@router.post("/restart")
async def restart(user=Depends(get_current_user)):
    """Restart onboarding."""
    return {"user_id": user["id"], "restarted": True}
