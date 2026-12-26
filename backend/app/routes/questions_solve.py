"""Formative coding checks against released questions. No mastery or reward writes."""
from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from app.middleware.auth import get_current_user
from app.services.question_store import get_grading_question
from app.services.code_executor import CodeExecutionEngine
from app.services.feature_flags import is_feature_enabled

router = APIRouter(prefix="/api/v1/questions/solve", tags=["question-solve"])


class SubmitAnswer(BaseModel):
    question_id: str = Field(min_length=1, max_length=200)
    answer: str = Field(min_length=1, max_length=16000)
    language: Literal["c", "cpp", "python", "java"]
    time_taken: int = Field(default=0, ge=0)
    confidence: Optional[int] = None
    content_version: Optional[str] = Field(default=None, max_length=100)


def validated_code_cases(question: dict) -> list[dict]:
    # This legacy route supports explicit stdin/stdout cases only.
    if question.get("function_name"):
        raise HTTPException(422, "Function-based grading requires an owned assessment session")
    hidden = question.get("hidden_test_cases") or question.get("hidden_testcases")
    visible = question.get("visible_test_cases") or []
    if not isinstance(hidden, list) or not hidden or not isinstance(visible, list):
        raise HTTPException(422, "Validated grading cases required")
    cases = []
    for case in visible + hidden:
        if not isinstance(case, dict) or not isinstance(case.get("input"), str):
            raise HTTPException(422, "Unsupported grading case")
        expected = case.get("expected", case.get("expected_output"))
        if not isinstance(expected, str):
            raise HTTPException(422, "Unsupported expected output")
        cases.append({"input": case["input"], "expected": expected, "is_hidden": True})
    return cases


@router.post("/submit")
async def submit_answer(payload: SubmitAnswer, question_id: Optional[str] = None,
                        user=Depends(get_current_user)):
    if question_id is not None and question_id != payload.question_id:
        raise HTTPException(422, "Conflicting question IDs")
    if not is_feature_enabled("compiler"):
        raise HTTPException(503, "Code execution is temporarily unavailable")
    question = await get_grading_question(payload.question_id, version=payload.content_version)
    if question is None:
        raise HTTPException(404, "Question not available")
    if question.get("format") != "code":
        raise HTTPException(422, "Coding question required")
    language = question.get("language")
    if language and language != payload.language:
        raise HTTPException(422, "Language not supported by this question")
    cases = validated_code_cases(question)
    if not payload.answer.strip():
        raise HTTPException(422, "Code required")
    result = await CodeExecutionEngine().execute_against_test_cases(
        payload.answer, payload.language, cases)
    if not result.get("success") or result.get("total_count") != len(cases):
        raise HTTPException(503, "Grading unavailable")
    passed = result.get("passed_count")
    if type(passed) is not int or not 0 <= passed <= len(cases):
        raise HTTPException(503, "Invalid grading result")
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
