"""Student-facing question learning flow endpoints.

This router exposes one coherent A-to-Z adapter while keeping authority in the
existing compiler, release, PostgreSQL learning, diagnosis, repair and
released-assessment services.  It never accepts a client score or diagnosis.
"""
from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.database import get_session
from app.middleware.auth import get_current_user
from app.services.question_learning_flow import QuestionLearningFlowService


router = APIRouter(prefix="/api/v1/question-learning", tags=["question-learning"])


class PersistSubmissionRequest(BaseModel):
    """Reference an already persisted compiler submission.

    Score, test outcomes, code, and release metadata are deliberately absent:
    the adapter reads them from PostgreSQL and the current trusted release.
    """

    submission_id: UUID


def _user_id(user: dict) -> str:
    value = user.get("id") or user.get("_id")
    if not value:
        # ``get_current_user`` normally handles this, but keep the boundary
        # explicit for direct route invocation and test doubles.
        from fastapi import HTTPException

        raise HTTPException(401, "Unauthenticated")
    return str(value)


@router.post("/attempts")
async def persist_attempt_evidence(
    body: PersistSubmissionRequest,
    user=Depends(get_current_user),
    session=Depends(get_session),
):
    """Persist/project evidence from one owned, server-graded submission."""

    return await QuestionLearningFlowService(session).persist_submission(
        _user_id(user), body.submission_id
    )


@router.get("/attempts/{attempt_id}")
async def get_attempt_evidence(
    attempt_id: UUID,
    user=Depends(get_current_user),
    session=Depends(get_session),
):
    """Return the owned attempt and append-only evidence projection."""

    return await QuestionLearningFlowService(session).project_attempt(
        _user_id(user), attempt_id
    )


@router.post("/attempts/{attempt_id}/diagnose")
async def diagnose_question_attempt(
    attempt_id: UUID,
    user=Depends(get_current_user),
    session=Depends(get_session),
):
    """Diagnose only persisted, trusted independent failure evidence."""

    return await QuestionLearningFlowService(session).diagnose(_user_id(user), attempt_id)


@router.post("/attempts/{attempt_id}/repair")
async def get_guided_repair_mission(
    attempt_id: UUID,
    user=Depends(get_current_user),
    session=Depends(get_session),
):
    """Return an owned repair mission and safe guided steps.

    Mission completion is not accepted here; the existing independent retest
    route remains the only authority that can resolve a repair obligation.
    """

    return await QuestionLearningFlowService(session).guided_repair(_user_id(user), attempt_id)


@router.post("/attempts/{attempt_id}/retest")
async def start_independent_retest(
    attempt_id: UUID,
    user=Depends(get_current_user),
    session=Depends(get_session),
):
    """Start/resume a fresh released assessment with hints disabled."""

    return await QuestionLearningFlowService(session).start_independent_retest(
        _user_id(user), attempt_id
    )


@router.get("/next")
@router.get("/recommendation")
async def next_question_recommendation(
    attempt_id: Optional[UUID] = Query(default=None),
    skill_id: Optional[str] = Query(default=None, min_length=1, max_length=255),
    user=Depends(get_current_user),
    session=Depends(get_session),
):
    """Select the next repair/retest/practice action from trusted state."""

    return await QuestionLearningFlowService(session).next_recommendation(
        _user_id(user), attempt_id=attempt_id, skill_id=skill_id
    )


__all__ = ["router"]
