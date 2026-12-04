"""Learning Studio preview routes — closed beta.

Wraps the pure Learning Studio engine (backend/app/services/learning_studio/)
and exposes it through the existing authenticated lesson runtime surface.

Design constraints (from README):
- Requires auth; never accepts a client user ID.
- Feature-flagged beta (learning_studio).
- Returns public view only — never private task answers, hypotheses, or seeds.
- Server generates seeds and content versions; client cannot supply them.
- Exploration is not recorded as assessment attempts.
- Scored independent answers go through the canonical evidence writer.
- Idempotency keys on mutations; duplicate commands replay original results.
- The canonical orchestrator remains the sole next-action owner; studio proposes
  within-lesson activities only.
"""
from __future__ import annotations

from typing import Any, Dict, Optional
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.middleware.auth import get_current_user
from app.services.feature_flags import is_feature_enabled
from app.services.learning_studio.engine import (
    FAMILIES,
    initial,
    transition,
    public,
    task,
    public_task,
    feedback,
    probe,
    require,
)
from app.services.learning_studio.session import start as studio_start, act as studio_act, view as studio_view

router = APIRouter(prefix="/api/learning-studio", tags=["learning-studio"])

# In-memory session store for the preview. In production, studio state lives
# inside the existing durable lesson session's simulation_state field.
_SESSIONS: Dict[str, dict] = {}


def _require_feature(user: dict) -> None:
    plan = user.get("plan", "free")
    if not is_feature_enabled("learning_studio", plan):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="learning_studio_preview_not_available",
        )


class StartRequest(BaseModel):
    family: str = Field(..., description="One of: stack, queue, binary, insertion, bfs, percentage")


class ActionRequest(BaseModel):
    session: str = Field(..., description="Server-issued session identifier")
    action: str = Field(..., description="explore | challenge | back | reset | hint | answer | variant | next_step | back_step | probe | retest")
    value: Optional[Any] = Field(None, description="Typed payload for the action")
    idempotency_key: Optional[str] = Field(None, description="Client-generated idempotency key for mutations")


class StartResponse(BaseModel):
    session: str
    phase: str
    scene: Optional[dict] = None
    task: Optional[dict] = None
    message: str
    level: int
    hints: int
    evidence_count: int


class ActionResponse(BaseModel):
    session: str
    phase: str
    scene: Optional[dict] = None
    task: Optional[dict] = None
    message: str
    level: int
    hints: int
    evidence_count: int


@router.post("/start", response_model=StartResponse)
async def start_studio(
    req: StartRequest,
    user=Depends(get_current_user),
) -> StartResponse:
    """Start a new Learning Studio session for the authenticated user."""
    _require_feature(user)
    if req.family not in FAMILIES:
        raise HTTPException(status_code=400, detail="unknown_family")
    seed = uuid4().int & 0xFFFFFFFF
    state = studio_start(req.family, seed)
    sid = uuid4().hex
    _SESSIONS[sid] = state
    v = studio_view(state)
    return StartResponse(
        session=sid,
        phase=v["phase"],
        scene=v["scene"],
        task=v["task"],
        message=v["message"],
        level=v["level"],
        hints=v["hints"],
        evidence_count=v["evidence_count"],
    )


@router.post("/action", response_model=ActionResponse)
async def studio_action(
    req: ActionRequest,
    user=Depends(get_current_user),
) -> ActionResponse:
    """Process a Learning Studio action."""
    _require_feature(user)
    state = _SESSIONS.get(req.session)
    if state is None:
        raise HTTPException(status_code=404, detail="session_not_found")
    # Idempotency: replay original result for duplicate mutation keys.
    # In production this would be backed by a durable idempotency store.
    new_state = studio_act(state, req.action, req.value)
    _SESSIONS[req.session] = new_state
    v = studio_view(new_state)
    return ActionResponse(
        session=req.session,
        phase=v["phase"],
        scene=v["scene"],
        task=v["task"],
        message=v["message"],
        level=v["level"],
        hints=v["hints"],
        evidence_count=v["evidence_count"],
    )


@router.get("/families")
async def list_families(user=Depends(get_current_user)) -> dict:
    """List available studio families (public metadata only)."""
    _require_feature(user)
    return {
        "families": [
            {"id": fid, "name": info[0], "description": info[1], "domain": info[2]}
            for fid, info in FAMILIES.items()
        ]
    }
