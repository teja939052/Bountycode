"""Gamification routes — PostgreSQL-backed, no MongoDB."""
from fastapi import APIRouter, Depends, HTTPException
from app.middleware.auth import get_current_user
from app.database import get_session
from sqlalchemy import select
from uuid import UUID
from app.models.gamification import GamificationProfile

router = APIRouter(prefix="/api/v1/gamification", tags=["gamification"])


@router.get("/profile")
async def get_gamification_profile(user=Depends(get_current_user), session=Depends(get_session)):
    """Get user's gamification profile."""
    profile = await session.get(GamificationProfile, UUID(user["id"]))
    if profile is None:
        return {"user_id": user["id"], "xp": 0, "level": 1, "coins": 0, "stars": 0, "streak": 0, "badges": [], "has_profile": False}
    return {"user_id":user["id"],"xp":profile.xp,"level":profile.level,"coins":profile.coins,
            "stars":profile.stars,"streak":profile.streak,"badges":profile.badges or [],"has_profile":True}


@router.get("/leaderboard")
async def get_leaderboard(user=Depends(get_current_user)):
    """Get gamification leaderboard."""
    return {"leaderboard": []}