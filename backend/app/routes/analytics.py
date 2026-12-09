from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from app.database import get_session
from app.middleware.auth import optional_get_current_user
from app.middleware.auth import get_current_user
from app.services.analytics import (
    get_overview,
    get_funnel,
    get_skill_progression,
    get_company_stats,
    get_insights,
)

router = APIRouter(prefix="/api/v1/analytics", tags=["analytics"])


@router.get("/overview")
async def overview(user=Depends(get_current_user)):
    return await get_overview(user["id"])


@router.get("/funnel")
async def funnel(user=Depends(get_current_user)):
    return await get_funnel(user["id"])


@router.get("/skills")
async def skills(user=Depends(get_current_user)):
    return await get_skill_progression(user["id"])


@router.get("/companies")
async def companies(user=Depends(get_current_user)):
    return await get_company_stats(user["id"])


@router.get("/insights")
async def insights(user=Depends(get_current_user)):
    return await get_insights(user["id"])


class PageViewEvent(BaseModel):
    event: str = "page_view"
    path: str = Field(min_length=1, max_length=255)


@router.post("/track", status_code=202)
async def track_page_view(
    body: PageViewEvent,
    session: AsyncSession = Depends(get_session),
    user=Depends(optional_get_current_user),
):
    """Accept bounded page views; never accept user-supplied ownership or IP."""
    if body.event != "page_view" or not body.path.startswith("/") or "//" in body.path:
        raise HTTPException(400, "Invalid page view")
    await session.execute(text("""
        insert into public.analytics_events
            (event, path, user_id, meta, timestamp, date, hour)
        values (
            'page_view', :path, :user_id, '{}'::jsonb,
            now(), to_char(now() at time zone 'UTC', 'YYYY-MM-DD'),
            extract(hour from now() at time zone 'UTC')::int
        )
    """), {"path": body.path, "user_id": UUID(user["id"]) if user else None})
    return {"accepted": True}
