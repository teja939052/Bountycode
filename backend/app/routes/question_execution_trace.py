"""Question-bound execution evidence route.

The router is intentionally separate from the compiler router so the release
lookup and public projection remain explicit.  Register it in the canonical
route registry when the shared registry change is approved.
"""
from fastapi import APIRouter, Depends, HTTPException

from app.database import get_session
from app.middleware.auth import get_current_user
from app.services.question_execution_trace import (
    QuestionExecutionTraceRequest,
    QuestionExecutionTraceResponse,
    QuestionTraceNotFound,
    build_question_execution_trace,
)


router = APIRouter(prefix="/api/v1/questions", tags=["question-execution-trace"])


@router.post("/{question_id}/execution-trace", response_model=QuestionExecutionTraceResponse)
async def question_execution_trace(
    question_id: str,
    request: QuestionExecutionTraceRequest,
    user=Depends(get_current_user),
    session=Depends(get_session),
) -> QuestionExecutionTraceResponse:
    """Return release-bound trace evidence with explicit provenance."""

    try:
        return await build_question_execution_trace(question_id, request, session=session)
    except QuestionTraceNotFound as exc:
        raise HTTPException(status_code=404, detail="Question not found") from exc
