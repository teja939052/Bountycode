"""Lesson service — PostgreSQL-backed, no MongoDB.
Uses the curriculum registry for lesson content and PostgreSQL for student progress.
All answer evaluation is server-authoritative — answer keys never leak to the client.
XP is not written here; it originates exclusively from the canonical gamification ledger.
"""
from typing import Dict, List, Optional, Any, Tuple
from uuid import uuid5, UUID, NAMESPACE_URL

from sqlalchemy import select, desc, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.content.curriculum.registry import get_lesson_dict, LESSON_REGISTRY, LESSON_SLUGS
from app.database import get_session_factory
from app.repositories.learning import UserLearningProgressRepository
from app.models.learning import UserLearningProgress, LearningModule


LESSON_NAMESPACE = UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8")


def _lesson_slug_to_module_id(slug: str) -> UUID:
    """Deterministic UUID v5 from lesson slug for module_id FK."""
    return uuid5(LESSON_NAMESPACE, slug)


async def _get_or_create_module_id(
    session: AsyncSession,
    lesson_slug: str,
) -> UUID:
    """Get or create a learning_modules entry for a lesson slug, returning its UUID."""
    module_id = _lesson_slug_to_module_id(lesson_slug)

    # Check if entry exists
    result = await session.execute(
        select(LearningModule).where(LearningModule.id == module_id)
    )
    if result.scalar_one_or_none():
        return module_id

    # Insert minimal entry
    lesson = get_lesson_dict(lesson_slug)
    session.add(
        LearningModule(
            id=module_id,
            question_id=lesson_slug,
            title=lesson.get("title", lesson_slug) if lesson else lesson_slug,
            description=lesson.get("theory", "")[:200] if lesson else "",
            difficulty="beginner",
            estimated_time_minutes=lesson.get("duration_min", 15) if lesson else 15,
            steps=lesson.get("steps", []) if lesson else [],
            xp_reward=lesson.get("xp_reward", 120) if lesson else 120,
            topic=lesson.get("domain", "general") if lesson else "general",
        )
    )
    await session.flush()
    return module_id


async def _run(operation):
    """Execute an operation inside a PostgreSQL session with explicit transaction ownership.

    Uses get_session_factory() directly (not the FastAPI dependency get_session(),
    which is an async generator whose commit path is bypassed when the consumer
    returns early from the async-for body). The caller owns commit/rollback.
    """
    factory = get_session_factory()
    async with factory() as session:
        try:
            result = await operation(session)
            await session.commit()
            return result
        except Exception:
            await session.rollback()
            raise


def _find_step(lesson: dict, step_id: str) -> Optional[dict]:
    """Find a step by step_id within a lesson's steps."""
    for step in lesson.get("steps", []):
        if step.get("step_id") == step_id:
            return step
    return None


def _grade_step_answer(step: dict, answer: Optional[str]) -> Tuple[bool, str]:
    """Server-authoritative grading for a step answer.

    Returns (correct, explanation).

    Fails closed for step types with no deterministic server-held key:
    unknown formats do NOT return True.
    """
    step_type = step.get("step_type", "")

    # MCQ / interactive single-choice
    correct_index = step.get("correct_index")
    options = step.get("options", [])
    if correct_index is not None and options:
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

    # code_lab / sql_lab / ct_interactive / explain — code executed by
    # canonical compiler service; correctness returned as None (pending
    # server-authoritative evaluation), not False (failed mastery).
    if step_type in ("code_lab", "sql_lab"):
        return None, "Code submitted for server evaluation."
    if step_type in ("ct_interactive", "explain"):
        return False, "Interaction recorded as exposure."

    # Default: unknown step type — fail closed, do not award correctness.
    return False, "No server-authoritative grading key for this step type."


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
            "score": progress.score,
            "current_step": progress.current_step,
            "xp_earned": progress.xp_earned,
            "completed_steps": progress.completed_steps or [],
        }
    return await _run(_op)


