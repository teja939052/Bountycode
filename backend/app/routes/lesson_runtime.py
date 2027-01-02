"""Lesson runtime routes — exposes the universal interactive learning runtime to the frontend.

Endpoints:
  POST  /api/v1/lesson-runtime/session          — start a durable lesson session
  POST  /api/v1/lesson-runtime/{session_id}/interact   — submit a student interaction
  GET   /api/v1/lesson-runtime/{session_id}/view/{step_id}   — get simulation public view
  GET   /api/v1/lesson-runtime/content/{slug}   — get lesson content by slug
"""

from fastapi import APIRouter, Depends, HTTPException, Path as FastAPIPath, Query
from pydantic import BaseModel, Field, StrictInt
from typing import Any, Dict, Optional
from uuid import UUID

from app.middleware.auth import get_current_user
from app.services.lesson_runtime import LESSON_RUNTIME, LessonState, public_runtime_lesson
from app.content.representative_examples import EXAMPLE_BY_ID
from app.content.lesson_package import LessonPackage, validate_lesson_package
from app.content.curriculum_quarantine import is_servable
from app.content.lesson_public import public_lesson_content
from app.content.lesson_access import lesson_available, preview_enabled
from app.content.curriculum.prism_preview import PREFIX as PRISM_PREFIX, resolve_preview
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
            if _pkg.schema_version != 1:
                # Authoring v2 is candidate-only until its renderer and release gates are integrated.
                continue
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


class StartSessionRequest(BaseModel):
    lesson_id: str = Field(..., min_length=1, max_length=255)


class StartSessionResponse(BaseModel):
    session_id: str
    lesson_id: str
    student_id: str
    version: str
    current_step_index: int
    revision: int
    state: str
    completed: bool


class InteractRequest(BaseModel):
    action: str = Field(..., min_length=1, max_length=80)
    submission_id: Optional[str] = Field(default=None, max_length=200)
    prism_step_id: Optional[str] = Field(default=None, max_length=280)
    prism_response: Optional[str] = Field(default=None, max_length=1000)
    prism_numeric: Optional[str] = Field(default=None, max_length=80)
    prism_evidence_start: Optional[int] = Field(default=None, ge=0, le=20000)
    prism_evidence_end: Optional[int] = Field(default=None, ge=0, le=20000)
    prism_evidence_quote: Optional[str] = Field(default=None, max_length=20000)
    seed: Optional[int] = None
    expected_step_index: Optional[int] = Field(default=None, ge=0)
    expected_revision: Optional[int] = Field(default=None, ge=0)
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
    # Simulation submission actions
    predicted_variables: Optional[Dict[str, Any]] = None
    predicted_array: Optional[list] = None
    order: Optional[list[StrictInt]] = Field(default=None, max_length=100)
    predicted_value: Any = None
    submitted_result: Any = None
    submitted_assignment: Optional[Dict[str, Any]] = None
    # Choice/code steps
    selected_index: Optional[StrictInt] = None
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
    revision: Optional[int] = None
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
    except ValueError:
        raise HTTPException(404, "Lesson not available")
    return StartSessionResponse(
        session_id=session["session_id"],
        lesson_id=session["lesson_id"],
        student_id=session["student_id"],
        version=session["version"],
        current_step_index=session["current_step_index"],
        revision=session["revision"],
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

    # Build action_payload from the request, excluding None values
    action_payload: Dict[str, Any] = {}
    if req.submission_id:
        action_payload["submission_id"] = req.submission_id
    if req.prism_step_id is not None:
        action_payload["prism_step_id"] = req.prism_step_id
    if req.prism_response is not None:
        action_payload["prism_response"] = req.prism_response
    for field in ("prism_evidence_start","prism_evidence_end","prism_evidence_quote","prism_numeric"):
        value = getattr(req, field)
        if value is not None:
            action_payload[field] = value
    if req.expected_step_index is not None:
        action_payload["expected_step_index"] = req.expected_step_index
    if req.expected_revision is not None:
        action_payload["expected_revision"] = req.expected_revision
    if req.seed is not None:
        action_payload["seed"] = req.seed
    if req.pointer is not None:
        action_payload["pointer"] = req.pointer
    if req.position is not None:
        action_payload["position"] = req.position
    if req.index1 is not None:
        action_payload["index1"] = req.index1
    if req.index2 is not None:
        action_payload["index2"] = req.index2
    if req.variable is not None:
        action_payload["variable"] = req.variable
    if req.value is not None:
        action_payload["value"] = req.value
    if req.entity is not None:
        action_payload["entity"] = req.entity
    if req.percentage is not None:
        action_payload["percentage"] = req.percentage
    if req.ratio is not None:
        action_payload["ratio"] = req.ratio
    if req.rate is not None:
        action_payload["rate"] = req.rate
    if req.time is not None:
        action_payload["time"] = req.time
    if req.predicted_variables is not None:
        action_payload["predicted_variables"] = req.predicted_variables
    if req.predicted_array is not None:
        action_payload["predicted_array"] = req.predicted_array
    if req.order is not None:
        action_payload["order"] = req.order
    if req.predicted_value is not None:
        action_payload["predicted_value"] = req.predicted_value
    if req.submitted_result is not None:
        action_payload["submitted_result"] = req.submitted_result
    if req.submitted_assignment is not None:
        action_payload["submitted_assignment"] = req.submitted_assignment
    if req.selected_index is not None:
        action_payload["selected_index"] = req.selected_index
    if req.selected_option_id is not None:
        action_payload["selected_option_id"] = req.selected_option_id
    if req.code is not None:
        action_payload["code"] = req.code

    result, error = await LESSON_RUNTIME.submit_interaction(
        session_id=str(session_id),
        student_id=student_id,
        action=req.action,
        action_payload=action_payload,
    )

    if error:
        if error in {"stale_session", "lesson_version_changed"}:
            raise HTTPException(409, "Session changed; reload required")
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
        revision=result.revision,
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
    step_id: str = FastAPIPath(..., min_length=1),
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
        if error in {"stale_session", "lesson_version_changed"}:
            raise HTTPException(409, "Session changed; reload required")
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
        raise HTTPException(status_code=400, detail=error)

    return ViewResponse(view=view)


@router.get("/content/{slug}")
async def get_lesson_content(slug: str = FastAPIPath(..., min_length=1), user=Depends(get_current_user)):
    """Get lesson content by slug for frontend rendering."""
    lesson = public_runtime_lesson(slug)
    if lesson is None:
        raise HTTPException(status_code=404, detail="Lesson not available")
    return lesson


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
            for lid in LESSON_CONTENT_CACHE
            if (ldict := public_runtime_lesson(lid)) is not None
        ]
    }
