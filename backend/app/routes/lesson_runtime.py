"""Lesson runtime routes — exposes the universal interactive learning runtime to the frontend.

Endpoints:
  POST  /api/v1/lesson-runtime/session          — start a durable lesson session
  POST  /api/v1/lesson-runtime/{session_id}/interact   — submit a student interaction
  GET   /api/v1/lesson-runtime/{session_id}/view/{step_id}   — get simulation public view
  GET   /api/v1/lesson-runtime/content/{slug}   — get lesson content by slug
"""

from fastapi import APIRouter, Depends, HTTPException, Path as FastAPIPath, Query
from pydantic import BaseModel, Field
from typing import Any, Dict, Optional
from uuid import UUID

from app.middleware.auth import get_current_user
from app.services.lesson_runtime import LESSON_RUNTIME, LessonState, LessonSessionVersionChanged
from app.content.representative_examples import EXAMPLE_BY_ID
from app.content.lesson_package import LessonPackage, validate_lesson_package
from app.content.curriculum_quarantine import is_servable
from app.content.lesson_public import public_lesson_content
from app.content.lesson_access import lesson_available, preview_enabled
from app.content.cresnel_review import load_review
from app.content.curriculum.candidate_preview import load_candidate_preview, list_candidate_previews
from pathlib import Path

# Convert representative examples to dicts for JSON serialization
LESSON_CONTENT_CACHE: Dict[str, Dict[str, Any]] = {}
for _lesson_id, _lesson in EXAMPLE_BY_ID.items():
    try:
        LESSON_CONTENT_CACHE[_lesson_id] = _lesson.model_dump()
    except Exception:
        pass

# Load versioned lesson packages from JSON authoring files.
# These are declarative data packages; the frontend validates and adapts them.
_LESSON_PACKAGE_DIR = Path(__file__).resolve().parent.parent / "content" / "lesson_packages"
if _LESSON_PACKAGE_DIR.exists():
    for _pkg_file in sorted(_LESSON_PACKAGE_DIR.glob("*.json")):
        try:
            _pkg = LessonPackage.model_validate_json(_pkg_file.read_text(encoding="utf-8"))
            _errors = validate_lesson_package(
                _pkg,
                skill_ids=set(),
            )
            if _errors:
                continue
            if not is_servable(_pkg.lesson_id):
                # Quarantined lessons are excluded from production serving.
                continue
            LESSON_CONTENT_CACHE[_pkg.lesson_id] = {
                **_pkg.model_dump(),
                "slug": _pkg.lesson_id,
            }
        except Exception:
            # Skip malformed packages at import time; they are caught by the
            # content factory validator and reported to authors.
            pass

router = APIRouter(prefix="/api/v1/lesson-runtime", tags=["lesson-runtime"])


def _require_candidate_reviewer(user: Any) -> None:
    """Keep unreleased content inside the explicit reviewer boundary."""
    if not isinstance(user, dict) or not (
        user.get("is_admin") is True or user.get("role") in {"admin", "reviewer"}
    ):
        raise HTTPException(status_code=403, detail="Candidate review access required")


class StartSessionRequest(BaseModel):
    lesson_id: str = Field(..., min_length=1, max_length=255)


class StartSessionResponse(BaseModel):
    session_id: str
    lesson_id: str
    student_id: str
    version: str
    current_step_index: int = Field(..., ge=0)
    state: str
    completed: bool


class InteractRequest(BaseModel):
    action: str = Field(..., min_length=1, max_length=80)
    step_id: Optional[str] = Field(default=None, max_length=300)
    submission_id: Optional[str] = Field(default=None, max_length=200)
    seed: Optional[int] = None
    # Simulation exploration actions
    pointer: Optional[str] = None
    position: Optional[int] = None
    index1: Optional[int] = None
    index2: Optional[int] = None
    variable: Optional[str] = None
    value: Any = None
    entity: Optional[str] = None
    percentage: Optional[float] = None
    ratio: Optional[float] = None
    rate: Optional[float] = None
    time: Optional[float] = None
    # Domain-specific deterministic actions (values remain untrusted).
    join_type: Optional[str] = Field(default=None, max_length=16)
    table: Optional[str] = Field(default=None, max_length=128)
    object_id: Optional[str] = Field(default=None, max_length=128)
    reference_name: Optional[str] = Field(default=None, max_length=128)
    method_name: Optional[str] = Field(default=None, max_length=128)
    condition: Optional[Dict[str, Any]] = Field(default=None, max_length=64)
    agg_column: Optional[str] = Field(default=None, max_length=128)
    rows: Optional[list[Dict[str, Any]]] = Field(default=None, max_length=256)
    answer: Optional[str | int | float] = None
    probe_answer: Optional[str | int | float] = None
    predicted_output: Optional[list] = Field(default=None, max_length=512)
    visit_order: Optional[list[str]] = Field(default=None, max_length=32)
    avg_waiting_time: Optional[float] = None
    # Simulation submission actions
    predicted_variables: Optional[Dict[str, Any]] = None
    predicted_array: Optional[list] = None
    order: Optional[list[int]] = Field(default=None, max_length=100)
    predicted_value: Any = None
    submitted_result: Any = None
    submitted_assignment: Optional[Dict[str, Any]] = None
    # Choice/code steps
    selected_index: Optional[int] = None
    selected_option_id: Optional[str] = None
    code: Optional[str] = Field(default=None, max_length=16000)


