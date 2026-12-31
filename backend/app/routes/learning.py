"""Legacy learning endpoints; authoritative study APIs own learner state."""

from fastapi import APIRouter, Depends, HTTPException

from app.middleware.auth import get_current_user

router = APIRouter(prefix="/api/v1/learning", tags=["learning"])


@router.post("/path", deprecated=True)
async def get_learning_path(user_id: str, skill_id: str, user=Depends(get_current_user)):
    """Retired path stub: the server-owned Today planner is the supported entry."""
    if str(user.get("id")) != user_id:
        raise HTTPException(status_code=404, detail="Learning path not found")
    raise HTTPException(status_code=503, detail="Legacy learning path is unavailable; use /api/v1/study/today")


@router.post("/activity", deprecated=True)
async def record_activity(event: dict, user=Depends(get_current_user)):
    """Do not acknowledge unpersisted or client-asserted learning activity."""
    raise HTTPException(status_code=503, detail="Legacy activity recording is unavailable; use /api/v1/study/activity")
