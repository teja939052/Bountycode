"""Canonical released-question coding submission flow.

Question content remains in versioned files, release authority remains
PostgreSQL, execution remains in the existing CodeExecutionEngine, and learner
submission state is persisted in the existing coding_submissions table.
"""
from __future__ import annotations

from typing import Any, Optional
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.code_executor import CodeExecutionEngine
from app.services.postgres_assessments import PostgresAssessmentService
from app.services.postgres_learning import PostgresLearningService
from app.services.question_store import get_grading_question
from app.models.learning import QuestionEncounter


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
        submission, deduplicated = await self.assessments.create_coding_submission(
            user_id=UUID(str(user_id)),
            question_id=question_id,
            code=code,
            language=normalized_language,
            idempotency_key=idempotency_key,
        )
        if deduplicated:
            stored = submission.execution_result or {}
            return {
                "submission_id": str(submission.id),
                "question_id": question_id,
                "solved": submission.status == "accepted" or stored.get("all_passed") is True,
                "status": submission.status,
                "score": float(submission.score or 0),
                "passed_count": int(stored.get("passed_count") or 0),
                "total_count": int(stored.get("total_count") or 0),
                "summary": stored.get("summary") or "Submission already recorded",
                "results": stored.get("results", []),
                "xp_gained": 0,
                "learning": {"deduplicated": True},
            }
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

        # A server-graded coding result is also a learning observation. Bind it
        # to a server-created encounter so the canonical learning service may
        # update mastery, SRS and repair state. Browser execution remains
        # formative and never reaches this path as grading evidence.
        assessment_session_id = uuid4()
        encounter = QuestionEncounter(
            user_id=UUID(str(user_id)),
            assessment_session_id=assessment_session_id,
            question_id=question_id,
        )
        self.session.add(encounter)
        await self.session.flush()
        learning_key = idempotency_key or f"coding-submission:{submission.id}"
        learning = await PostgresLearningService(self.session).record_activity(
            user_id=UUID(str(user_id)),
            activity_type="practice",
            score=min(10.0, max(0.0, score / 10.0)),
            activity_data={
                "skill_id": question.get("skill_id"),
                "question_id": question_id,
                "idempotency_key": learning_key,
                "content_version": str(question.get("version") or "unknown"),
                "grading_version": "released-coding-v1",
                "language": normalized_language,
                "submitted_answer": code,
                "source": "released_coding_submission",
                "server_graded": True,
                "verification_version": "released-coding-v1",
                "source_bank": question.get("source") or question.get("source_bank"),
                "time_spent_seconds": 0,
                "hints_used": 0,
                "attempt_number": 1,
                "metadata": {"submission_id": str(submission.id)},
            },
            award_reward=solved,
            encounter_id=encounter.id,
            assessment_session_id=assessment_session_id,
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
            "xp_gained": int(learning.get("xp_awarded", 0) or 0),
            "learning": {
                "event_id": learning.get("event_id"),
                "repair_id": learning.get("repair_id"),
                "mastery_after": learning.get("mastery_after"),
                "deduplicated": bool(learning.get("deduplicated", False)),
            },
        }
