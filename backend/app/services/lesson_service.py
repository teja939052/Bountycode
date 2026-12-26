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
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_access import lesson_available, preview_enabled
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


def _grade_step_answer(step: dict, answer: Optional[str]) -> Tuple[Optional[bool], str]:
    """Grade only supported, explicitly keyed formats. No client verdicts."""
    step_type = step.get("step_type", "")
    if step_type in ("code_lab", "sql_lab"):
        return None, "Server execution is required; this answer has not been graded."
    if answer is None or not str(answer).strip():
        return None, "Submit an answer to check your understanding."
    options = step.get("options", [])
    key = step.get("correct_index")
    if type(key) is int and isinstance(options, list) and 0 <= key < len(options):
        try:
            idx = int(str(answer))
        except (TypeError, ValueError):
            return False, "Choose one of the available options."
        if idx == key:
            return True, step.get("explanation") or "Correct."
        return False, "Not quite. Revisit the reasoning and try again."
    if step_type == "order_steps":
        key = step.get("correct_order")
        if isinstance(key, list) and all(type(x) is int for x in key):
            try:
                order = [int(x.strip()) for x in str(answer).split(",")]
            except ValueError:
                return False, "Enter a valid sequence."
            return (True, "Correct.") if order == key else (False, "Reconsider the order and retry.")
    if step_type in ("predict_output", "fill_blank", "predict"):
        expected = step.get("expected_output", step.get("answer"))
        if isinstance(expected, (str, int, float)) and not isinstance(expected, bool):
            return (True, step.get("explanation") or "Correct.") if str(answer).strip() == str(expected).strip() else (False, "Trace the example again and retry.")
    return None, "This activity has no supported server-side grading key."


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
                UserLearningProgress.module_id == _lesson_slug_to_module_id(lesson_id),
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
            "score": getattr(progress, "score", None),
            "current_step": progress.current_step,
            "xp_earned": progress.xp_earned,
            "completed_steps": progress.completed_steps or [],
        }
    return await _run(_op)


async def record_lesson_checkpoint(
    user_id: str,
    lesson_id: str,
    step_id: str,
    *,
    completed: bool = True,
) -> dict:
    """Persist formative position without creating mastery or reward evidence.

    The lesson player is allowed to remember where a learner stopped, but a
    checkpoint is not a completion claim. Scoring, mastery, SRS and rewards
    remain owned by the existing formative/independent assessment services.
    """
    lesson = await get_public_lesson(lesson_id)
    if not lesson:
        raise ValueError("Lesson not found")
    steps = lesson.get("steps", [])
    step_index = next(
        (index for index, step in enumerate(steps)
         if step.get("step_id") == step_id),
        None,
    )
    if step_index is None:
        raise ValueError("Step not found")

    uid = UUID(str(user_id))

    async def _op(session: AsyncSession):
        module_id = await _get_or_create_module_id(session, lesson_id)
        repo = UserLearningProgressRepository(session)
        progress = await repo.get_by_user_and_module(uid, module_id)
        completed_steps = list(progress.completed_steps or []) if progress else []
        if completed and step_id not in completed_steps:
            completed_steps.append(step_id)
        next_step = step_index + (2 if completed else 1)
        if progress is None:
            progress = await repo.create({
                "user_id": uid,
                "module_id": module_id,
                "completed_steps": completed_steps,
                "current_step": next_step,
            })
        else:
            progress = await repo.update(uid, module_id, {
                "completed_steps": completed_steps,
                "current_step": max(int(progress.current_step or 1), next_step),
            })
        return {
            "lesson_id": lesson_id,
            "step_id": step_id,
            "current_step": int(progress.current_step),
            "completed_steps": list(progress.completed_steps or []),
            "checkpoint_saved": True,
            "verified_completion": False,
        }

    return await _run(_op)


async def record_lesson_progress(user_id: str, lesson_id: str, score: float) -> dict:
    """Legacy score-only writes cannot establish verified completion."""
    raise ValueError("Verified lesson completion requires an owned assessment encounter")


async def complete_step(user_id: str, lesson_id: str = "", step_id: str = "", code: str = "", answer: str = "") -> dict:
    """Return formative feedback without creating attempts, mastery or XP."""
    lesson = await get_public_lesson(lesson_id)
    if not lesson:
        raise ValueError("Lesson not found")
    step = _find_step(lesson, step_id)
    if step is None:
        raise ValueError("Step not found")
    correct, explanation = _grade_step_answer(step, answer)
    return {"user_id": str(user_id), "lesson_id": lesson_id, "step_id": step_id,
            "correct": correct, "is_correct": correct, "graded": correct is not None,
            "explanation": explanation, "feedback": explanation, "verified": False,
            "completed": False, "step_completed": False, "lesson_complete": False,
            "lesson_verified": False, "xp_earned": 0, "mode": "formative"}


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
                "score": getattr(row, "score", None),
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
    """Resolve the supported formative lesson format, with server-held keys."""
    raw = get_lesson_dict(lesson_id)
    if not lesson_available(raw, lesson_id, preview=preview_enabled()):
        return None
    try:
        return adapt_for_lesson_player(raw, lesson_id)
    except (ValueError, TypeError, AttributeError):
        return None


async def list_lessons(track: Optional[str] = None) -> List[dict]:
    """List all lessons, optionally filtered by track/domain."""
    lessons = []
    for slug in LESSON_SLUGS:
        lesson = await get_public_lesson(slug)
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
                return await get_public_lesson(LESSON_SLUGS[idx + 1])
        except ValueError:
            pass
    if LESSON_SLUGS:
        return await get_public_lesson(LESSON_SLUGS[0])
    return None


async def sanitize_lesson(lesson_id_or_lesson: str | dict) -> dict:
    """Return lesson content with answer keys stripped."""
    if isinstance(lesson_id_or_lesson, dict):
        lesson = lesson_id_or_lesson
    else:
        lesson = await get_public_lesson(lesson_id_or_lesson)
    if not lesson:
        return {"lesson_id": str(lesson_id_or_lesson)}
    from app.content.lesson_public import public_lesson_content
    return public_lesson_content(lesson)


async def search_lessons(q: str, track: Optional[str] = None) -> List[dict]:
    """Search lessons by title, description, or step content."""
    q_lower = q.lower()
    results = []
    for slug in LESSON_SLUGS:
        lesson = await get_public_lesson(slug)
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
    """Reuse the same formative grader and normalized authored steps."""
    return await complete_step(user_id, lesson_id, step_id, code, answer)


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
