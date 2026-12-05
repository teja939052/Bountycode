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
from pydantic import BaseModel
from typing import Optional, Dict, Any, List

from app.middleware.auth import get_current_user
from app.services.captain_byte import (
    CaptainByte, ActivityContext, get_captain_byte_response,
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
