"""Authenticated closed preview. No production evidence or rewards are written."""
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Any

from app.middleware.auth import get_current_user
from app.services.feature_flags import is_feature_enabled
from app.services.learning_studio.engine import FAMILIES
from app.services.learning_studio.preview_store import PreviewStore

router = APIRouter(prefix="/api/learning-studio", tags=["learning-studio"])
store = PreviewStore()


def identity(user):
    uid = user.get("id") if isinstance(user, dict) else getattr(user, "id", None)
    plan = user.get("plan", "free") if isinstance(user, dict) else getattr(user, "plan", "free")
    if not uid:
        raise HTTPException(401, "Authenticated identity required")
    if not is_feature_enabled("learning_studio", plan):
        raise HTTPException(403, "learning_studio_preview_not_available")
    return str(uid)


class StartRequest(BaseModel):
    family: str = Field(min_length=1, max_length=64)


class ActionRequest(BaseModel):
    session: str = Field(min_length=1, max_length=64)
    action: str = Field(min_length=1, max_length=64)
    value: Any = None
    idempotency_key: str = Field(min_length=1, max_length=128)


@router.post("/start")
async def start_studio(req: StartRequest, user=Depends(get_current_user)):
    owner = identity(user)
    try:
        return store.create(owner, req.family, uuid4().int & 0xFFFFFFFF)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@router.post("/action")
async def studio_action(req: ActionRequest, user=Depends(get_current_user)):
    owner = identity(user)
    try:
        return store.action(owner, req.session, req.action, req.value, req.idempotency_key)
    except KeyError as e:
        raise HTTPException(404, "session_not_found") from e
    except (ValueError, TypeError) as e:
        raise HTTPException(409 if "conflict" in str(e) else 400, str(e)) from e


@router.get("/families")
async def list_families(user=Depends(get_current_user)):
    identity(user)
    return {"families": [{"id": k, "name": v[0], "description": v[1], "domain": v[2]} for k, v in FAMILIES.items()]}
