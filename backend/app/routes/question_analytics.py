"""Read-only student and founder question analytics projections.

This module intentionally exposes GET routes only.  Learning and grading writes
remain owned by the canonical learning/question services.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session_no_commit
from app.middleware.auth import get_current_user, require_admin
from app.services.question_analytics import (
    get_founder_question_analytics,
    get_question_analytics,
)


router = APIRouter(prefix="/api/v1/question-analytics", tags=["question-analytics"])


def _consent_granted(request: Request, consent: Literal["granted", "denied"] | None) -> bool:
    """Match the existing analytics convention: explicit grant and no GPC/DNT."""
    if request.headers.get("Sec-GPC") == "1" or request.headers.get("DNT") == "1":
        return False
    return consent == "granted" or request.headers.get("X-Analytics-Consent") == "granted"


@router.get("/me")
async def student_question_analytics(
    request: Request,
    response: Response,
    days: int = Query(30, ge=1, le=365),
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=100),
    analytics_consent: Literal["granted", "denied"] | None = Query(default=None),
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session_no_commit),
):
    """Return one student's persisted question/learning projection."""
    response.headers["Cache-Control"] = "private, no-store"
    return await get_question_analytics(
        session,
        user["id"],
        window_days=days,
        consent_granted=_consent_granted(request, analytics_consent),
        detail_page=page,
        detail_page_size=page_size,
    )


@router.get("")
async def student_question_analytics_alias(
    request: Request,
    response: Response,
    days: int = Query(30, ge=1, le=365),
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=100),
    analytics_consent: Literal["granted", "denied"] | None = Query(default=None),
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session_no_commit),
):
    """Short alias for clients that do not use the ``/me`` suffix."""
    response.headers["Cache-Control"] = "private, no-store"
    return await get_question_analytics(
        session,
        user["id"],
        window_days=days,
        consent_granted=_consent_granted(request, analytics_consent),
        detail_page=page,
        detail_page_size=page_size,
    )


@router.get("/founder")
async def founder_question_analytics(
    request: Request,
    response: Response,
    days: int = Query(30, ge=1, le=365),
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=100),
    analytics_consent: Literal["granted", "denied"] | None = Query(default=None),
    _admin=Depends(require_admin),
    session: AsyncSession = Depends(get_session_no_commit),
):
    """Return a cohort aggregate for an authenticated admin/founder.

    The service suppresses small cohorts and the endpoint never returns user
    identifiers or raw answer/code payloads.
    """
    response.headers["Cache-Control"] = "private, no-store"
    if not _consent_granted(request, analytics_consent):
        raise HTTPException(
            status_code=403,
            detail={
                "code": "analytics_consent_required",
                "message": "Founder analytics requires explicit analytics consent and does not run under GPC/DNT.",
            },
        )
    return await get_founder_question_analytics(
        session,
        window_days=days,
        consent_granted=True,
        detail_page=page,
        detail_page_size=page_size,
    )
