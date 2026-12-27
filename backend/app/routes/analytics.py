from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from typing import Literal
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from app.services.founder_analytics import (
    REPAIR_RETEST_COMPLETED,
    clean_page,
    normalize_journey_signal,
    record_event,
    record_journey_signal,
    record_page,
)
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
    event: str = Field(default="page_view", min_length=1, max_length=100)
    path: str = Field(default="", max_length=255)
    properties: dict = Field(default_factory=dict)
    timestamp: str | None = None
    analytics_consent: Literal["granted"] | None = None
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=255)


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
    # Analytics is optional.  No event enters the founder aggregate unless the
    # browser has explicitly granted analytics consent.
    if body.analytics_consent != "granted":
        return {"accepted": False}
    user_id = UUID(user["id"]) if user else None
    properties = dict(body.properties or {})
    if body.event == "page_view":
        normalized_path = clean_page(body.path)
        if normalized_path is None:
            return {"accepted": False}
        inserted = await record_page(
            session, path=normalized_path, user_id=user_id,
            device="unknown", source="unknown", country="",
            idempotency_key=body.idempotency_key,
        )
    elif body.event == REPAIR_RETEST_COMPLETED:
        if normalize_journey_signal(body.event, properties) is None:
            return {"accepted": False}
        inserted = await record_journey_signal(
            session,
            event=body.event,
            properties=properties,
            user_id=user_id,
            analytics_consent=body.analytics_consent,
            idempotency_key=body.idempotency_key,
        )
    else:
        properties.pop("code", None)
        properties["path"] = body.path or properties.get("path", "")
        inserted = await record_event(
            session, event=body.event, properties=properties,
            user_id=user_id, idempotency_key=body.idempotency_key,
        )
    response = {"accepted": True}
    if body.idempotency_key:
        response["deduplicated"] = not inserted
    return response
