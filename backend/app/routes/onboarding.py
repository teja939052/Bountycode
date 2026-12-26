"""Durable onboarding compatibility routes.

The current learner experience is intentionally short: choose a goal and one
follow-up target, then enter the Journey. These routes keep older clients
working while persisting that state in the existing ``users.onboarding`` JSON
field. No parallel onboarding collection or local-only completion is created.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.database import get_session
from app.middleware.auth import get_current_user
from app.models.identity import User

router = APIRouter(prefix="/api/v1/onboarding", tags=["onboarding"])

ONBOARDING_KEY = "onboarding_v1"
TARGET_STEP = "v3-target"


class OnboardingPreferences(BaseModel):
    model_config = ConfigDict(extra="allow")

    step_id: Optional[str] = Field(default=None, max_length=100)
    completed: Optional[bool] = None
    goal: Optional[str] = Field(default=None, max_length=80)
    role: Optional[str] = Field(default=None, max_length=120)
    company: Optional[str] = Field(default=None, max_length=120)
    language: Optional[str] = Field(default=None, max_length=30)
    preparation_level: Optional[str] = None
    target_companies: Optional[List[str]] = None
    deadline_days: Optional[int] = Field(default=None, ge=0, le=3650)
    study_time_minutes: Optional[int] = Field(default=None, ge=0, le=720)
    study_days_per_week: Optional[int] = Field(default=None, ge=0, le=7)
    previous_preparation: Optional[str] = None
    career_goals: Optional[List[str]] = None
    tech_interests: Optional[List[str]] = None
    preferences: Optional[Dict[str, bool]] = None


def _quest_steps() -> list[dict[str, Any]]:
    return [{
        "id": TARGET_STEP,
        "title": "Choose your preparation path",
        "description": "Pick a goal and one follow-up target. You can refine your plan later.",
        "type": "target",
    }]


def _state(onboarding: dict[str, Any]) -> dict[str, Any]:
    saved = onboarding.get(ONBOARDING_KEY) or {}
    completed_steps = list(saved.get("completed_steps") or [])
    complete = bool(saved.get("completed"))
    return {
        "completed_steps": completed_steps,
        "overall_progress": 100 if complete else 0,
        "is_complete": complete,
        "completed": complete,
        "current_step": 1 if not complete else 2,
    }


def _apply_payload(existing: dict[str, Any] | None, payload: dict[str, Any]) -> dict[str, Any]:
    """Pure merge used by the route and contract tests."""
    onboarding = dict(existing or {})
    saved = dict(onboarding.get(ONBOARDING_KEY) or {})
    values = {key: value for key, value in payload.items() if value is not None}
    step_id = values.get("step_id")
    values.pop("step_id", None)
    values.pop("completed", None)
    saved.update(values)
    if step_id:
        completed_steps = list(saved.get("completed_steps") or [])
        if step_id not in completed_steps:
            completed_steps.append(step_id)
        saved["completed_steps"] = completed_steps
    if step_id == TARGET_STEP or payload.get("completed") is True:
        saved["completed"] = True
        saved["completed_at"] = datetime.now(timezone.utc).isoformat()
    onboarding[ONBOARDING_KEY] = saved

    # Preserve a small legacy projection consumed by existing planner/profile
    # readers without inventing another persistence model.
    for key in ("goal", "role", "company", "language", "target_companies", "deadline_days", "study_time_minutes", "study_days_per_week"):
        if key in saved:
            onboarding[key] = saved[key]
    return onboarding


async def _owned_user(user_id: str, session) -> User:
    try:
        uid = UUID(str(user_id))
    except (TypeError, ValueError) as exc:
        raise HTTPException(401, "Unauthenticated") from exc
    account = await session.get(User, uid)
    if account is None:
        raise HTTPException(404, "User not found")
    return account


@router.get("/quest")
async def get_quest(user=Depends(get_current_user), session=Depends(get_session)):
    account = await _owned_user(user["id"], session)
    state = _state(dict(account.onboarding or {}))
    return {"user_id": str(account.id), "quest": {"steps": _quest_steps()}, **state}


@router.post("/complete")
async def complete_step(data: OnboardingPreferences, user=Depends(get_current_user), session=Depends(get_session)):
    account = await _owned_user(user["id"], session)
    account.onboarding = _apply_payload(account.onboarding, data.model_dump(exclude_none=True))
    state = _state(dict(account.onboarding or {}))
    return {"user_id": str(account.id), "step": data.step_id or TARGET_STEP, "saved": True, **state}


@router.get("/status")
async def get_status(user=Depends(get_current_user), session=Depends(get_session)):
    account = await _owned_user(user["id"], session)
    return {"user_id": str(account.id), **_state(dict(account.onboarding or {}))}


@router.get("/preferences")
async def get_preferences(user=Depends(get_current_user), session=Depends(get_session)):
    account = await _owned_user(user["id"], session)
    onboarding = dict(account.onboarding or {})
    saved = dict(onboarding.get(ONBOARDING_KEY) or {})
    return {"user_id": str(account.id), "preferences": saved}


@router.post("/preferences")
async def save_preferences(data: OnboardingPreferences, user=Depends(get_current_user), session=Depends(get_session)):
    account = await _owned_user(user["id"], session)
    payload = data.model_dump(exclude_none=True)
    account.onboarding = _apply_payload(account.onboarding, payload)
    return {"user_id": str(account.id), "saved": True, "preferences": dict(account.onboarding.get(ONBOARDING_KEY) or {})}


@router.post("/restart")
async def restart(user=Depends(get_current_user), session=Depends(get_session)):
    account = await _owned_user(user["id"], session)
    onboarding = dict(account.onboarding or {})
    onboarding.pop(ONBOARDING_KEY, None)
    account.onboarding = onboarding
    return {"user_id": str(account.id), "restarted": True, **_state(onboarding)}
