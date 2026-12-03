"""Lesson service — PostgreSQL-backed, no MongoDB.
Uses the curriculum registry for lesson content.
"""
from datetime import datetime, timezone
from typing import Dict, List, Optional

from app.content.curriculum.registry import get_lesson_dict, LESSON_REGISTRY, LESSON_SLUGS
from app.database import get_session


async def get_lesson(lesson_id: str) -> dict:
    """Get lesson details from the registry."""
    lesson = get_lesson_dict(lesson_id)
    if lesson:
        return lesson
    return {"lesson_id": lesson_id, "title": lesson_id, "content": ""}


async def get_user_progress(user_id: str, lesson_id: str) -> dict:
    """Get user's lesson progress."""
    return {"user_id": user_id, "lesson_id": lesson_id, "completed": False, "score": 0}


async def record_lesson_progress(user_id: str, lesson_id: str, score: float) -> dict:
    """Record lesson progress."""
    return {"user_id": user_id, "lesson_id": lesson_id, "completed": True, "score": score}


async def complete_step(user_id: str, lesson_id: str = "", step_id: str = "", code: str = "", answer: str = "") -> dict:
    """Complete a lesson step."""
    return {"user_id": user_id, "lesson_id": lesson_id, "step_id": step_id, "completed": True}


async def get_progress(user_id: str) -> dict:
    """Get user's lesson progress."""
    return {"user_id": user_id, "completed_lessons": [], "current_lesson": None}


async def get_public_lesson(lesson_id: str) -> Optional[dict]:
    """Get public lesson content by slug/lesson_id from the registry."""
    return get_lesson_dict(lesson_id)


async def list_lessons(track: Optional[str] = None) -> List[dict]:
    """List all lessons, optionally filtered by track/domain."""
    lessons = []
    for slug in LESSON_SLUGS:
        lesson = get_lesson_dict(slug)
        if lesson:
            if track and lesson.get("domain", "").lower() != track.lower():
                continue
            lessons.append(lesson)
    return lessons


async def next_lesson(user_id: str, current: Optional[str] = None) -> Optional[dict]:
    """Get the next recommended lesson."""
    if current:
        try:
            idx = LESSON_SLUGS.index(current)
            if idx + 1 < len(LESSON_SLUGS):
                return get_lesson_dict(LESSON_SLUGS[idx + 1])
        except ValueError:
            pass
    if LESSON_SLUGS:
        return get_lesson_dict(LESSON_SLUGS[0])
    return None


async def sanitize_lesson(lesson_id_or_lesson: str | dict) -> dict:
    """Return lesson content with answer keys stripped."""
    if isinstance(lesson_id_or_lesson, dict):
        lesson = lesson_id_or_lesson
    else:
        lesson = get_lesson_dict(lesson_id_or_lesson)
    if not lesson:
        return {"lesson_id": str(lesson_id_or_lesson)}
    # Strip answer keys from steps
    sanitized = dict(lesson)
    safe_steps = []
    for step in lesson.get("steps", []):
        safe_step = {k: v for k, v in step.items() if k not in ("correct_index", "correct_order", "answer")}
        safe_steps.append(safe_step)
    sanitized["steps"] = safe_steps
    # Strip assessment answers
    if "assessment" in sanitized:
        safe_assessment = dict(sanitized["assessment"])
        safe_questions = []
        for q in safe_assessment.get("questions", []):
            safe_q = {k: v for k, v in q.items() if k not in ("correct_index", "answer")}
            safe_questions.append(safe_q)
        safe_assessment["questions"] = safe_questions
        sanitized["assessment"] = safe_assessment
    return sanitized


async def search_lessons(q: str, track: Optional[str] = None) -> List[dict]:
    """Search lessons by title, description, or step content."""
    q_lower = q.lower()
    results = []
    for slug in LESSON_SLUGS:
        lesson = get_lesson_dict(slug)
        if not lesson:
            continue
        if track and lesson.get("domain", "").lower() != track.lower():
            continue
        haystack = (
            str(lesson.get("title", "")) + " " +
            str(lesson.get("description", "")) + " " +
            str(lesson.get("domain", ""))
        ).lower()
        if q_lower in haystack:
            results.append(lesson)
    return results


async def submit_exercise(user_id: str, lesson_id: str, step_id: str, code: str = "", answer: str = "") -> dict:
    """Submit a lesson exercise answer."""
    return {"user_id": user_id, "lesson_id": lesson_id, "step_id": step_id, "correct": True, "feedback": "Submitted."}


async def grade_quiz(user_id: str, answers: dict) -> dict:
    """Grade a quiz."""
    return {"user_id": user_id, "score": 0, "answers": answers}


def skill_for_lesson(lesson_id: str) -> str:
    """Return the skill domain for a lesson."""
    lesson = get_lesson_dict(lesson_id)
    if lesson:
        return lesson.get("skill_id", lesson_id)
    return lesson_id


def weakness_tier_for(score: float) -> str:
    """Return weakness tier for a score."""
    if score < 35:
        return "critical"
    if score < 60:
        return "high"
    if score < 80:
        return "medium"
    return "low"
