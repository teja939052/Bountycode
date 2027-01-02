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
    try:
        return await update_integrations(user["id"], platform, username)
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/readiness-score")
async def readiness_score(user=Depends(get_current_user)):
    """Project canonical evidence-based readiness without treating unknown as zero."""
    from app.services.skill_assessment import get_readiness_score

    result = await get_readiness_score(str(user["id"]))
    assessed = int(result.get("assessed_skills", 0) or 0)
    level = result.get("readiness_level", "not_assessed")
    score = result.get("overall_readiness") if assessed > 0 and level != "not_assessed" else None
    return {
        "score": score,
        "status": "assessed" if score is not None else "not_assessed",
        "readiness_level": level,
        "assessed_skills": assessed,
        "distinct_skills": int(result.get("distinct_skills", 0) or 0),
    }
