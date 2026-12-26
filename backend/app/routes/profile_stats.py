"""Profile stats — PostgreSQL-backed, no MongoDB."""

from datetime import datetime, timezone
from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.middleware.auth import get_current_user
from app.services.profile_stats import get_profile_stats, update_integrations

router = APIRouter(prefix="/api/v1/profile", tags=["profile"])


@router.get("/stats")
async def get_stats(user=Depends(get_current_user)):
    return await get_profile_stats(user["id"])


@router.put("/integrations")
async def update_integration(payload: dict, user=Depends(get_current_user)):
    platform = payload.get("platform", "").lower()
    username = payload.get("username", "")
    if platform not in ("github", "leetcode"):
        raise HTTPException(status_code=400, detail="Supported platforms: github, leetcode")
    return await update_integrations(user["id"], platform, username)


@router.get("/readiness-score")
async def readiness_score(user=Depends(get_current_user)):
    stats = await get_profile_stats(user["id"])
    return {
        "readiness_score": stats["score"],
        "score": stats["score"],
        "dsa_score": stats["dsa_score"],
        "aptitude_score": stats["aptitude_score"],
        "behavioral_score": stats["behavioral_score"],
        "resume_score": stats["resume_score"],
        "interview_score": stats["interview_score"],
        "interview_count": stats["interview_count"],
        "coverage": stats["coverage"],
        "gamification": stats["gamification"],
    }
