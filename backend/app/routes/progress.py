"""Progress routes — PostgreSQL-backed, no MongoDB.

Uses Session 2 intelligence services for real skill mastery data.
"""

from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.middleware.auth import get_current_user
from app.database import get_session
from app.models.learning import LearningAttempt
from app.models.gamification import StreakRecord
from app.services.skill_assessment import get_user_skills, get_readiness_score
from app.services.adaptive_learning import get_due_reviews, get_open_repairs

router = APIRouter(prefix="/api/v1/progress", tags=["progress"])


@router.get("/overview")
async def get_progress_overview(user=Depends(get_current_user)):
    """Get user's progress overview with real skill mastery data."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    skills = await get_user_skills(str(uid))
    readiness = await get_readiness_score(str(uid))
    due_reviews = await get_due_reviews(str(uid), limit=5)
    open_repairs = await get_open_repairs(str(uid))

    mastered = [s for s in skills if s.get("mastery_probability", 0) >= 0.80]
    developing = [s for s in skills if 0.30 <= s.get("mastery_probability", 0) < 0.80]
    not_assessed = [s for s in skills if s.get("status") == "insufficient_evidence"]

    return {
        "user_id": str(uid),
        "total_skills": len(skills),
        "skills_mastered": len(mastered),
        "skills_developing": len(developing),
        "skills_not_assessed": len(not_assessed),
        "overall_readiness": readiness.get("overall_readiness", 0),
        "readiness_level": readiness.get("readiness_level", "not_assessed"),
        "due_reviews": due_reviews,
        "open_repairs": open_repairs,
        "recent_activity": [],
    }


@router.get("/heatmap")
async def get_heatmap(user=Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    """Get activity days from persisted learner attempts."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    user_id = UUID(str(uid))
    cutoff = datetime.now(timezone.utc) - timedelta(days=364)
    rows = (await session.execute(
        select(LearningAttempt.created_at).where(
            LearningAttempt.user_id == user_id,
            LearningAttempt.created_at >= cutoff,
        )
    )).all()
    counts = {}
    for (created_at,) in rows:
        if created_at is None:
            continue
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        day = created_at.astimezone(timezone.utc).date().isoformat()
        counts[day] = counts.get(day, 0) + 1
    heatmap = [{"date": day, "count": counts[day], "total": counts[day]}
               for day in sorted(counts)]
    return {
        "user_id": str(uid),
        "heatmap": heatmap,
        "active_days": len(heatmap),
        "total_activities": sum(counts.values()),
        "window_days": 365,
    }


@router.get("/streak")
async def get_streak(user=Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    """Get user's persisted study streak."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    record = await session.get(StreakRecord, UUID(str(uid)))
    last_date = record.last_practice_date if record else None
    current_streak = int(record.current_streak or 0) if record else 0
    today = datetime.now(timezone.utc).date()
    if last_date:
        try:
            if datetime.fromisoformat(last_date).date() < today - timedelta(days=1):
                current_streak = 0
        except ValueError:
            current_streak = 0
            last_date = None
    return {
        "user_id": str(uid),
        "current_streak": current_streak,
        "longest_streak": int(record.longest_streak or 0) if record else 0,
        "last_study_date": last_date,
    }


@router.get("/topic-progress")
async def get_topic_progress(user=Depends(get_current_user)):
    """Get progress by topic."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    skills = await get_user_skills(str(uid))
    topics: Dict[str, Dict[str, Any]] = {}
    for s in skills:
        topic = s.get("topic", "unknown")
        if topic not in topics:
            topics[topic] = {"skills": [], "avg_mastery": 0, "mastered": 0}
        topics[topic]["skills"].append(s)
        if s.get("mastery_probability", 0) >= 0.80:
            topics[topic]["mastered"] += 1

    for topic, data in topics.items():
        probs = [sk.get("mastery_probability", 0) for sk in data["skills"]]
        data["avg_mastery"] = round(sum(probs) / len(probs) * 100, 1) if probs else 0

    return {
        "user_id": str(uid),
        "topics": topics,
    }


@router.get("/weekly-goal")
async def get_weekly_goal(user=Depends(get_current_user)):
    """Get user's weekly study goal."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    return {
        "user_id": str(uid),
        "weekly_goal_minutes": 300,
        "completed_minutes": 0,
        "days_studied": 0,
    }
