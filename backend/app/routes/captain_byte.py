"""Captain Byte routes — contextual personal teacher backend.

Uses the canonical AdaptiveCoachingEngine service:

class AdaptiveCoachingEngine:
    def __init__(self) -> None
    async def coach(user_id, context: CoachContext) -> CoachResponse

Singleton: captain_byte = AdaptiveCoachingEngine()
Convenience: coach(user_id, context) -> CoachResponse

Captain Byte never awards mastery, never reveals private answers, and
respects activity-type assistance restrictions.
"""

from dataclasses import asdict
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List

from app.middleware.auth import get_current_user
from app.services.adaptive_coaching_engine import (
    AdaptiveCoachingEngine, CoachContext, coach as captain_coach,
)

router = APIRouter(prefix="/api/v1/captain-byte", tags=["captain-byte"])

# Singleton instance
captain_byte = AdaptiveCoachingEngine()


class CaptainByteRequest(BaseModel):
    activity_type: str = Field(default="learn", description="learn, practice, assessment, interview, review")
    skill_id: Optional[str] = Field(default=None, description="Canonical skill ID (e.g., 'programming.variables')")
    topic: Optional[str] = Field(default=None)
    sub_topic: Optional[str] = Field(default=None)
    language: Optional[str] = Field(default="en")
    code: Optional[str] = None
    output: Optional[str] = None
    expected_output: Optional[str] = None
    error_message: Optional[str] = None
    test_results: Optional[list] = None
    hints_used: int = Field(default=0, ge=0, le=4)
    attempt_number: int = Field(default=1, ge=1)
    time_spent_seconds: int = Field(default=0, ge=0)
    variables: Optional[Dict[str, Any]] = None
    call_stack: Optional[list] = None
    diagram_refs: Optional[list] = None
    equation_refs: Optional[list] = None
    simulation_state: Optional[Dict[str, Any]] = None
    lesson_id: Optional[str] = None
    question_id: Optional[str] = None
    metadata: Dict[str, Any] = {}
    student_message: Optional[str] = None


@router.post("/respond")
async def captain_byte_respond(
    request: CaptainByteRequest,
    user=Depends(get_current_user),
):
    """Get a contextual response from Captain Byte.

    Uses the student's actual activity context (code, variables, output,
    errors) to provide helpful, restricted-appropriate assistance.
    Never reveals private answers or test cases.
    """
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    context = CoachContext(
        user_id=str(uid),
        skill_id=request.skill_id or "general",
        skill_level=0,
        activity_type=request.activity_type,
        activity_id=request.question_id or request.lesson_id or "unknown",
        language=request.language,
        explanation_language=request.language,
        student_message=request.student_message,
        code=request.code,
        output=request.output,
        expected_output=request.expected_output,
        error_message=request.error_message,
        test_results=request.test_results,
        hints_used=request.hints_used,
        attempt_number=request.attempt_number,
        time_spent_seconds=request.time_spent_seconds,
        variables=request.variables,
        simulation_state=request.simulation_state,
        lesson_id=request.lesson_id,
        question_id=request.question_id,
        metadata=request.metadata,
    )

    response = await captain_coach(str(uid), context)
    return {
        "success": True,
        **response.__dict__,
    }


class LessonExplanationRequest(BaseModel):
    lesson_id: str = Field(min_length=1, max_length=255)
    step_id: str = Field(min_length=1, max_length=255)
    student_message: str = Field(min_length=1, max_length=1000)


