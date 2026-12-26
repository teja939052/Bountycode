"""Captain Byte routes — contextual personal teacher backend.

Uses the canonical plus-work CaptainByte service:

class CaptainByte:
    def __init__(self) -> None
    async def respond(user_id, context: ActivityContext,
                      student_message=None) -> CaptainByteResponse

Singleton: captain_byte = CaptainByte()
Convenience: get_captain_byte_response(user_id, context, student_message)

Captain Byte never awards mastery, never reveals private answers, and
respects activity-type assistance restrictions.
"""

from dataclasses import asdict
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List

from app.middleware.auth import get_current_user
from app.services.captain_byte import (
    CaptainByte, ActivityContext, get_captain_byte_response, captain_byte_contextual,
)

router = APIRouter(prefix="/api/v1/captain-byte", tags=["captain-byte"])


class CaptainByteRequest(BaseModel):
    activity_type: str = "learn"
    skill_id: Optional[str] = None
    topic: Optional[str] = None
    sub_topic: Optional[str] = None
    language: Optional[str] = None
    code: Optional[str] = None
    output: Optional[str] = None
    expected_output: Optional[str] = None
    error_message: Optional[str] = None
    test_results: Optional[list] = None
    hints_used: int = 0
    attempt_number: int = 1
    time_spent_seconds: int = 0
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

    context = ActivityContext(
        activity_type=request.activity_type,
        skill_id=request.skill_id,
        topic=request.topic,
        sub_topic=request.sub_topic,
        language=request.language,
        code=request.code,
        output=request.output,
        expected_output=request.expected_output,
        error_message=request.error_message,
        test_results=request.test_results,
        hints_used=request.hints_used,
        attempt_number=request.attempt_number,
        time_spent_seconds=request.time_spent_seconds,
        variables=request.variables,
        call_stack=request.call_stack,
        diagram_refs=request.diagram_refs,
        equation_refs=request.equation_refs,
        simulation_state=request.simulation_state,
        lesson_id=request.lesson_id,
        question_id=request.question_id,
        metadata=request.metadata,
    )

    response = await get_captain_byte_response(
        str(uid), asdict(context), request.student_message
    )
    return {"success": True, **response}


class LessonExplanationRequest(BaseModel):
    lesson_id: str = Field(min_length=1, max_length=255)
    step_id: str = Field(min_length=1, max_length=255)
    student_message: str = Field(min_length=1, max_length=1000)


@router.post("/lesson-explanation")
async def lesson_explanation(req: LessonExplanationRequest, user=Depends(get_current_user)):
    """Optional formative teaching, not an assessment or evidence writer."""
    from app.services.lesson_service import get_public_lesson
    from app.content.curriculum_quarantine import is_servable
    from app.content.curriculum.registry import get_lesson_dict
    from app.content.lesson_access import lesson_available
    from app.database import get_session_factory
    from app.services.lesson_coaching_allowance import reserve_lesson_request
    from uuid import UUID

    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(401, "Unauthenticated")
    if not req.student_message.strip():
        raise HTTPException(422, "Ask a non-blank question")
    try:
        uid_uuid = UUID(str(uid))
    except (ValueError, TypeError):
        raise HTTPException(401, "Unauthenticated")
    # Preview content must never authorize model access. Resolve exact canonical
    # identity (not client-declared context) and do not use preview permission.
    raw = get_lesson_dict(req.lesson_id) if is_servable(req.lesson_id) else None
    lesson = await get_public_lesson(req.lesson_id) if lesson_available(raw, req.lesson_id, preview=False) else None
    if not isinstance(lesson, dict):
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
    stable_id = str(raw.get("lesson_id") or raw.get("slug") or raw.get("id") or req.lesson_id)
    if stable_id != req.lesson_id:
        raise HTTPException(404, "Lesson unavailable")
    try:
        async with get_session_factory()() as session:
            remaining = await reserve_lesson_request(session, uid_uuid, stable_id)
            await session.commit()
    except Exception:
        raise HTTPException(503, "AI guidance is unavailable. Use the authored hints.") from None
    if remaining is None:
        raise HTTPException(429, "Three AI requests used for this module. Authored hints remain available.")
    response = await captain_byte_contextual(
        skill=str(lesson.get("skill_id") or lesson.get("srs_concept_tag") or title)[:200],
        objective=objective,
        public_task="Explain the teaching concept using a different small example.",
        mode="learning",
        student_message=req.student_message.strip(),
        facts=[{"id": "authored_explanation", "text": content[:1200]}],
        tools=[],
        authored_fallback=content[:1200],
        user_id=str(uid),
    )
    return {**response, "remaining_requests": remaining}
