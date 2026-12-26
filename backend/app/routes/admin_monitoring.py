"""Admin monitoring and operations dashboard — PostgreSQL-backed, no MongoDB."""
from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime, timedelta

from app.utils.timeutil import utcnow
from typing import Optional
import logging

from app.middleware.auth import get_current_user, require_admin
from app.database import get_db, get_session_no_commit  # get_db retained for legacy test patching
from app.models.identity import User
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from app.services import admin_analytics
from app.services.health_checker import get_health_checker
from app.services.feature_flags import get_feature_manager, FeatureStatus

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])

def _get_user_repo(session):
    from app.repositories.identity import UserRepository
    return UserRepository(session)
logger = logging.getLogger(__name__)



@router.get("/dashboard/overview")
async def admin_dashboard_overview(
    admin=Depends(require_admin),
    session: AsyncSession = Depends(get_session_no_commit),
):
    """Accurate users and activity metrics; never infer revenue from subscriptions."""
    stats = await admin_analytics.summary(session)
    paid = stats["plan_counts"]["pro"] + stats["plan_counts"]["lifetime"]
    total = stats["total_users"]
    return {
        "timestamp": utcnow().isoformat(),
        "metrics": {
            "total_users": total,
            "paid_users": paid,
            "paid_percentage": round(100 * paid / total, 2) if total else 0,
            "today_signups": stats["new_today"],
            "active_users_7d": int((await session.execute(
                select(func.count(User.id)).where(User.last_active >= utcnow() - timedelta(days=7))
            )).scalar() or 0),
            "supabase_linked": stats["supabase_linked"],
            "today_revenue": None,
            "estimated_mrr": None,
        },
    }


@router.get("/system/health")
async def system_health_report(admin=Depends(require_admin)):
    """Get comprehensive system health report."""
    try:
        checker = get_health_checker()
        health = await checker.full_health_check()
        return health
    except Exception as e:
        logger.error(f"Health report error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get health report")


@router.get("/feature-flags")
async def list_feature_flags(admin=Depends(require_admin)):
    """List all feature flags and their status."""
    try:
        manager = get_feature_manager()
        flags = await manager.get_all_flags()

        return {
            "feature_flags": [
                {
                    "name": flag.name,
                    "status": flag.status.value,
                    "rollout_percentage": flag.rollout_percentage,
                    "description": flag.description,
                    "users_allowlist": len(flag.users_allowlist),
                    "users_blocklist": len(flag.users_blocklist),
                }
                for flag in flags.values()
            ],
            "total_flags": len(flags),
        }
    except Exception as e:
        logger.error(f"Feature flags error: {e}")
        raise HTTPException(status_code=500, detail="Failed to list feature flags")


@router.post("/feature-flags/{flag_name}/update-status")
async def update_feature_flag_status(
    flag_name: str,
    status: str,
    admin=Depends(require_admin)
):
    """Update feature flag status (enabled/disabled/beta/gradual)."""
    try:
        manager = get_feature_manager()

        valid_statuses = ["disabled", "internal", "beta", "gradual", "enabled"]
        if status not in valid_statuses:
            raise HTTPException(status_code=400, detail=f"Invalid status. Valid: {valid_statuses}")

        await manager.update_flag(flag_name, status=FeatureStatus(status))

        logger.info(f"Admin {admin['id']} updated flag {flag_name} to {status}")

        return {
            "success": True,
            "message": f"Feature flag '{flag_name}' updated to {status}",
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update flag error: {e}")
        raise HTTPException(status_code=500, detail="Failed to update flag")


@router.post("/feature-flags/{flag_name}/set-rollout")
async def set_feature_flag_rollout(
    flag_name: str,
    rollout_percentage: int,
    admin=Depends(require_admin)
):
    """Set feature flag rollout percentage for gradual deployment."""
    try:
        if not 0 <= rollout_percentage <= 100:
            raise HTTPException(status_code=400, detail="Rollout must be 0-100")

        manager = get_feature_manager()
        await manager.update_flag(flag_name, rollout_percentage=rollout_percentage)

        logger.info(f"Admin {admin['id']} set {flag_name} rollout to {rollout_percentage}%")

        return {
            "success": True,
            "message": f"Rollout for '{flag_name}' set to {rollout_percentage}%",
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Set rollout error: {e}")
        raise HTTPException(status_code=500, detail="Failed to set rollout")


@router.get("/users/search")
async def search_users(
    email: Optional[str] = None,
    user_id: Optional[str] = None,
    admin=Depends(require_admin),
    session: AsyncSession = Depends(get_session_no_commit),
):
    """Owner-only bounded search; parameterized queries and UUID validation."""
    if email:
        stmt = select(User).where(User.email.ilike(f"%{email[:128]}%")).limit(50)
    elif user_id:
        try:
            parsed = UUID(user_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid user ID")
        stmt = select(User).where(User.id == parsed).limit(1)
    else:
        raise HTTPException(status_code=400, detail="Provide email or user ID")
    users = (await session.execute(stmt)).scalars().all()
    return {
        "users": [
            {
                "id": str(u.id),
                "email": u.email,
                "name": u.name,
                "plan": u.plan,
                "created_at": u.created_at.isoformat() if u.created_at else None,
                "last_active": u.last_active.isoformat() if u.last_active else None,
                "supabase_linked": u.supabase_auth_user_id is not None,
            }
            for u in users
        ],
        "count": len(users),
    }


@router.get("/revenue/breakdown")
async def revenue_breakdown(
    days: int = 30,
    admin=Depends(require_admin),
    session: AsyncSession = Depends(get_session_no_commit),
):
    """Plan counts only; financial metrics require reconciled billing data."""
    plans = (await session.execute(
        select(User.plan, func.count(User.id)).where(
            User.plan.in_(["pro", "lifetime"])
        ).group_by(User.plan)
    )).all()
    counts = dict(plans)
    return {
        "period_days": max(1, min(90, days)),
        "breakdown": [
            {"plan": plan, "subscriptions": counts.get(plan, 0),
             "total_revenue": None, "revenue_verified": False}
            for plan in ("pro", "lifetime")
        ],
    }
