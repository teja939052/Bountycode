"""Legacy exam API held closed until a reviewed, persistent grader is connected."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Any, Optional

from app.middleware.auth import get_current_user

router = APIRouter(prefix="/api/v1/exam", tags=["exam"])
BLOCKED = "Exam sessions are unavailable until reviewed questions, owner-bound persistence and a verified grader are connected"


class StartReq(BaseModel):
    topic: Optional[str] = None
    category: Optional[str] = None
    difficulty: Optional[str] = None
    count: int = 10
    duration_minutes: int = 20
    difficulty_mix: Optional[dict] = None
    seed: Optional[int] = None


class AnswerReq(BaseModel):
    attempt_id: str
    question_id: str
    answer: Any


def _unavailable():
    raise HTTPException(status_code=503, detail=BLOCKED)


@router.post("/start")
async def start(req: StartReq, user=Depends(get_current_user)):
    _unavailable()


@router.post("/answer")
async def answer(req: AnswerReq, user=Depends(get_current_user)):
    _unavailable()


@router.post("/complete")
async def complete(attempt_id: str, user=Depends(get_current_user)):
    _unavailable()


@router.get("/report/{attempt_id}")
async def report(attempt_id: str, user=Depends(get_current_user)):
    _unavailable()


@router.get("/history")
async def history(user=Depends(get_current_user)):
    _unavailable()


@router.post("/repair/{topic}")
async def repair(topic: str, count: int = 5, user=Depends(get_current_user)):
    _unavailable()


@router.post("/reassess/{topic}")
async def reassess(topic: str, count: int = 5, user=Depends(get_current_user)):
    _unavailable()


@router.post("/diagnose/{attempt_id}")
async def diagnose(attempt_id: str, user=Depends(get_current_user)):
    _unavailable()
