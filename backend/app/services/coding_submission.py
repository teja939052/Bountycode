"""Canonical released-question coding submission flow.

Question content remains in versioned files, release authority remains
PostgreSQL, execution remains in the existing CodeExecutionEngine, and learner
submission state is persisted in the existing coding_submissions table.
"""
from __future__ import annotations

from typing import Any, Optional
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.code_executor import CodeExecutionEngine
from app.services.postgres_assessments import PostgresAssessmentService
from app.services.question_store import get_grading_question


class CodingSubmissionService:
    """Grade and persist one released coding-question attempt."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.assessments = PostgresAssessmentService(session)
        self.engine = CodeExecutionEngine()

    @staticmethod
    def _cases(question: dict[str, Any]) -> list[dict[str, Any]]:
        visible = question.get("visible_test_cases") or []
        hidden = question.get("hidden_test_cases") or question.get("hidden_testcases") or []
        if not isinstance(visible, list) or not isinstance(hidden, list) or not hidden:
            raise HTTPException(422, "Validated visible and hidden grading cases are required")

        cases: list[dict[str, Any]] = []
        for is_hidden, source in ((False, visible), (True, hidden)):
            for case in source:
                if not isinstance(case, dict) or not isinstance(case.get("input", ""), str):
                    raise HTTPException(422, "Unsupported grading input")
                expected = case.get("expected", case.get("expected_output"))
                if not isinstance(expected, str):
                    raise HTTPException(422, "Unsupported grading output")
                cases.append({"input": case.get("input", ""), "expected": expected, "is_hidden": is_hidden})
        return cases

    @staticmethod
    def _public_results(raw: dict[str, Any]) -> list[dict[str, Any]]:
        """Keep hidden inputs, expected values and actual output private."""
        result: list[dict[str, Any]] = []
        for item in raw.get("results", raw.get("test_case_results", [])):
            if not isinstance(item, dict) or item.get("is_hidden") is True:
                continue
            result.append({
                key: item[key]
                for key in ("test_case_index", "passed", "input", "expected", "actual", "error", "execution_time")
                if key in item
            })
        return result

    async def submit(
        self,
        *,
        user_id: str,
        question_id: str,
        code: str,
        language: str,
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        if not code.strip():
            raise HTTPException(422, "Code required")

        question = await get_grading_question(question_id, session=self.session)
        if question is None or question.get("format") != "code":
            raise HTTPException(404, "Released coding question not available")

        normalized_language = language.lower().strip()
        question_language = str(question.get("language") or "").lower().strip()
        if question_language and question_language != normalized_language:
            raise HTTPException(422, "Language does not match this question")

        cases = self._cases(question)
        submission, _ = await self.assessments.create_coding_submission(
            user_id=UUID(str(user_id)),
            question_id=question_id,
            code=code,
            language=normalized_language,
            idempotency_key=idempotency_key,
        )
        result = await self.engine.execute_against_test_cases(
            source_code=code,
            language=normalized_language,
            test_cases=cases,
            function_name=str(question.get("function_name") or ""),
        )
        if result.get("success") is not True:
            raise HTTPException(503, result.get("error") or "Grading is temporarily unavailable")

        passed_count = int(result.get("passed_count") or 0)
        total_count = int(result.get("total_count") or len(cases))
        score = float(result.get("score") or 0)
        solved = bool(result.get("all_passed")) and passed_count == total_count
        public_results = self._public_results(result)
        safe_result = {
            "all_passed": solved,
            "passed_count": passed_count,
            "total_count": total_count,
            "score": score,
            "summary": result.get("summary") or f"{passed_count}/{total_count} test cases passed",
            "results": public_results,
        }

        # The repository stores code separately from execution evidence. Keep
        # protected cases and answer keys out of PostgreSQL JSONB.
        submission.code = code
        await self.session.flush()
        status = "accepted" if solved else "wrong_answer"
        await self.assessments.update_submission_result(submission.id, status, safe_result, score)
        if public_results:
            await self.assessments.store_execution_results(
                submission.id,
                [
                    {
                        "test_case_id": str(item.get("test_case_index", index + 1)),
                        "passed": bool(item.get("passed")),
                        "expected": item.get("expected"),
                        "actual": item.get("actual"),
                        "execution_time_ms": item.get("execution_time", 0),
                    }
                    for index, item in enumerate(public_results)
                ],
            )

        return {
            "submission_id": str(submission.id),
            "question_id": question_id,
            "solved": solved,
            "status": status,
            "score": score,
            "passed_count": passed_count,
            "total_count": total_count,
            "summary": safe_result["summary"],
            "results": public_results,
            "xp_gained": 0,
        }
