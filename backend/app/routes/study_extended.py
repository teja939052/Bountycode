"""Retired study-engine placeholders; canonical planner and assessment own learner state."""
from fastapi import APIRouter, Depends, HTTPException

from app.middleware.auth import get_current_user


router = APIRouter(prefix="/api/v1/study", tags=["study-engine"])


@router.get("/30-day-plan")
async def get_30_day_plan(role: str, company: str = "", user=Depends(get_current_user)):
    """A 30-day forecast is unavailable until backed by the canonical planner."""
    raise HTTPException(
        status_code=503,
        detail="Use the canonical study horizon and weekly plan; a 30-day forecast is not connected",
    )


@router.post("/mock-oa/diagnose")
async def post_mock_oa_diagnosis(responses: dict, user=Depends(get_current_user)):
    """Mock OA diagnosis is unavailable until connected to an owned assessment."""
    raise HTTPException(
        status_code=503,
        detail="Mock OA diagnosis requires an owned server-graded assessment session",
    )
