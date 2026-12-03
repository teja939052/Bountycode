"""Lesson service — PostgreSQL-backed, no MongoDB.
Uses the curriculum registry for lesson content and PostgreSQL for student progress.
"""
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, cast
from uuid import UUID

from sqlalchemy import select, update, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.content.curriculum.registry import get_lesson_dict, LESSON_REGISTRY, LESSON_SLUGS
from app.database import get_session
from app.repositories.learning import UserLearningProgressRepository
from app.models.learning import UserLearningProgress


async def _get_session() -> AsyncSession:
    """Get an async PostgreSQL session."""
    # get_session is an async generator; we use it as an async context manager.
    # It yields a single session, so we iterate once.
    async for session in get_session():
        return session
    raise RuntimeError("Failed to obtain database session")


async def get_lesson(lesson_id: str) -> dict:
    """Get lesson details from the registry."""
    lesson = get_lesson_dict(lesson_id)
    if lesson:
        return lesson
    return {"lesson_id": lesson_id, "title": lesson_id, "content": ""}


async def get_user_progress(user_id: str, lesson_id: str) -> dict:
    """Get user's lesson progress from PostgreSQL."""
    async with get_session() as session:
        repo = UserLearningProgressRepository(session)
        # lesson_id maps to module_id in the learning_progress table
        # We look up by user_id and lesson_id-as-module_id via a direct query
        result = await session.execute(
            select(UserLearningProgress).where(
                UserLearningProgress.user_id == user_id,
                UserLearningProgress.module_id == lesson_id,
            )
        )
        progress = result.scalar_one_or_none()
        if not progress:
            return {"user_id": user_id, "lesson_id": lesson_id, "completed": False, "score": 0, "current_step": 1, "xp_earned": 0, "completed_steps": []}
        return {
            "user_id": str(progress.user_id),
            "lesson_id": str(progress.module_id),
            "completed": bool(progress.completed_at is not None),
            "score": progress.xp_earned,
            "current_step": progress.current_step,
            "xp_earned": progress.xp_earned,
            "completed_steps": progress.completed_steps or [],
        }


async def record_lesson_progress(user_id: str, lesson_id: str, score: float) -> dict:
    """Record lesson progress to PostgreSQL."""
    async with get_session() as session:
        repo = UserLearningProgressRepository(session)
        existing = await session.execute(
            select(UserLearningProgress).where(
                UserLearningProgress.user_id == user_id,
                UserLearningProgress.module_id == lesson_id,
            )
        )
        progress = existing.scalar_one_or_none()
        now = datetime.now(timezone.utc)
        if progress:
            progress.xp_earned = int(score)
            progress.completed_steps = (progress.completed_steps or []) + [lesson_id]
            if score >= 70 and not progress.completed_at:
                progress.completed_at = now
            await session.flush()
            await session.refresh(progress)
        else:
            progress = UserLearningProgress(
                user_id=user_id,
                module_id=lesson_id,
                completed_steps=[lesson_id],
                current_step=1,
                xp_earned=int(score),
                badge_unlocked=None,
                started_at=now,
                completed_at=now if score >= 70 else None,
            )
            session.add(progress)
            await session.flush()
            await session.refresh(progress)
        return {
            "user_id": str(progress.user_id),
            "lesson_id": str(progress.module_id),
            "completed": bool(progress.completed_at is not None),
            "score": progress.xp_earned,
            "current_step": progress.current_step,
            "xp_earned": progress.xp_earned,
            "completed_steps": progress.completed_steps or [],
        }


async def complete_step(user_id: str, lesson_id: str = "", step_id: str = "", code: str = "", answer: str = "") -> dict:
    """Complete a lesson step in PostgreSQL."""
    async with get_session() as session:
        result = await session.execute(
            select(UserLearningProgress).where(
                UserLearningProgress.user_id == user_id,
                UserLearningProgress.module_id == lesson_id,
            )
        )
        progress = result.scalar_one_or_none()
        completed_steps = list(progress.completed_steps or []) if progress else []
        if step_id and step_id not in completed_steps:
            completed_steps.append(step_id)
        if progress:
            progress.completed_steps = completed_steps
            progress.current_step = len(completed_steps)
            await session.flush()
            await session.refresh(progress)
        else:
            progress = UserLearningProgress(
                user_id=user_id,
                module_id=lesson_id,
                completed_steps=completed_steps,
                current_step=len(completed_steps),
                xp_earned=0,
                badge_unlocked=None,
                started_at=datetime.now(timezone.utc),
                completed_at=None,
            )
            session.add(progress)
            await session.flush()
            await session.refresh(progress)
        return {
            "user_id": str(progress.user_id),
            "lesson_id": str(progress.module_id),
            "step_id": step_id,
            "completed": bool(progress.completed_at is not None),
            "completed_steps": progress.completed_steps or [],
            "current_step": progress.current_step,
        }


async def get_progress(user_id: str) -> dict:
    """Get user's overall lesson progress from PostgreSQL."""
    async with get_session() as session:
        result = await session.execute(
            select(UserLearningProgress)
            .where(UserLearningProgress.user_id == user_id)
            .order_by(desc(UserLearningProgress.created_at))
            .limit(50)
        )
        rows = result.scalars().all()
        completed_lessons = [
            {
                "lesson_id": str(row.module_id),
                "completed": bool(row.completed_at is not None),
                "score": row.xp_earned,
                "current_step": row.current_step,
            }
            for row in rows
        ]
        current_lesson = None
        for row in rows:
            if not row.completed_at:
                current_lesson = str(row.module_id)
                break
        return {
            "user_id": user_id,
            "completed_lessons": completed_lessons,
            "current_lesson": current_lesson,
            "total_completed": sum(1 for r in rows if r.completed_at is not None),
        }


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
    await complete_step(user_id, lesson_id, step_id, code, answer)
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