class InteractResponse(BaseModel):
    correct: Optional[bool] = None
    score: float
    max_score: float
    feedback: str
    next_state: str
    misconception_id: Optional[str] = None
    hint: Optional[str] = None
    current_step_index: Optional[int] = None
    completed: Optional[bool] = None


class ViewResponse(BaseModel):
    view: Dict[str, Any]


@router.post("/session", response_model=StartSessionResponse)
async def start_session(
    req: StartSessionRequest,
    user=Depends(get_current_user),
):
    """Start a durable lesson session for the authenticated student."""
    student_id = str(getattr(user, "id", user) if not isinstance(user, dict) else user.get("id", "anonymous"))
    try:
        UUID(student_id)
    except (TypeError, ValueError):
        raise HTTPException(401, "Unauthenticated")
    try:
        session = await LESSON_RUNTIME.start_session(student_id=student_id, lesson_id=req.lesson_id)
    except LessonSessionVersionChanged:
        raise HTTPException(409, "Existing lesson progress needs content migration; no progress was discarded")
    except ValueError:
        raise HTTPException(404, "Lesson not available")
    return StartSessionResponse(
        session_id=session["session_id"],
        lesson_id=session["lesson_id"],
        student_id=session["student_id"],
        version=session["version"],
        current_step_index=session["current_step_index"],
        state=session["state"],
        completed=session["completed"],
    )


@router.post("/{session_id}/interact", response_model=InteractResponse)
async def interact(
    session_id: UUID = FastAPIPath(...),
    req: InteractRequest = ...,
    user=Depends(get_current_user),
):
    """Submit a student interaction. Server-authoritative evaluation."""
    student_id = str(getattr(user, "id", user) if not isinstance(user, dict) else user.get("id", "anonymous"))

    # Forward validated fields without maintaining a second divergent allowlist.
    action_payload = req.model_dump(exclude={"action", "step_id"}, exclude_none=True)
    if not action_payload.get("submission_id"):
        action_payload.pop("submission_id", None)

    result, error = await LESSON_RUNTIME.submit_interaction(
        session_id=str(session_id),
        student_id=student_id,
        action=req.action,
        action_payload=action_payload,
        requested_step_id=req.step_id,
    )

    if error:
        if error == "lesson_grader_unavailable":
            raise HTTPException(503, "Reviewed lesson grader unavailable; no attempt or progress was consumed")
        if error == "lesson_version_changed":
            raise HTTPException(409, "Lesson version changed; reload required")
        if error == "submission_conflict":
            raise HTTPException(status_code=409, detail="Submission ID reused with different input")
        if error == "session_ownership_mismatch":
            raise HTTPException(status_code=403, detail="Session ownership mismatch")
        if error == "lesson_quarantined":
            raise HTTPException(status_code=403, detail="Lesson is quarantined")
        if error == "lesson_not_found":
            raise HTTPException(status_code=404, detail="Lesson not found")
        if error == "no_more_steps":
            raise HTTPException(status_code=400, detail="No more steps")
        if error == "invalid_step_id":
            raise HTTPException(status_code=400, detail="Invalid lesson step")
        if error == "step_not_current":
            raise HTTPException(status_code=409, detail="This visual is not available at the current lesson position")
        if error == "max_retries_exceeded":
            raise HTTPException(status_code=400, detail="Max retries exceeded")
        if error == "session_not_found":
            raise HTTPException(status_code=404, detail="Session not found")
        if error == "lesson_completed":
            raise HTTPException(status_code=400, detail="Lesson completed")
        raise HTTPException(status_code=400, detail=error)

    return InteractResponse(
        correct=result.correct,
        score=result.score,
        max_score=result.max_score,
        feedback=result.feedback,
        next_state=result.next_state.value,
        misconception_id=result.misconception_id,
        hint=result.hint,
        current_step_index=result.current_step_index,
        completed=result.completed,
    )


class HintRequest(BaseModel):
    step_id: str = Field(min_length=1, max_length=300)


@router.post("/{session_id}/hint")
async def reveal_hint(session_id: UUID, req: HintRequest, user=Depends(get_current_user)):
    """Commit authored hint disclosure before returning it to the owner."""
    uid = user.get("id") if isinstance(user, dict) else getattr(user, "id", None)
    if not uid:
        raise HTTPException(401, "Unauthenticated")
    hint, error = await LESSON_RUNTIME.get_hint(str(session_id), req.step_id, student_id=str(uid))
    if error:
        status = 403 if error in {"session_ownership_mismatch", "hint_unavailable"} else 404 if error in {"session_not_found", "lesson_not_found", "step_not_found"} else 409
        raise HTTPException(status, error)
    return {"hint": hint, "assisted": True}