@router.post("/lesson-explanation")
async def lesson_explanation(req: LessonExplanationRequest, user=Depends(get_current_user)):
    """Optional formative teaching, not an assessment or evidence writer."""
    from app.services.lesson_service import get_public_lesson
    from app.content.curriculum.registry import LESSON_REGISTRY

    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(401, "Unauthenticated")

    lesson = LESSON_REGISTRY.get(req.lesson_id)
    if not lesson:
        raise HTTPException(404, "Lesson unavailable")

    step = next((s for s in lesson.get("steps", []) if isinstance(s, dict) and s.get("step_id") == req.step_id), None)
    if step is None:
        raise HTTPException(404, "Lesson step unavailable")

    # Restrict this endpoint to explicit teaching steps. Never supply quiz
    # options, answer keys, evaluator context, or client-declared assessment mode.
    if step.get("step_type") not in {"explain", "discover", "intuition", "teach", "demonstrate"}:
        raise HTTPException(403, "Alternative explanations are available on teaching steps only")

    content = step.get("content")
    if not isinstance(content, str) or not content.strip():
        raise HTTPException(422, "No authored explanation available")

    title = str(lesson.get("title") or req.lesson_id)[:200]
    objective = str(step.get("title") or title)[:200]

    context = CoachContext(
        user_id=str(uid),
        skill_id=str(lesson.get("skill_id") or lesson.get("srs_concept_tag") or title)[:200],
        skill_level=0,
        activity_type="learn",
        activity_id=f"{req.lesson_id}:{req.step_id}",
        language=request.student_message and context.language or "en",
        language=request.language or "en",
        explanation_language=request.language or "en",
        student_message=req.student_message.strip(),
        skill_id=str(lesson.get("skill_id") or lesson.get("srs_concept_tag") or title)[:200],
    )

    response = await captain_coach(str(uid), context)
    return {
        "success": True,
        **response.__dict__,
    }


class ActivityEventRequest(BaseModel):
    event_type: str = Field(min_length=1, max_length=64)
    action_id: str = Field(min_length=1, max_length=255)
    skill_id: Optional[str] = None
    domain: Optional[str] = None
    language: Optional[str] = None
    student_message: Optional[str] = None
    code: Optional[str] = None
    output: Optional[str] = None
    expected_output: Optional[str] = None
    error_message: Optional[str] = None
    hints_used: int = Field(default=0, ge=0, le=4)
    attempt_number: int = Field(default=1, ge=1)
    time_spent_seconds: int = Field(default=0, ge=0)
    variables: Optional[Dict[str, Any]] = None
    simulation_state: Optional[Dict[str, Any]] = None
    lesson_id: Optional[str] = None
    question_id: Optional[str] = None
    metadata: Dict[str, Any] = {}


@router.post("/event")
async def captain_byte_event(
    request: ActivityEventRequest,
    user=Depends(get_current_user),
):
    """Log an event and get contextual response if applicable.

    Events drive the Captain Byte lifecycle:
    explore → challenge → probe → repair → review

    The engine decides whether to respond with coaching or remain silent.
    """
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    context = CoachContext(
        user_id=str(uid),
        skill_id=request.skill_id or "general",
        skill_level=0,
        activity_type=request.action_type if hasattr(request, 'action_type') else "practice",
        activity_id=request.action_id,
        language=request.language,
        explanation_language=request.language,
        student_message=request.student_message,
        code=request.code,
        output=request.output,
        expected_output=request.expected_output,
        error_message=request.error_message,
        hints_used=request.hints_used,
        attempt_number=request.attempt_number,
        time_spent_seconds=request.time_spent_seconds,
        variables=request.variables,
        simulation_state=request.simulation_state,
        lesson_id=request.lesson_id,
        question_id=request.question_id,
        metadata=request.metadata,
    )

    response = await captain_coach(str(uid), context)
    return {
        "success": True,
        **response.__dict__,
    }


class HealthCheckResponse(BaseModel):
    status: str
    version: str
    providers: Dict[str, bool]
    version: str = "captain-byte-v1"


@router.get("/health")
async def captain_byte_health():
    """Health check for Captain Byte service."""
    return {
        "status": "healthy",
        "version": "captain-byte-v1",
        "providers": {
            "groq": bool(__import__("os").getenv("GROQ_API_KEY")),
            "openrouter": bool(__import__("os").getenv("OPENROUTER_API_KEY")),
        },
    }