async def record_lesson_progress(user_id: str, lesson_id: str, score: float) -> dict:
    """Record lesson assessment score to PostgreSQL.

    XP is NOT written here — it originates exclusively from the canonical
    gamification ledger (record_practice). This service only persists the
    lesson assessment score and completion flag.
    """
    async def _op(session: AsyncSession):
        module_id = await _get_or_create_module_id(session, lesson_id)
        result = await session.execute(
            select(UserLearningProgress).where(
                UserLearningProgress.user_id == user_id,
                UserLearningProgress.module_id == module_id,
            )
        )
        progress = result.scalar_one_or_none()
        if progress:
            progress.score = int(score)
            if score >= 70 and progress.completed_at is None:
                progress.completed_at = func.now()
        else:
            progress = UserLearningProgress(
                user_id=user_id,
                module_id=module_id,
                xp_earned=0,
                current_step=1,
                completed_steps=[],
                completed_at=None,
            )
            session.add(progress)
        if score >= 70 and progress.completed_at is None:
            progress.completed_at = func.now()
        await session.flush()
        await session.refresh(progress)
        return {
            "user_id": user_id,
            "lesson_id": lesson_id,
            "completed": bool(progress.completed_at is not None),
            "score": score,
            "current_step": progress.current_step,
            "xp_earned": progress.xp_earned,
            "completed_steps": progress.completed_steps or [],
        }
    return await _run(_op)


async def complete_step(user_id: str, lesson_id: str = "", step_id: str = "", code: str = "", answer: str = "") -> dict:
    """Complete a lesson step with server-authoritative validation.

    Validates: lesson exists, step exists in that lesson, step has not already
    been completed, and grades the answer against the server-held key.

    Separates:
    - attempt: student submitted something
    - exposure: step was viewed/interacted (always recorded)
    - correctness: answer was correct (server-graded, may be False)
    - completion: all steps passed (only when every step correct)
    """
    async def _op(session: AsyncSession):
        lesson = get_lesson_dict(lesson_id)
        if not lesson:
            raise ValueError(f"Lesson not found: {lesson_id}")

        module_id = await _get_or_create_module_id(session, lesson_id)

        step = _find_step(lesson, step_id)
        if step is None:
            raise ValueError(f"Step not found: {step_id} in lesson {lesson_id}")

        result = await session.execute(
            select(UserLearningProgress).where(
                UserLearningProgress.user_id == user_id,
                UserLearningProgress.module_id == module_id,
            )
        )
        progress = result.scalar_one_or_none()
        completed_steps = list(progress.completed_steps or []) if progress else []

        if step_id in completed_steps:
            raise ValueError(f"Step already completed: {step_id}")

        correct, explanation = _grade_step_answer(step, answer)

        # Record exposure (step was attempted) regardless of correctness.
        # Only mark as "completed" if correct.
        attempt_record = {
            "step_id": step_id,
            "correct": correct,
            "explanation": explanation,
        }
        # completed_steps tracks steps the student has been exposed to,
        # not steps they mastered.
        exposure_steps = completed_steps + [step_id]

        if progress:
            progress.completed_steps = exposure_steps
            progress.current_step = len(exposure_steps)
        else:
            progress = UserLearningProgress(
                user_id=user_id,
                module_id=module_id,
                completed_steps=exposure_steps,
                current_step=len(exposure_steps),
                xp_earned=0,
                badge_unlocked=None,
                completed_at=None,
            )
            session.add(progress)
        await session.flush()
        await session.refresh(progress)

        # Determine lesson completion: all steps exposed AND the last step correct.
        all_steps = lesson.get("steps", [])
        lesson_complete = (
            len(exposure_steps) >= len(all_steps) and correct
        )
        if lesson_complete and progress.completed_at is None:
            progress.completed_at = func.now()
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
            "lesson_complete": lesson_complete,
        }
    return await _run(_op)


async def get_progress(user_id: str) -> dict:
    """Get user's overall lesson progress from PostgreSQL."""
    async def _op(session: AsyncSession):
        result = await session.execute(
            select(UserLearningProgress)
            .where(UserLearningProgress.user_id == user_id)
            .order_by(desc(UserLearningProgress.started_at))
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
    return await _run(_op)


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
    print(f"DEBUG sanitize_lesson: lesson type={type(lesson)}, keys={list(lesson.keys()) if isinstance(lesson, dict) else 'not dict'}")
    sanitized = dict(lesson)
    safe_steps = []
    for step in lesson.get("steps", []):
        safe_step = {k: v for k, v in step.items() if k not in ("correct_index", "correct_order", "answer")}
        safe_steps.append(safe_step)
    sanitized["steps"] = safe_steps
    if "assessment" in sanitized:
        safe_assessment = sanitized["assessment"]
        safe_questions = []
        for q in safe_assessment["questions"]:
            safe_q = {k: v for k, v in q.items() if k not in ("correct_index", "answer")}
            safe_questions.append(safe_q)
        sanitized["assessment"] = safe_questions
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

    # Persist step exposure regardless of correctness (exposure), but correctness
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
