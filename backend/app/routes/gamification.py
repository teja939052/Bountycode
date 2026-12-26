"""Gamification routes — PostgreSQL-backed, no MongoDB."""
from fastapi import APIRouter, Depends, HTTPException
from app.middleware.auth import get_current_user
from app.database import get_session
from sqlalchemy import select
from uuid import UUID
from app.models.gamification import Badge, GamificationProfile
from app.models.identity import User
from app.services.gamification_core import normalize_badge_ids

router = APIRouter(prefix="/api/v1/gamification", tags=["gamification"])


@router.get("/profile")
async def get_gamification_profile(user=Depends(get_current_user), session=Depends(get_session)):
    """Get user's gamification profile."""
    profile = await session.get(GamificationProfile, UUID(user["id"]))
    if profile is None:
        return {"user_id": user["id"], "xp": 0, "level": 1, "coins": 0, "stars": 0, "streak": 0, "badges": [], "has_profile": False}
    return {"user_id":user["id"],"xp":profile.xp,"level":profile.level,"coins":profile.coins,
            "stars":profile.stars,"streak":profile.streak,"badges":normalize_badge_ids(profile.badges),"has_profile":True}


@router.get("/leaderboard")
async def get_leaderboard(user=Depends(get_current_user), session=Depends(get_session)):
    """Read the server-authoritative XP leaderboard without exposing PII."""
    rows = (
        await session.execute(
            select(GamificationProfile, User.name)
            .join(User, User.id == GamificationProfile.user_id)
            .order_by(GamificationProfile.xp.desc(), GamificationProfile.updated_at.asc())
            .limit(50)
        )
    ).all()
    leaderboard = [
        {
            "rank": index,
            "user_id": str(profile.user_id),
            "name": name or "Learner",
            "xp": profile.xp,
            "level": profile.level,
            "streak": profile.streak,
        }
        for index, (profile, name) in enumerate(rows, start=1)
    ]
    return {"leaderboard": leaderboard, "total": len(leaderboard)}

@router.get("/badges")
async def get_badges(user=Depends(get_current_user), session=Depends(get_session)):
    """Read the active catalogue and the canonical profile's earned badge IDs."""
    profile = await session.get(GamificationProfile, UUID(user["id"]))
    earned = set(normalize_badge_ids(profile.badges)) if profile else set()
    rows = (await session.execute(select(Badge).where(Badge.is_active.is_(True)).order_by(Badge.badge_id))).scalars().all()
    badges = [{"id": row.badge_id, "name": row.name, "description": row.description,
               "earned": row.badge_id in earned} for row in rows]
    known = {row.badge_id for row in rows}
    badges.extend({"id": badge_id, "name": badge_id.replace("_", " ").title(),
                   "description": None, "earned": True} for badge_id in sorted(earned - known))
    return {"badges": badges}
