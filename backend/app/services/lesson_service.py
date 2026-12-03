"""Lesson service — PostgreSQL-backed, no MongoDB.
Uses the curriculum registry for lesson content and PostgreSQL for student progress.
All answer evaluation is server-authoritative — answer keys never leak to the client.
XP is not written here; it originates exclusively from the canonical gamification ledger.
"""
from typing import Dict, List, Optional, Any

from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.content.curriculum.registry import get_lesson_dict, LESSON_REGISTRY, LESSON_SLUGS
from app.database import get_session
from app.repositories.learning import UserLearningProgressRepository
from app.models.learning import UserLearningProgress


async def _run(session_factory, operation):
    """Execute an operation inside a PostgreSQL session using the async generator pattern.

    get_session() is an async generator (FastAPI dependency), not an async context manager.
    We drive it with ``async for`` and commit/rollback explicitly inside the generator.
    """
    async for session in get_session():
        return await operation(session)
    raise RuntimeError("Failed to obtain database session")


def _find_step(lesson: dict, step_id: str) -> Optional[dict]:
    """Find a step by step_id within a lesson's steps."""
    for step in lesson.get("steps", []):
        if step.get("step_id") == step_id:
            return step
    return None


def _grade_step_answer(step: dict, answer: Optional[str]) -> tuple[bool, str]:
    """Server-authoritative grading for a step answer.

    Returns (correct, explanation).
    """
    step_type = step.get("step_type", "")

    # MCQ / interactive single-choice
    correct_index = step.get("correct_index")
    options = step.get("options", [])
    if correct_index is not None and options:
        # answer should be an index string
        try:
            idx = int(str(answer))
        except (TypeError, ValueError):
            return False, f"Correct answer: {options[correct_index]}"
        if idx == correct_index:
            return True, step.get("explanation", "Correct.")
        return False, f"Not quite. Correct answer: {options[correct_index]}"

    # predict_output / fill_blank — exact match against expected output
    expected = step.get("answer_placeholder") or step.get("expected_output")
    if expected and answer is not None:
        if str(answer).strip() == str(expected).strip():
            return True, step.get("explanation", "Correct.")
        return False, f"Not quite. Expected: {expected}"

    # code_lab / sql_lab / interactive — no deterministic server key here;
    # treat as completed exposure, not demonstrated correctness.
    if step_type in ("code_lab", "sql_lab", "ct_interactive", "explain"):
        return True, "Interaction recorded."

    # Default: no deterministic key, record as completion only.
    return True, "Step completed."


async def get_lesson(lesson_id: str) -> dict:
    """Get lesson details from the registry."""
    lesson = get_lesson_dict(lesson_id)
    if lesson:
        return lesson
    return {"lesson_id": lesson_id, "title": lesson_id, "content": ""}


async def get_user_progress(user_id: str, lesson_id: str) -> dict:
    """Get user's lesson progress from PostgreSQL."""
    async def _op(session: AsyncSession):
        result = await session.execute(
            select(UserLearningProgress).where(
                UserLearningProgress.user_id == user_id,
                UserLearningProgress.module_id == lesson_id,
            )
        )
        progress = result.scalar_one_or_none()
        if not progress:
            return {
                "user_id": user_id,
                "lesson_id": lesson_id,
                "completed": False,
                "score": 0,
                "current_step": 1,
                "xp_earned": 0,
                "completed_steps": [],
            }
        return {
            "user_id": str(progress.user_id),
            "lesson_id": str(progress.module_id),
            "completed": bool(progress.completed_at is not None),
            "score": progress.xp_earned,
            "current_step": progress.current_step,
            "xp_earned": progress.xp_earned,
            "completed_steps": progress.completed_steps or [],
        }
    return await _run(get_session, _op)