@router.get("/{session_id}/view/{step_id:path}", response_model=ViewResponse)
async def get_simulation_view(
    session_id: UUID = FastAPIPath(...),
    step_id: str = FastAPIPath(..., min_length=1, max_length=300),
    user=Depends(get_current_user),
):
    """Get the public view of simulation state for a step. Never leaks private data."""
    student_id = str(getattr(user, "id", user) if not isinstance(user, dict) else user.get("id", "anonymous"))

    view, error = await LESSON_RUNTIME.get_simulation_public_view(
        session_id=str(session_id),
        student_id=student_id,
        step_id=step_id,
    )

    if error:
        if error == "session_ownership_mismatch":
            raise HTTPException(status_code=403, detail="Session ownership mismatch")
        if error == "session_not_found":
            raise HTTPException(status_code=404, detail="Session not found")
        if error == "lesson_not_found":
            raise HTTPException(status_code=404, detail="Lesson not found")
        if error == "invalid_step_id":
            raise HTTPException(status_code=400, detail="Invalid step ID")
        if error == "step_not_found":
            raise HTTPException(status_code=404, detail="Step not found")
        if error == "no_simulation_state":
            raise HTTPException(status_code=400, detail="No simulation state")
        if error == "no_simulation_engine":
            raise HTTPException(status_code=400, detail="No simulation engine")
        if error == "engine_not_available":
            raise HTTPException(status_code=404, detail="Engine not available")
        if error == "lesson_version_changed":
            raise HTTPException(status_code=409, detail="Lesson version changed; reload required")
        if error == "invalid_simulation_configuration":
            raise HTTPException(status_code=422, detail="This simulation is not available")
        raise HTTPException(status_code=400, detail=error)

    return ViewResponse(view=view)


@router.get("/content/{slug}")
async def get_lesson_content(slug: str = FastAPIPath(..., min_length=1), user=Depends(get_current_user)):
    """Get lesson content by slug for frontend rendering."""
    lesson = LESSON_CONTENT_CACHE.get(slug)
    if not lesson_available(lesson, slug, preview=preview_enabled()):
        raise HTTPException(status_code=404, detail="Lesson not available")
    return public_lesson_content(lesson)


@router.get("/preview/content/{slug}")
async def get_candidate_preview(slug: str = FastAPIPath(..., min_length=1, max_length=255), user=Depends(get_current_user)):
    """Serve one unreleased Kinetic candidate to an authenticated review user.

    Preview is intentionally a separate namespace and never mutates the
    production lesson cache, lesson sessions, mastery, rewards or publication
    state.  The feature flag is restricted to development/test/staging by the
    shared access policy.
    """
    if not preview_enabled():
        raise HTTPException(status_code=404, detail="Candidate preview unavailable")
    _require_candidate_reviewer(user)
    lesson = load_candidate_preview(slug)
    if lesson is None:
        raise HTTPException(status_code=404, detail="Candidate lesson unavailable")
    return lesson


@router.get("/preview/content")
async def list_candidate_preview(user=Depends(get_current_user)):
    """List unreleased candidates for the authorized review environment only."""
    if not preview_enabled():
        raise HTTPException(status_code=404, detail="Candidate preview unavailable")
    _require_candidate_reviewer(user)
    return {"lessons": list_candidate_previews()}


@router.get("/content")
async def list_lesson_content(user=Depends(get_current_user)):
    """List all available lesson content slugs."""
    return {
        "lessons": [
            {
                "id": lid,
                "title": ldict.get("title", lid),
                "concept": ldict.get("concept", ""),
                "canonical_skill": ldict.get("canonical_skill", ""),
                "estimated_minutes": ldict.get("estimated_minutes", 15),
            }
            for lid, ldict in LESSON_CONTENT_CACHE.items() if lesson_available(ldict, lid, preview=preview_enabled())
        ]
    }


@router.get("/cresnel-review/{slug}")
async def get_cresnel_review(slug: str = FastAPIPath(..., min_length=1, max_length=255), user=Depends(get_current_user)):
    """Authenticated, explicit non-production review; never grades or publishes."""
    if not preview_enabled():
        raise HTTPException(404, "Review unavailable")
    if not lesson_available(LESSON_CONTENT_CACHE.get(slug), slug, preview=True):
        raise HTTPException(404, "Review unavailable")
    story = load_review(slug)
    if story is None:
        raise HTTPException(404, "Review unavailable")
    from fastapi.responses import JSONResponse
    return JSONResponse(story, headers={"Cache-Control": "no-store"})
