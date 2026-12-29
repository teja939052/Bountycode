"""Canonical released-question coding submission flow.

Question content remains in versioned files, release authority remains
PostgreSQL, execution remains in the existing CodeExecutionEngine, and learner
submission state is persisted in the existing coding_submissions table.
"""
from __future__ import annotations

import asyncio
from typing import Any, Optional
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.code_executor import CodeExecutionEngine
from app.services.postgres_assessments import PostgresAssessmentService
from app.services.postgres_learning import PostgresLearningService
from app.services.question_store import get_grading_question
from app.models.learning import QuestionEncounter
from app.services.compiler_contracts import (
    CompilerContractError,
    cancelled_execution_result,
    normalize_question_contract,
    normalize_language,
    normalize_test_cases,
    prepare_execution,
    safe_execution_result,
)


class CodingSubmissionService:
    """Grade and persist one released coding-question attempt."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.assessments = PostgresAssessmentService(session)
        self.engine = CodeExecutionEngine()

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

        try:
            normalized_language = normalize_language(language)
        except CompilerContractError as exc:
            raise HTTPException(422, str(exc)) from exc
        question_language = str(question.get("language") or "").lower().strip()
        if question_language == "c++":
            question_language = "cpp"
        if question_language and question_language != normalized_language:
            raise HTTPException(422, "Language does not match this question")

        try:
            contract = normalize_question_contract(question, normalized_language)
            cases = normalize_test_cases(question, contract)
            prepared = prepare_execution(code, contract, cases)
        except CompilerContractError as exc:
            raise HTTPException(422, str(exc)) from exc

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

        # The repository stores code separately from execution evidence. Keep
        # protected cases and answer keys out of PostgreSQL JSONB. Flush before
        # execution so an assessment draft is retained even when the executor
        # times out or the request is cancelled.
        submission.code = code
        await self.session.flush()

        try:
            result = await self.engine.execute_against_test_cases(
                source_code=prepared.source_code,
                language=normalized_language,
                test_cases=prepared.executor_cases(),
                # Function/class contracts are adapted explicitly above. An
                # empty function_name prevents the legacy executor from
                # guessing or downgrading the contract.
                function_name="",
            )
        except asyncio.CancelledError:
            safe_result = cancelled_execution_result(contract, cases)
            await self.assessments.update_submission_result(
                submission.id, "cancelled", safe_result, 0
            )
            return {
                "submission_id": str(submission.id),
                "question_id": question_id,
                "solved": False,
                "status": "cancelled",
                "score": 0.0,
                "passed_count": 0,
                "total_count": len(cases),
                "summary": safe_result["summary"],
                "results": [],
                "xp_gained": 0,
                "learning": {"cancelled": True, "deduplicated": False},
            }

        if not isinstance(result, dict):
            result = {"success": False, "error": "Invalid grading result"}
        safe_result = safe_execution_result(result, contract, cases)
        state = safe_result["execution_state"]
        passed_count = int(safe_result["passed_count"])
        total_count = int(safe_result["total_count"])
        score = float(safe_result["score"])
        solved = bool(safe_result["all_passed"])

        if result.get("success") is not True and state not in {"timeout", "cancelled"}:
            # Keep the submitted draft and the failure state durable, but don't
            # turn an unavailable judge into learning evidence.
            await self.assessments.update_submission_result(
                submission.id, "error", safe_result, score
            )
            await self._commit_failure_state()
            raise HTTPException(503, result.get("error") or "Grading is temporarily unavailable")

        if not safe_result.get("grading_valid") and state not in {"timeout", "cancelled"}:
            await self.assessments.update_submission_result(
                submission.id, "error", safe_result, 0
            )
            await self._commit_failure_state()
            raise HTTPException(503, "Compiler returned invalid grading evidence")

        status = "timeout" if state == "timeout" else ("accepted" if solved else "wrong_answer")
        if state == "cancelled":
            await self.assessments.update_submission_result(
                submission.id, "cancelled", safe_result, 0
            )
            return {
                "submission_id": str(submission.id),
                "question_id": question_id,
                "solved": False,
                "status": "cancelled",
                "score": 0.0,
                "passed_count": passed_count,
                "total_count": total_count,
                "summary": safe_result["summary"],
                "results": [],
                "xp_gained": 0,
                "learning": {"cancelled": True, "deduplicated": False},
            }
        await self.assessments.update_submission_result(submission.id, status, safe_result, score)
        public_results = safe_result["results"]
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
        # The compiler request key deduplicates the submission request, but it
        # is client-controlled and must not become the identity of durable
        # learning evidence. The persisted submission UUID is server-owned and
        # stable across retries of this exact submission.
        learning_key = f"question-learning:submission:{submission.id}"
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
                # The encounter and assessment session above are created by
                # this server-side released-question submission path.  This
                # binding lets the canonical learning writer re-resolve the
                # trusted question/version before accepting the attempt as
                # independent evidence; client-supplied labels never grant it.
                "_bound_encounter": True,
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

    async def _commit_failure_state(self) -> None:
        """Make a failed judge attempt durable before the route raises 503.

        The route dependency rolls back its transaction on exceptions.  Error
        evidence is still valuable for diagnostics and compiler telemetry, so
        commit only the already-recorded failure boundary here.  Test doubles
        without a transaction API remain supported.
        """
        commit = getattr(self.session, "commit", None)
        if commit is not None:
            await commit()