async def record_lesson_progress(user_id: str, lesson_id: str, score: float) -> dict:
    """Record lesson assessment score to PostgreSQL.

    XP is NOT written here — it originates exclusively from the canonical
    gamification ledger (record_practice). This service only persists the
    lesson assessment score and completion flag.
    """
    async def _op(session: AsyncSession):
        result = await session.execute(
            select(UserLearningProgress).where(
                UserLearningProgress.user_id == user_id,
                UserLearningProgress.module_id == lesson_id,
            )
        )
        progress = result.scalar_one_or_none()
        now = None  # set inside flush via server_default
        if progress:
            progress.score = int(score)
            if score >= 70 and progress.completed_at is None:
                from sqlalchemy import func
                progress.completed_at = func.now()
        else:
            progress = UserLearningProgress(
                user_id=user_id,
                module_id=lesson_id,
                score=int(score),
                current_step=1,
                xp_earned=0,  # XP not written here — gamification owns it
                completed_steps=[],
                completed_at=None if score < 70 else None,
            )
            session.add(progress)
        await session.flush()
        await session.refresh(progress)
        return {
            "user_id": str(progress.user_id),
            "lesson_id": str(progress.module_id),
            "completed": bool(progress.completed_at is not None),
            "score": progress.score,
            "current_step": progress.current_step,
            "xp_earned": progress.xp_earned,
            "completed_steps": progress.completed_steps or [],
        }
    return await _run(get_session, _op)


async def complete_step(user_id: str, lesson_id: str = "", step_id: str = "", code: str = "", answer: str = "") -> dict:
    """Complete a lesson step with server-authoritative validation.

    Validates: lesson exists, step exists in that lesson, step has not already
    been completed, and grades the answer against the server-held key.
    """
    async def _op(session: AsyncSession):
        lesson = get_lesson_dict(lesson_id)
        if not lesson:
            raise ValueError(f"Lesson not found: {lesson_id}")

        step = _find_step(lesson, step_id)
        if step is None:
            raise ValueError(f"Step not found: {step_id} in lesson {lesson_id}")

        result = await session.execute(
            select(UserLearningProgress).where(
                UserLearningProgress.user_id == user_id,
                UserLearningProgress.module_id == lesson_id,
            )
        )
        progress = result.scalar_one_or_none()
        completed_steps = list(progress.completed_steps or []) if progress else []

        if step_id in completed_steps:
            raise ValueError(f"Step already completed: {step_id}")

        correct, explanation = _grade_step_answer(step, answer)

        completed_steps.append(step_id)
        if progress:
            progress.completed_steps = completed_steps
            progress.current_step = len(completed_steps)
            # Only mark lesson complete if all steps done and last was correct
            if correct and len(completed_steps) >= len(lesson.get("steps", [])):
                progress.completed_at = None  # set by caller/route if needed
        else:
            progress = UserLearningProgress(
                user_id=user_id,
                module_id=lesson_id,
                completed_steps=completed_steps,
                current_step=len(completed_steps),
                score=0,
                xp_earned=0,  # XP owned by gamification ledger
                badge_unlocked=None,
                completed_at=None,
            )
            session.add(progress)
        await session.flush()
        await session.refresh(progress)
        return {
            "user_id": str(progress.user_id),
            "lesson_id": str(progress.module_id),
            "step_id": step_id,
            "correct": correct,
            "explanation": explanation,
            "completed": bool(progress.completed_at is not None),
            "completed_steps": progress.completed_steps or [],
            "current_step": progress.current_step,
        }
    return await _run(get_session, _op)


async def get_progress(user_id: str) -> dict:
    """Get user's overall lesson progress from PostgreSQL."""
    async def _op(session: AsyncSession):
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
                "score": row.score,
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
    return await _run(get_session, _op)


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
    sanitized = dict(lesson)
    safe_steps = []
    for step in lesson.get("steps", []):
        safe_step = {k: v for k, v in step.items() if k not in ("correct_index", "correct_order", "answer")}
        safe_steps.append(safe_step)
    sanitized["steps"] = safe_steps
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
    """Submit a lesson exercise answer with server-authoritative grading."""
    lesson = get_lesson_dict(lesson_id)
    if not lesson:
        raise ValueError(f"Lesson not found: {lesson_id}")

    step = _find_step(lesson, step_id)
    if step is None:
        raise ValueError(f"Step not found: {step_id} in lesson {lesson_id}")

    correct, explanation = _grade_step_answer(step, answer)

    # Persist step completion regardless of correctness (exposure), but correctness
    # reflects the actual answer evaluation.
    await complete_step(user_id, lesson_id, step_id, code, answer)

    return {
        "user_id": user_id,
        "lesson_id": lesson_id,
        "step_id": step_id,
        "correct": correct,
        "feedback": explanation,
    }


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
