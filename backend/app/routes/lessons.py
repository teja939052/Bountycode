"""Lesson routes — interactive coding curriculum (reuses existing infra).

Answer keys never leave the server: every response passes through
``sanitize_lesson``. Static routes are declared before ``/{lesson_id}`` so
``/progress`` and ``/next`` are not swallowed by the dynamic route.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, StrictInt
from typing import Optional, Dict
from uuid import UUID
from app.database import get_session
from app.content.curriculum.registry import get_lesson_dict
from app.content.lesson_access import lesson_available
from app.content.curriculum.prism_preview import PREFIX as PRISM_PREFIX, resolve_preview
from app.services.lesson_learning_context import read_context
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
    _grade_step_answer,
)

router = APIRouter(prefix="/api/v1/lessons", tags=["lessons"])


async def _catalog_item(raw):
    """Metadata only. Never send every lesson's private practice payload."""
    slug = raw.get("slug") or raw.get("id") or raw.get("lesson_id")
    if not isinstance(slug, str) or not is_servable(slug):
        return None
    return {k: raw[k] for k in ("title", "description", "domain", "difficulty", "duration_min", "est_minutes", "language", "skill_id") if k in raw} | {"slug": slug, "id": slug, "mode": "formative", "released": lesson_available(get_lesson_dict(slug), slug, preview=False)}


class LessonStart(BaseModel):
    lesson_id: str


class ExerciseSubmit(BaseModel):
    lesson_id: str = Field(min_length=1, max_length=255)
    step_id: str = Field(min_length=1, max_length=255)
    code: str = Field(default="", max_length=120000)
    answer: Optional[str] = Field(default=None, max_length=20000)


@router.get("")
async def list_all_lessons(track: Optional[str] = None, user=Depends(get_current_user)):
    """List all lessons, optionally filtered by track."""
    return {"lessons": [lesson for raw in await list_lessons(track=track) if (lesson := await _catalog_item(raw)) is not None]}


@router.get("/journey")
async def released_journey(user=Depends(get_current_user), session=Depends(get_session), preparation_scope: bool = False):
    """Released lessons with the learner's current-version formative passes.

    One owned session query, no answer keys, no client-generated completion.
    """
    from sqlalchemy import select
    from app.models.learning import LearningSession
    from app.services.formative_progress import PREFIX, STATE
    from app.content.lesson_access import lesson_skill_id

    rows = (await session.execute(select(
        LearningSession.lesson_id, LearningSession.content_version,
        LearningSession.step_results, LearningSession.simulation_states,
    ).where(
        LearningSession.user_id == UUID(str(user["id"])),
        LearningSession.state == STATE,
        LearningSession.completed.is_(True),
    ))).all()
    passed = {
        (row.lesson_id.removeprefix(PREFIX), row.content_version,
         (row.simulation_states or {}).get("skill_id"))
        for row in rows
        if row.lesson_id.startswith(PREFIX)
        and (row.step_results or {}).get("formative_pass") is True
    }
    scope, curriculum = None, None
    if preparation_scope:
        from app.models.identity import User
        from app.services.study_horizon import scope_skills
        from app.services.curriculum_sequence import load_curriculum_sequence
        account = await session.get(User, UUID(str(user["id"])))
        scope = scope_skills(((account.onboarding or {}).get("preparation_preferences_v1") or {}) if account else {})
        curriculum = await load_curriculum_sequence()
    lessons = []
    seen = set()
    for raw in await list_lessons():
        item = await _catalog_item(raw)
        if not item or not item["released"] or item["id"] in seen:
            continue
        authored = get_lesson_dict(item["id"])
        skill = lesson_skill_id(authored)
        if scope is not None and skill not in scope:
            continue
        version = str(authored.get("content_version", authored.get("version")))
        lessons.append({**item, "skill_id": skill,
                        "formative_passed": (item["id"], version, skill) in passed,
                        **({"curriculum": curriculum[skill]} if curriculum and skill in curriculum else {})})
        seen.add(item["id"])
    if curriculum is not None:
        lessons.sort(key=lambda l: (curriculum.get(l["skill_id"], {}).get("rank", 999999), l["id"]))
    return {"lessons": lessons}


