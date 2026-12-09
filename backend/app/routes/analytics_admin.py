"""Admin analytics API. Every read requires server-side owner authorization."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session_no_commit
from app.middleware.auth import require_admin
from app.services import admin_analytics as queries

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
