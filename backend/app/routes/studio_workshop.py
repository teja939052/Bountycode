"""Studio workshop preview routes — owner-scoped, idempotency-keyed.

Mounted under /api/learning-studio/workshop behind the existing
learning_studio feature flag (rollout 0%). No production evidence or
mastery writes.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Any
from secrets import randbits

from app.middleware.auth import get_current_user
from app.routes.learning_studio import identity
from app.services.learning_studio.workshop import inventory
from app.services.learning_studio.workshop_store import WorkshopStore

router = APIRouter(prefix="/api/learning-studio/workshop", tags=["studio-workshop"])
store = WorkshopStore()


class Start(BaseModel):
    lesson: str = Field(min_length=1, max_length=100)


class Action(BaseModel):
    session: str = Field(min_length=1, max_length=64)
    action: str = Field(min_length=1, max_length=32)
    value: Any = None
    idempotency_key: str = Field(min_length=1, max_length=128)


@router.post("/catalog")
async def catalog(user=Depends(get_current_user)):
    identity(user)
    return {"lessons": inventory()}


@router.post("/start")
async def start(req: Start, user=Depends(get_current_user)):
    owner = identity(user)
    try:
        return store.create(owner, req.lesson, randbits(32))
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@router.post("/action")
async def action(req: Action, user=Depends(get_current_user)):
    owner = identity(user)
    try:
        return store.action(owner, req.session, req.action, req.value, req.idempotency_key)
    except KeyError as e:
        raise HTTPException(404, "Session not found") from e
    except (ValueError, TypeError) as e:
        raise HTTPException(409 if "conflict" in str(e) else 400, str(e)) from e
