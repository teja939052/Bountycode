"""Formative coding checks against released questions. No mastery or reward writes."""
from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from app.middleware.auth import get_current_user
from app.services.question_store import get_grading_question
from app.services.code_executor import CodeExecutionEngine
from app.services.compiler_contracts import (
    CompilerContractError, normalize_question_contract, normalize_test_cases,
    safe_execution_result,
)

router = APIRouter(prefix="/api/v1/questions/solve", tags=["question-solve"])


class SubmitAnswer(BaseModel):
    question_id: str = Field(min_length=1, max_length=200)
    answer: str = Field(min_length=1, max_length=16000)
    language: Literal["c", "cpp", "python", "java"]
    time_taken: int = Field(default=0, ge=0)
    confidence: Optional[int] = None


@router.post("/submit")
async def submit_answer(payload: SubmitAnswer, question_id: Optional[str] = None,
                        user=Depends(get_current_user)):
    if question_id is not None and question_id != payload.question_id:
        raise HTTPException(422, "Conflicting question IDs")
    question = await get_grading_question(payload.question_id)
    if question is None:
        raise HTTPException(404, "Question not available")
    if question.get("format") != "code":
        raise HTTPException(422, "Coding question required")
    language = question.get("language")
    if language and language != payload.language:
        raise HTTPException(422, "Language not supported by this question")
    # Only the owned assessment route can grade function/class contracts.
    try:
        contract = normalize_question_contract(question, payload.language)
        if not contract.is_stdio:
            raise CompilerContractError("Function-based grading requires an owned assessment session")
        cases = normalize_test_cases(question, contract)
    except CompilerContractError as exc:
        raise HTTPException(422, str(exc)) from exc
    if not payload.answer.strip():
        raise HTTPException(422, "Code required")
    result = await CodeExecutionEngine().execute_against_test_cases(
        payload.answer, payload.language, [case.as_executor_case() for case in cases])
    if not isinstance(result, dict):
        raise HTTPException(503, "Invalid grading result")
    safe = safe_execution_result(result, contract, cases)
    if not safe["grading_valid"] or safe["execution_state"] != "completed":
        raise HTTPException(503, "Grading unavailable")
    passed = safe["passed_count"]
    # Recheck live release before returning the verdict.
    if await get_grading_question(payload.question_id, version=question["version"]) is None:
        raise HTTPException(409, "Question release changed")
    return {"all_passed": passed == len(cases), "passed_count": passed,
            "total_cases": len(cases), "score": round(100 * passed / len(cases), 2),
            "xp_gained": 0, "solved": False, "mode": "formative",
            "feedback": "Practice check only; no verified solve or mastery recorded."}


@router.get("/{question_id}/solution")
async def get_question_solution(question_id: str, hint_level: int = Query(1, ge=1, le=5),
                                user=Depends(get_current_user)):
    raise HTTPException(409, "Hints require an authorized practice encounter")
