"""Tier limits and plan enforcement — PostgreSQL-backed, no MongoDB."""

from datetime import datetime, timezone
from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.middleware.auth import get_current_user, require_plan
from app.config import get_settings
from app.services.usage import check_and_reset_monthly_usage, get_usage_stats
from app.repositories.identity import UserRepository

router = APIRouter(prefix="/api/v1/tiers", tags=["tiers"])
settings = get_settings()

TIER_LIMITS = {
    "free": {
        "interviews_per_month": 3,
        "resume_reviews_per_month": 3,
        "aptitude_tests_per_month": 5,
        "daily_compiler_runs": 20,
        "daily_ai_questions": 5,
        "problems_per_day": 10,
        "ai_mistakes_per_day": 3,
        "mock_interviews_per_month": 1,
        "learning_modules": "basic",
        "company_tags_visible": 1,
        "leaderboard_access": False,
        "community_access": True,
    },
    "pro": {
        "interviews_per_month": 999,
        "resume_reviews_per_month": 999,
        "aptitude_tests_per_month": 999,
        "daily_compiler_runs": 999,
        "daily_ai_questions": 999,
        "problems_per_day": 999,
        "ai_mistakes_per_day": 999,
        "mock_interviews_per_month": 999,
        "learning_modules": "full",
        "company_tags_visible": 53,
        "leaderboard_access": True,
        "community_access": True,
    },
    "lifetime": {
        "interviews_per_month": 999,
        "resume_reviews_per_month": 999,
        "aptitude_tests_per_month": 999,
        "daily_compiler_runs": 999,
        "daily_ai_questions": 999,
        "problems_per_day": 999,
        "ai_mistakes_per_day": 999,
        "mock_interviews_per_month": 999,
        "learning_modules": "full",
        "company_tags_visible": 999,
        "leaderboard_access": True,
        "community_access": True,
    },
}


@router.get("/limits")
async def get_tier_limits(user=Depends(get_current_user)):
    usage=await get_usage_stats(user["id"])
    plan=usage["plan"]
    limits=TIER_LIMITS.get(plan,TIER_LIMITS["free"])
    mapping={"interviews_per_month":"interviews_used","resume_reviews_per_month":"resumes_used","aptitude_tests_per_month":"aptitude_used","mock_interviews_per_month":"company_mocks_used"}
    remaining={k: max(0,limits[k]-usage[v]) if type(limits[k]) is int and type(usage.get(v)) is int else None for k,v in mapping.items()}
    return {"plan":plan,"limits":limits,"usage":usage,"remaining":remaining}


@router.post("/check-usage")
async def check_usage(request:dict,user=Depends(get_current_user)):
    from app.services.usage import can_use_feature
    if type(request.get("amount",1)) is not int or request.get("amount",1)!=1:
        raise HTTPException(422,"Only a single feature usage check is supported")
    allowed,reason=await can_use_feature(user["id"],request.get("feature"))
    return {"allowed":allowed,"reason":reason}
