"""Computational Thinking diagnostic routes.

Endpoints:
- POST   /api/v1/ct-diagnostic/sessions          — create a diagnostic session
- GET    /api/v1/ct-diagnostic/sessions/{id}     — get session state
- GET    /api/v1/ct-diagnostic/sessions/{id}/next — get next question
- POST   /api/v1/ct-diagnostic/sessions/{id}/answer — submit an answer
- POST   /api/v1/ct-diagnostic/sessions/{id}/complete — complete session
- GET    /api/v1/ct-diagnostic/sessions/{id}/results — get results
- POST   /api/v1/ct-diagnostic/sessions/{id}/repair — create repair plan
- POST   /api/v1/ct-diagnostic/sessions/{id}/verify-resolution — verify misconception resolution
"""

from fastapi import APIRouter, Depends, HTTPException, Path
from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional

from app.middleware.auth import get_current_user
from app.services.ct_diagnostic import (
    create_diagnostic_session,
    get_diagnostic_session,
    get_next_diagnostic_question,
    submit_diagnostic_answer,
    complete_diagnostic_session,
    get_diagnostic_results,
    create_repair_from_diagnostic,
    verify_misconception_resolution,
)

router = APIRouter(prefix="/api/v1/ct-diagnostic", tags=["ct-diagnostic"])


class CreateSessionRequest(BaseModel):
    skill_id: str = Field(..., description="CT skill ID to diagnose")
    objective_id: Optional[str] = Field(None, description="Specific learning objective")


class SubmitAnswerRequest(BaseModel):
    question_id: str = Field(..., description="Question being answered")
    answer: Any = Field(..., description="Student's answer (server-graded)")
    time_spent_seconds: int = Field(0, ge=0)
    hints_used: int = Field(0, ge=0)


class CompleteSessionRequest(BaseModel):
    pass


class RepairRequest(BaseModel):
    misconception_code: str = Field(..., description="Misconception ID to repair")


class VerifyResolutionRequest(BaseModel):
    misconception_code: str = Field(..., description="Misconception ID")
    retest_passed: bool = Field(..., description="Whether the retest passed")
    retest_unassisted: bool = Field(True, description="Whether the retest was unassisted")


@router.post("/sessions")
async def create_session(
    request: CreateSessionRequest,
    user=Depends(get_current_user),
):
    """Create a new CT diagnostic session."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    try:
        result = await create_diagnostic_session(
            user_id=str(uid),
            skill_id=request.skill_id,
            objective_id=request.objective_id,
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/sessions/{session_id}")
async def get_session_state(
    session_id: str = Path(...),
    user=Depends(get_current_user),
):
    """Get the current state of a diagnostic session."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    try:
        return await get_diagnostic_session(session_id, str(uid))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/sessions/{session_id}/next")
async def next_question(
    session_id: str = Path(...),
    user=Depends(get_current_user),
):
    """Get the next unanswered diagnostic question."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    try:
        return await get_next_diagnostic_question(session_id, str(uid))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/sessions/{session_id}/answer")
async def submit_answer(
    session_id: str = Path(...),
    request: SubmitAnswerRequest = ...,
    user=Depends(get_current_user),
):
    """Submit an answer to a diagnostic question (server-graded)."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    try:
        return await submit_diagnostic_answer(
            session_id=session_id,
            user_id=str(uid),
            question_id=request.question_id,
            answer=request.answer,
            time_spent_seconds=request.time_spent_seconds,
            hints_used=request.hints_used,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/sessions/{session_id}/complete")
async def complete_session(
    session_id: str = Path(...),
    user=Depends(get_current_user),
):
    """Complete a diagnostic session and produce results."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    try:
        return await complete_diagnostic_session(session_id, str(uid))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/sessions/{session_id}/results")
async def get_results(
    session_id: str = Path(...),
    user=Depends(get_current_user),
):
    """Retrieve completed diagnostic results."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    try:
        return await get_diagnostic_results(session_id, str(uid))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/sessions/{session_id}/repair")
async def create_repair(
    session_id: str = Path(...),
    request: RepairRequest = ...,
    user=Depends(get_current_user),
):
    """Create a repair plan for a diagnosed misconception."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    try:
        return await create_repair_from_diagnostic(
            session_id=session_id,
            user_id=str(uid),
            misconception_code=request.misconception_code,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/sessions/{session_id}/verify-resolution")
async def verify_resolution(
    session_id: str = Path(...),
    request: VerifyResolutionRequest = ...,
    user=Depends(get_current_user),
):
    """Verify misconception resolution via independent retest."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    try:
        return await verify_misconception_resolution(
            session_id=session_id,
            user_id=str(uid),
            misconception_code=request.misconception_code,
            retest_passed=request.retest_passed,
            retest_unassisted=request.retest_unassisted,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
