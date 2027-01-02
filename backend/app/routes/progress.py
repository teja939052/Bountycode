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
async def get_progress_overview(user=Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    """Get persisted learning activity and evidence-backed skill progress."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    user_id = UUID(str(uid))
    skills = await get_user_skills(str(uid))
    readiness = await get_readiness_score(str(uid))
    due_reviews = await get_due_reviews(str(uid), limit=5)
    open_repairs = await get_open_repairs(str(uid))

    mastered = [s for s in skills if s.get("mastery_probability", 0) >= 0.80]
    developing = [s for s in skills if 0.30 <= s.get("mastery_probability", 0) < 0.80]
    not_assessed = [s for s in skills if s.get("status") == "insufficient_evidence"]
    assessed_skills = int(readiness.get("assessed_skills") or 0)
    recent_rows = (await session.execute(
        select(LearningAttempt.id, LearningAttempt.question_id, LearningAttempt.activity_type,
               LearningAttempt.score, LearningAttempt.passed, LearningAttempt.created_at)
        .where(LearningAttempt.user_id == user_id)
        .order_by(LearningAttempt.created_at.desc(), LearningAttempt.id.desc())
        .limit(5)
    )).all()
    recent_activity = [{
        "attempt_id": str(attempt_id),
        "question_id": question_id,
        "activity_type": activity_type,
        "score": score,
        "passed": bool(passed),
        "created_at": created_at.isoformat() if created_at else None,
    } for attempt_id, question_id, activity_type, score, passed, created_at in recent_rows]

    return {
        "user_id": str(uid),
        "total_skills": len(skills),
        "skills_mastered": len(mastered),
        "skills_developing": len(developing),
        "skills_not_assessed": len(not_assessed),
        "overall_readiness": readiness.get("overall_readiness") if assessed_skills else None,
        "readiness_level": readiness.get("readiness_level", "not_assessed"),
        "assessed_skills": assessed_skills,
        "due_reviews": due_reviews,
        "open_repairs": open_repairs,
        "recent_activity": recent_activity,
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
    """Get topic mastery using assessed skills only; preserve unassessed state."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    skills = await get_user_skills(str(uid))
    topics = {}
    for skill in skills:
        topic = skill.get("topic", "unknown")
        if topic not in topics:
            topics[topic] = {"skills": [], "avg_mastery": None,
                             "mastered": 0, "assessed_skills": 0, "not_assessed_skills": 0}
        topics[topic]["skills"].append(skill)
        if skill.get("status") == "insufficient_evidence":
            topics[topic]["not_assessed_skills"] += 1
            continue
        topics[topic]["assessed_skills"] += 1
        if skill.get("mastery_probability", 0) >= 0.80:
            topics[topic]["mastered"] += 1

    for data in topics.values():
        assessed = [skill["mastery_probability"] for skill in data["skills"]
                    if skill.get("status") != "insufficient_evidence"]
        if assessed:
            data["avg_mastery"] = round(sum(assessed) / len(assessed) * 100, 1)

    return {
        "user_id": str(uid),
        "topics": topics,
    }

@router.get("/weekly-goal")
async def get_weekly_goal(user=Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    """Project the saved weekly schedule and persisted active days.

    Learning attempts establish activity days; they do not establish time spent.
    """
    from zoneinfo import ZoneInfo
    from sqlalchemy import func
    from app.models.identity import User

    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")
    user_id = UUID(str(uid))
    account = await session.get(User, user_id)
    if account is None:
        raise HTTPException(status_code=404, detail="User not found")

    preferences = ((account.onboarding or {}).get("preparation_preferences_v1") or {})
    weekday_minutes = preferences.get("weekday_minutes")
    if not isinstance(weekday_minutes, list) or len(weekday_minutes) != 7 or any(
        type(minutes) is not int or not 0 <= minutes <= 720 for minutes in weekday_minutes
    ):
        weekday_minutes = [30, 30, 30, 30, 30, 0, 0]
        goal_source = "default_schedule"
    else:
        goal_source = "saved_preferences"

    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    week_start = today - timedelta(days=today.weekday())
    attempt_day = func.date(func.timezone("Asia/Kolkata", LearningAttempt.created_at))
    rows = (await session.execute(
        select(attempt_day).where(
            LearningAttempt.user_id == user_id,
            attempt_day >= week_start,
            attempt_day <= today,
        ).distinct()
    )).all()
    active_days = len({day for (day,) in rows if day is not None})
    planned_days = sum(minutes > 0 for minutes in weekday_minutes)
    percentage = round(min(100, active_days / planned_days * 100), 1) if planned_days else 0.0

    return {
        "user_id": str(uid),
        "weekly_goal_minutes": sum(weekday_minutes),
        "planned_study_days": planned_days,
        "active_days": active_days,
        "percentage": percentage,
        "goal_met": bool(planned_days and active_days >= planned_days),
        "goal_source": goal_source,
        "completed_minutes": None,
        "time_tracking_status": "unavailable",
        "week_start": week_start.isoformat(),
        "as_of": today.isoformat(),
    }
