from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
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
from app.models.operations import AnalyticsEvent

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
    event: str = Field(default="page_view", min_length=2, max_length=100, pattern=r"^[a-z][a-z0-9_.-]*$")
    path: str | None = Field(default=None, min_length=1, max_length=255)
    properties: dict[str, object] = Field(default_factory=dict)

    @field_validator("properties")
    @classmethod
    def bounded_properties(cls, value: dict[str, object]) -> dict[str, object]:
        if len(value) > 32:
            raise ValueError("at most 32 analytics properties are allowed")
        return value


LEARNING_EVENTS = {
    "lesson_started", "discovery_completed", "hint_used", "build_attempted",
    "build_failed", "build_passed", "transfer_attempted", "mastery_achieved",
    "boss_started", "boss_passed", "next_level_started", "map_view",
    "map_repair_open", "map_sail", "compiler_visual_evidence",
}


def _safe_properties(properties: dict[str, object]) -> dict[str, object]:
    """Keep telemetry useful while preventing source/output or large blobs from being stored."""
    safe: dict[str, object] = {}
    for key, value in properties.items():
        if not isinstance(key, str) or len(key) > 64:
            continue
        lowered = key.lower()
        if lowered in {"source", "code", "stdout", "stderr", "input", "stdin", "answer", "token"}:
            continue
        if isinstance(value, bool) or value is None:
            safe[key] = value
        elif isinstance(value, (int, float)) and abs(value) <= 1_000_000_000:
            safe[key] = value
        elif isinstance(value, str) and len(value) <= 240:
            safe[key] = value
    return safe


@router.post("/track", status_code=202)
async def track_page_view(
    request: Request,
    body: PageViewEvent,
    session: AsyncSession = Depends(get_session),
    user=Depends(optional_get_current_user),
):
    """Record privacy-minimal product telemetry; never trust identity from JSON.

    The route is shared by the existing learning analytics client and the
    BountyForge evidence bridge. Evidence is deliberately metrics-only: source
    code, program output and input are rejected before persistence.
    """
    if request.headers.get("Sec-GPC") == "1" or request.headers.get("DNT") == "1":
        return {"accepted": False}
    if body.event == "page_view":
        normalized_path = clean_page(body.path or "")
        if normalized_path is None:
            return {"accepted": False}
        await record_page(
            session, path=normalized_path,
            user_id=UUID(user["id"]) if user else None,
            device="unknown", source="unknown", country="",
        )
        return {"accepted": True}

    if body.event not in LEARNING_EVENTS:
        raise HTTPException(422, "Unsupported analytics event")
    safe_properties = _safe_properties(body.properties)
    event_id = safe_properties.get("event_id")
    if body.event == "compiler_visual_evidence" and isinstance(event_id, str):
        user_id = UUID(user["id"]) if user else None
        existing = await session.execute(
            select(AnalyticsEvent.id)
            .where(
                AnalyticsEvent.event_type == body.event,
                AnalyticsEvent.properties["event_id"].as_string() == event_id,
                AnalyticsEvent.user_id.is_(None) if user_id is None else AnalyticsEvent.user_id == user_id,
            )
            .limit(1)
        )
        if existing.scalar_one_or_none() is not None:
            return {"accepted": True, "deduplicated": True}
    session.add(AnalyticsEvent(
        user_id=UUID(user["id"]) if user else None,
        event_type=body.event,
        properties=safe_properties,
    ))
    # The unique index in migration 004 closes the concurrent retry race that
    # a read-before-insert check cannot close by itself. Flush here so the
    # endpoint can acknowledge a duplicate without waiting for dependency
    # teardown to commit and surface an IntegrityError.
    if body.event == "compiler_visual_evidence" and isinstance(event_id, str) and hasattr(session, "flush"):
        try:
            await session.flush()
        except IntegrityError:
            await session.rollback()
            return {"accepted": True, "deduplicated": True}
    return {"accepted": True}
