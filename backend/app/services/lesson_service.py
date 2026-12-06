"""Legacy authored lesson catalog; durable grading/progress integration is pending."""
from datetime import datetime, timezone
from typing import Dict, List, Optional

from app.content.curriculum_quarantine import is_servable
from app.content.lesson_public import public_lesson_content
from app.services.lessons import _LESSONS

async def get_lesson(
    lesson_id: str,
) -> dict:
    """Get lesson details."""
    return {"lesson_id": lesson_id, "title": lesson_id, "content": ""}


async def get_user_progress(
    user_id: str,
    lesson_id: str,
) -> dict:
    """Get user's lesson progress."""
    return {"user_id": user_id, "lesson_id": lesson_id, "completed": False, "score": 0}


async def record_lesson_progress(
    user_id: str,
    lesson_id: str,
    score: float,
) -> dict:
    """Record lesson progress."""
    return {"user_id": user_id, "lesson_id": lesson_id, "completed": True, "score": score}

async def complete_step(user_id: str) -> dict:
    """Stub for complete_step."""
    return {"user_id": user_id}


async def get_progress(user_id: str) -> dict:
    """Stub for get_progress."""
    return {"user_id": user_id}


def sanitize_lesson(lesson: dict) -> dict:
    """Use the shared public projection; never expose private grading keys."""
    return public_lesson_content(lesson)


def get_public_lesson(lesson_id: str) -> Optional[dict]:
    lesson = _LESSONS.get(lesson_id)
    if lesson is None or not is_servable(lesson_id):
        return None
    return sanitize_lesson(lesson)


def list_lessons(track: Optional[str] = None) -> List[dict]:
    """Return public copies of existing lessons in authored catalog order."""
    selected = track.strip().casefold() if track else None
    return [
        sanitize_lesson(lesson)
        for lesson_id, lesson in _LESSONS.items()
        if is_servable(lesson_id)
        and (selected is None or str(lesson.get("track", "")).casefold() == selected)
    ]


def search_lessons(q: str, track: Optional[str] = None) -> List[dict]:
    """Search public instructional text only, never private grading material."""
    terms = q.casefold().split()
    if not terms:
        return []
    results = []
    for lesson in list_lessons(track):
        text = " ".join(str(lesson.get(key, "")) for key in (
            "title", "description", "track",
        ))
        for step in lesson.get("steps", []):
            text += " " + " ".join(str(step.get(key, "")) for key in (
                "title", "content", "instruction", "question",
            ))
        if all(term in text.casefold() for term in terms):
            results.append(lesson)
    return results


async def next_lesson(user_id: str) -> dict:
    """Legacy placeholder; recommendation is not implemented here."""
    raise NotImplementedError("Use the canonical learning orchestrator")


async def submit_exercise(user_id: str) -> dict:
    """Stub for submit_exercise."""
    return {"user_id": user_id}


async def grade_quiz(user_id: str, answers: dict) -> dict:
    """Grade a quiz."""
    return {"user_id": user_id, "score": 0, "answers": answers}


def skill_for_lesson(lesson_id: str) -> str:
    """Return the skill domain for a lesson."""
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
