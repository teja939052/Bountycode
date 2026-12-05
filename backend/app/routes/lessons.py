"""Lesson routes — interactive coding curriculum (reuses existing infra).

Answer keys never leave the server: every response passes through
``sanitize_lesson``. Static routes are declared before ``/{lesson_id}`` so
``/progress`` and ``/next`` are not swallowed by the dynamic route.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.middleware.auth import get_current_user
from app.content.curriculum_quarantine import is_servable
from app.services.lesson_service import (
    list_lessons,
    search_lessons,
    get_public_lesson,
    get_progress,
    complete_step,
    sanitize_lesson,
    submit_exercise,
    next_lesson,
)

router = APIRouter(prefix="/api/v1/lessons", tags=["lessons"])


class LessonStart(BaseModel):
    lesson_id: str


class ExerciseSubmit(BaseModel):
    lesson_id: str
    step_id: str
    code: str = ""
    answer: Optional[str] = None


@router.get("")
async def list_all_lessons(track: Optional[str] = None):
    """List all lessons, optionally filtered by track."""
    return {"lessons": [await sanitize_lesson(l) for l in await list_lessons(track=track) if is_servable(l.get("slug") or l.get("id") or "")]}


@router.get("/search")
async def search_lessons_route(q: str, track: Optional[str] = None):
    """Search lessons by title, description, or step content."""
    return {
        "lessons": [await sanitize_lesson(l) for l in await search_lessons(q, track=track) if is_servable(l.get("slug") or l.get("id") or "")],
        "query": q,
    }


@router.get("/progress")
async def get_lesson_progress(user=Depends(get_current_user)):
    """Get the user's lesson progress."""
    return await get_progress(user["id"])


@router.get("/next")
async def get_next_lesson(user=Depends(get_current_user)):
    """Get the next recommended lesson."""
    progress = await get_progress(user["id"])
    current = progress.get("current_lesson")
    lesson = await next_lesson(user["id"], current)
    if not lesson or not is_servable(lesson.get("slug") or lesson.get("id") or ""):
        return {"lesson": None, "message": "No eligible next lesson available."}
    return {"lesson": await sanitize_lesson(lesson)}


@router.get("/{lesson_id}")
async def get_lesson_route(lesson_id: str):
    """Get a single lesson with its steps (answer keys stripped)."""
    lesson = await get_public_lesson(lesson_id) if is_servable(lesson_id) else None
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    return await sanitize_lesson(lesson)


@router.post("/step")
async def complete_lesson_step(req: ExerciseSubmit, user=Depends(get_current_user)):
    """Grade and complete a lesson step."""
    if not is_servable(req.lesson_id):
        raise HTTPException(status_code=404, detail="Lesson not available")
    try:
        return await complete_step(
            user_id=user["id"],
            lesson_id=req.lesson_id,
            step_id=req.step_id,
            code=req.code,
            answer=req.answer,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/exercise")
async def submit_lesson_exercise(req: ExerciseSubmit, user=Depends(get_current_user)):
    """Submit a lesson exercise answer."""
    if not is_servable(req.lesson_id):
        raise HTTPException(status_code=404, detail="Lesson not available")
    try:
        return await submit_exercise(
            user_id=user["id"],
            lesson_id=req.lesson_id,
            step_id=req.step_id,
            code=req.code,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
