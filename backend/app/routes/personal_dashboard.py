"""Personal dashboard routes — user-scoped PostgreSQL projections."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.middleware.auth import get_current_user
from app.database import get_session
from app.models.identity import User
from app.models.gamification import GamificationProfile
from app.models.learning import LearningAttempt
from app.services.gamification_core import normalize_badge_ids


router = APIRouter(prefix="/api/v1/personal-dashboard", tags=["personal-dashboard"])


@router.get("/overview")
async def get_personal_dashboard(
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Read profile, rewards and learning attempts from their canonical stores."""
    raw_user_id = user.get("id") or user.get("_id")
    if not raw_user_id:
        raise HTTPException(status_code=401, detail="Unauthenticated")
    try:
        user_id = UUID(str(raw_user_id))
    except (ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Unauthenticated")

    user_obj = await session.get(User, user_id)
    if user_obj is None:
        raise HTTPException(status_code=404, detail="User not found")
    profile = await session.get(GamificationProfile, user_id)

    aggregate = (await session.execute(
        select(
            func.count(LearningAttempt.id),
            func.count(LearningAttempt.id).filter(LearningAttempt.passed.is_(True)),
        ).where(LearningAttempt.user_id == user_id)
    )).one()
    total_submissions = int(aggregate[0] or 0)
    total_solved = int(aggregate[1] or 0)
    recent_rows = (await session.execute(
        select(LearningAttempt.id, LearningAttempt.question_id, LearningAttempt.activity_type,
               LearningAttempt.score, LearningAttempt.passed, LearningAttempt.created_at)
        .where(LearningAttempt.user_id == user_id)
        .order_by(LearningAttempt.created_at.desc(), LearningAttempt.id.desc())
        .limit(10)
    )).all()
    recent_activity = [{
        "attempt_id": str(attempt_id),
        "question_id": question_id,
        "activity_type": activity_type,
        "score": score,
        "passed": bool(passed),
        "is_correct": bool(passed),
        "created_at": created_at.isoformat() if created_at else None,
    } for attempt_id, question_id, activity_type, score, passed, created_at in recent_rows]

    return {
        "user_id": str(user_id),
        "name": user_obj.name,
        "email": user_obj.email,
        "plan": user_obj.plan,
        "total_xp": int(profile.xp) if profile else None,
        "current_level": int(profile.level) if profile else None,
        "current_streak": int(profile.streak) if profile else None,
        "total_badges": len(normalize_badge_ids(profile.badges)) if profile else None,
        "total_solved": total_solved,
        "total_submissions": total_submissions,
        "acceptance_rate": round(total_solved / total_submissions * 100, 1) if total_submissions else None,
        "recent_activity": recent_activity,
        "gamification_status": "available" if profile else "not_initialized",
    }
