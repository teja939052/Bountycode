from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from app.services.founder_analytics import clean_page, record_page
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
    request: Request,
    body: PageViewEvent,
    session: AsyncSession = Depends(get_session),
    user=Depends(optional_get_current_user),
):
    """Count privacy-minimal page views; never trust user identity from event JSON."""
    if request.headers.get("Sec-GPC") == "1" or request.headers.get("DNT") == "1":
        return {"accepted": False}
    if body.event != "page_view":
        raise HTTPException(422, "Unsupported event")
    normalized_path = clean_page(body.path)
    if normalized_path is None:
        return {"accepted": False}
    await record_page(
        session, path=normalized_path,
        user_id=UUID(user["id"]) if user else None,
        device="unknown", source="unknown", country="",
    )
    return {"accepted": True}
