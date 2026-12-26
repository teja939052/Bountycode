"""Admin analytics API. Every read requires server-side owner authorization."""
from fastapi import APIRouter, Depends, Response, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_session_no_commit
from app.middleware.auth import require_admin
from app.services import admin_analytics as queries
from app.services.founder_analytics import founder_overview
from app.models.identity import User

router = APIRouter(prefix="/api/v1/analytics/admin", tags=["analytics-admin"])


@router.get("/realtime")
async def admin_realtime(
    admin=Depends(require_admin), session: AsyncSession = Depends(get_session_no_commit)
):
    return await queries.realtime(session)


@router.get("/visitors")
async def admin_visitors(
    days: int = 30, admin=Depends(require_admin),
    session: AsyncSession = Depends(get_session_no_commit),
):
    return await queries.visitors(session, days)


@router.get("/pages")
async def admin_pages(
    days: int = 7, admin=Depends(require_admin),
    session: AsyncSession = Depends(get_session_no_commit),
):
    return await queries.pages(session, days)


@router.get("/features")
async def admin_features(
    days: int = 30, admin=Depends(require_admin),
    session: AsyncSession = Depends(get_session_no_commit),
):
    return await queries.features(session, days)


@router.get("/hourly")
async def admin_hourly(
    days: int = 7, admin=Depends(require_admin),
    session: AsyncSession = Depends(get_session_no_commit),
):
    return await queries.hourly(session, days)


@router.get("/geo")
async def admin_geo(
    days: int = 30, admin=Depends(require_admin),
    session: AsyncSession = Depends(get_session_no_commit),
):
    return await queries.geo(session, days)


@router.get("/retention")
async def admin_retention(
    days: int = 30, admin=Depends(require_admin),
    session: AsyncSession = Depends(get_session_no_commit),
):
    return await queries.retention(session, days)


@router.get("/users")
async def admin_users(
    days: int = 30, limit: int = 50, admin=Depends(require_admin),
    session: AsyncSession = Depends(get_session_no_commit),
):
    return await queries.users(session, days, limit)


@router.get("/summary")
async def admin_summary(
    admin=Depends(require_admin), session: AsyncSession = Depends(get_session_no_commit)
):
    return await queries.summary(session)


@router.get("/compiler-visual")
async def admin_compiler_visual(
    days: int = Query(7, ge=1, le=90),
    admin=Depends(require_admin),
    session: AsyncSession = Depends(get_session_no_commit),
):
    """Show BountyForge cache, worker-failure and unsupported-syntax rates."""
    try:
        return await queries.compiler_visual(session, days)
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

@router.get("/overview")
async def founder_overview_route(
    response: Response,
    days: int = Query(30, ge=1, le=90),
    admin=Depends(require_admin),
    session: AsyncSession = Depends(get_session_no_commit),
):
    """Real adoption, student activity and page-view history. Owner only."""
    response.headers["Cache-Control"] = "private, no-store"
    return await founder_overview(session, days)


@router.get("/directory")
async def founder_user_directory(
    response: Response,
    page: int = Query(1, ge=1, le=10000),
    limit: int = Query(25, ge=1, le=100),
    admin=Depends(require_admin),
    session: AsyncSession = Depends(get_session_no_commit),
):
    """Paginated, explicit-projection account directory: never export credentials."""
    response.headers["Cache-Control"] = "private, no-store"
    total = (await session.execute(select(func.count()).select_from(User))).scalar_one()
    result = await session.execute(
        select(User.id, User.name, User.email, User.email_verified, User.plan,
               User.google_id.is_not(None).label("has_google"),
               User.supabase_auth_user_id.is_not(None).label("has_supabase"),
               User.created_at, User.last_active)
        .order_by(User.created_at.desc(), User.id)
        .offset((page - 1) * limit).limit(limit)
    )
    rows = result.mappings().all()
    return {"total": total, "page": page, "limit": limit,
            "users": [{"id": str(row["id"]), "name": row["name"],
                       "email": row["email"], "email_verified": row["email_verified"],
                       "plan": row["plan"],
                       "login_method": ("Supabase linked" if row["has_supabase"] else
                                        "Google linked" if row["has_google"] else
                                        "Legacy email/password"),
                       "created_at": row["created_at"], "last_active": row["last_active"]}
                      for row in rows]}
