"""Legacy lesson catalog routes.

Read endpoints use the existing authored catalog and shared public projection.
Legacy write/progress endpoints fail explicitly until they are wired to the
canonical PostgreSQL evidence owner. No fabricated grades, XP or completion.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.middleware.auth import get_current_user
from app.services.lesson_service import (
    list_lessons,
    search_lessons,
    get_public_lesson,
)

router = APIRouter(prefix="/api/v1/lessons", tags=["lessons"])


class ExerciseSubmit(BaseModel):
    lesson_id: str
    step_id: str
    code: str = ""
    answer: Optional[str] = None


def _unavailable() -> HTTPException:
    return HTTPException(
        status_code=503,
        detail="Legacy lesson grading and progress are not connected to the canonical learning service.",
    )


@router.get("")
async def list_all_lessons(track: Optional[str] = None):
    return {"lessons": list_lessons(track=track)}


@router.get("/search")
async def search_lessons_route(q: str, track: Optional[str] = None):
    return {"lessons": search_lessons(q, track=track), "query": q}


@router.get("/progress")
async def get_lesson_progress(user=Depends(get_current_user)):
    raise _unavailable()


@router.get("/next")
async def get_next_lesson(user=Depends(get_current_user)):
    raise _unavailable()


@router.get("/{lesson_id}")
async def get_lesson_route(lesson_id: str):
    lesson = get_public_lesson(lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404, detail="Lesson not found")
    return lesson


@router.post("/step")
async def complete_lesson_step(req: ExerciseSubmit, user=Depends(get_current_user)):
    raise _unavailable()


@router.post("/exercise")
async def submit_lesson_exercise(req: ExerciseSubmit, user=Depends(get_current_user)):
    raise _unavailable()