@router.get("/search")
async def search_lessons_route(q: str, track: Optional[str] = None, user=Depends(get_current_user)):
    """Search lessons by title, description, or step content."""
    return {
        "lessons": [lesson for raw in await search_lessons(q, track=track) if (lesson := await _catalog_item(raw)) is not None],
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


@router.get("/{lesson_id}/learning-context")
async def lesson_learning_context(lesson_id: str, user=Depends(get_current_user), session=Depends(get_session)):
    """Actual learner state and currently eligible independent checks; no writes."""
    if lesson_id.startswith(PRISM_PREFIX):
        preview = resolve_preview(lesson_id)
        if preview is None:
            raise HTTPException(404, "Lesson not available")
        return await read_context(session, UUID(str(user["id"])), preview["canonical_skill"], released=False)
    lesson = await get_public_lesson(lesson_id) if is_servable(lesson_id) else None
    if not lesson:
        raise HTTPException(404, "Lesson not available")
    raw = get_lesson_dict(lesson_id)
    return await read_context(session, UUID(str(user["id"])), lesson.get("skill_id"),
                              released=lesson_available(raw, lesson_id, preview=False))


@router.get("/{lesson_id}")
async def get_lesson_route(lesson_id: str, user=Depends(get_current_user)):
    """Get a single lesson with its steps (answer keys stripped)."""
    lesson = await get_public_lesson(lesson_id) if is_servable(lesson_id) else None
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    return await sanitize_lesson(lesson)


class FormativeCheck(BaseModel):
    lesson_id: str = Field(min_length=1, max_length=255)
    answers: Dict[str, StrictInt]


@router.post("/formative-check")
async def formative_check(req: FormativeCheck, user=Depends(get_current_user), session=Depends(get_session)):
    """Grade authored MCQs; persist released formative progress only, never mastery or XP."""
    lesson = await get_public_lesson(req.lesson_id) if is_servable(req.lesson_id) else None
    if not lesson:
        raise HTTPException(404, "Lesson not available")
    assessment = lesson.get("assessment")
    questions = assessment.get("questions", []) if isinstance(assessment, dict) else assessment
    if not isinstance(questions, list) or not 1 <= len(questions) <= 100:
        raise HTTPException(422, "No supported knowledge check")
    if set(req.answers) != {str(i) for i in range(len(questions))}:
        raise HTTPException(422, "Answer every question exactly once")
    results = []
    for i, q in enumerate(questions):
        if not isinstance(q, dict):
            raise HTTPException(422, "Unsupported question")
        options, key = q.get("options"), q.get("correct_index")
        if not isinstance(options, list) or type(key) is not int or not 0 <= key < len(options):
            raise HTTPException(422, "Unsupported question format")
        choice = req.answers[str(i)]
        if not 0 <= choice < len(options):
            raise HTTPException(422, "Invalid option")
        correct, feedback = _grade_step_answer(q, str(choice))
        if correct is None:
            raise HTTPException(422, "Question cannot be graded")
        results.append({"index": i, "correct": correct, "explanation": feedback})
    score = 100 * sum(r["correct"] for r in results) / len(results)
    threshold = assessment.get("mastery_threshold", 0.7) if isinstance(assessment, dict) else 0.7
    if type(threshold) not in (int, float) or not 0 < threshold <= 100:
        raise HTTPException(422, "Invalid assessment threshold")
    threshold = threshold * 100 if threshold <= 1 else threshold
    passed = score >= threshold
    saved = False
    raw = get_lesson_dict(req.lesson_id)
    if passed and lesson_available(raw, req.lesson_id, preview=False):
        from app.services.formative_progress import record_pass
        saved = await record_pass(session, UUID(str(user["id"])), req.lesson_id, raw)
    return {"score": round(score, 2), "passed": passed,
            "mastery_threshold": threshold, "results": results,
            "formative_progress_saved": saved,
            "verified_completion": False, "mode": "formative"}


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
            answer=req.answer,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
