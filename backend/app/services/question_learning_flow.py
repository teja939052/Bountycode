"""Canonical question-to-mastery flow adapter.

This module is intentionally an adapter, not a second learning engine.  The
compiler owns execution, ``question_store`` owns release eligibility,
``PostgresLearningService`` owns attempt/evidence fan-out, and
``QuestionIntelligenceService`` owns deterministic diagnosis and repair
projection.  The adapter only composes those boundaries into the student flow.

The public methods never accept a client-supplied score or diagnosis.  A
persisted compiler submission is the only write entry point, and every public
projection is allow-listed so answer keys, source code, hidden tests and
misconception answer material cannot leak through this flow.
"""
from __future__ import annotations

import inspect
from typing import Any, Awaitable, Callable, Optional
from uuid import UUID, uuid4

from fastapi import HTTPException

from app.models.learning import QuestionEncounter
from app.repositories.assessments import CodingSubmissionRepository
from app.repositories.learning import (
    LearnerSkillStateRepository,
    LearningAttemptRepository,
    LearningEvidenceRepository,
    RepairMissionRepository,
    SkillRepository,
)
from app.services.postgres_learning import PostgresLearningService
from app.services.question_intelligence import QuestionIntelligenceService


def _uuid(value: Any, label: str) -> UUID:
    try:
        return value if isinstance(value, UUID) else UUID(str(value))
    except (TypeError, ValueError, AttributeError) as exc:
        raise HTTPException(422, f"Invalid {label}") from exc


def _text(value: Any) -> Optional[str]:
    if value is None:
        return None
    value = str(value).strip()
    return value or None


def _str_id(value: Any) -> Optional[str]:
    return _text(value)


def _learning_idempotency_key(submission_id: UUID) -> str:
    """Return the adapter's idempotency identity for one persisted submission.

    The compiler's client key identifies a client request and is not a safe
    identity for a learning event: a client can accidentally reuse it on a
    different persisted submission.  The submission UUID is server-owned and
    immutable, so retries of the same submission deduplicate while a different
    submission can never inherit the first submission's attempt/evidence.
    """

    return f"question-learning:submission:{submission_id}"


def _validated_case_outcomes(execution: dict[str, Any]) -> tuple[int, int, bool]:
    """Validate and derive the aggregate result from individual case outcomes.

    ``passed_count`` and ``all_passed`` are compiler summaries, not evidence.
    A valid learning projection requires every case outcome and derives the
    aggregate from those outcomes.  This prevents an empty/partial result list
    from being accepted merely because its reported counters look plausible.
    """

    passed_count = execution.get("passed_count")
    total_count = execution.get("total_count")
    all_passed = execution.get("all_passed")
    results = execution.get("results")
    if (
        type(passed_count) is not int
        or type(total_count) is not int
        or total_count <= 0
        or not 0 <= passed_count <= total_count
        or type(all_passed) is not bool
        or not isinstance(results, list)
        or len(results) != total_count
    ):
        raise HTTPException(503, "Compiler returned an invalid grading contract")

    derived_passed = 0
    for result in results:
        if not isinstance(result, dict) or type(result.get("passed")) is not bool:
            raise HTTPException(503, "Compiler case outcomes are incomplete or invalid")
        derived_passed += int(result["passed"])

    derived_all_passed = derived_passed == total_count
    if derived_passed != passed_count or derived_all_passed is not all_passed:
        raise HTTPException(503, "Compiler aggregate outcome does not match case outcomes")
    return derived_passed, total_count, derived_all_passed


def _attr(row: Any, key: str, default: Any = None) -> Any:
    if isinstance(row, dict):
        return row.get(key, default)
    return getattr(row, key, default)


def _iso(value: Any) -> Optional[str]:
    return value.isoformat() if value is not None and hasattr(value, "isoformat") else _text(value)


def _safe_question(question: Any) -> Optional[dict[str, Any]]:
    """Return a recommendation projection without grading material."""

    if not isinstance(question, dict):
        return None
    allowed = (
        "id", "version", "type", "format", "question", "title", "topic",
        "sub_topic", "difficulty", "skill_id", "estimated_minutes", "companies",
        "company", "language", "pattern", "starter_code", "constraints",
        "examples", "hint_count", "trust_status", "serving_status",
    )
    projected = {key: question[key] for key in allowed if key in question}
    # Do not trust a detached store object as a serving claim.  The canonical
    # store has already checked this, but making it explicit prevents a future
    # caller from accidentally projecting a draft candidate.
    projected.pop("answer", None)
    projected.pop("correct_answer", None)
    projected.pop("solution", None)
    projected.pop("hidden_test_cases", None)
    projected.pop("hidden_testcases", None)
    projected.pop("test_cases", None)
    return _strip_private(projected)


_PRIVATE_KEYS = frozenset({
    "answer", "correct_answer", "expected", "expected_output", "solution",
    "hidden", "hidden_test_cases", "hidden_testcases", "private_tests",
    "test_cases", "testcases", "grading_key", "source_code",
})


def _strip_private(value: Any) -> Any:
    """Defensively remove grading material from nested service projections."""

    if isinstance(value, dict):
        clean = {}
        for key, item in value.items():
            normalized = str(key).strip().lower()
            if normalized in _PRIVATE_KEYS or normalized.startswith("hidden_"):
                continue
            clean[key] = _strip_private(item)
        return clean
    if isinstance(value, list):
        return [_strip_private(item) for item in value]
    return value


def _safe_attempt(attempt: Any) -> dict[str, Any]:
    metadata = _attr(attempt, "attempt_metadata", {})
    metadata = metadata if isinstance(metadata, dict) else {}
    return {
        "attempt_id": str(_attr(attempt, "id")),
        "question_id": _text(_attr(attempt, "question_id")) or "",
        "activity_type": _text(_attr(attempt, "activity_type")) or "",
        "score": float(_attr(attempt, "score", 0) or 0),
        "passed": bool(_attr(attempt, "passed", False)),
        "evidence_type": _text(_attr(attempt, "evidence_type")),
        "attempt_number": int(_attr(attempt, "attempt_number", 1) or 1),
        "created_at": _iso(_attr(attempt, "created_at")),
        "server_graded": metadata.get("server_graded") is True,
        "trust_status": metadata.get("trust_status") if metadata.get("trust_status") == "TRUSTED" else None,
        "content_version": _text(metadata.get("content_version")),
        "grading_version": _text(metadata.get("grading_version")),
        "source": _text(metadata.get("source")),
        "diagnosis_codes": [
            str(code) for code in metadata.get("diagnosis_codes", [])
            if isinstance(code, str)
        ][:4],
    }


def _safe_evidence(evidence: Any) -> dict[str, Any]:
    data = _attr(evidence, "evidence_data", {})
    data = data if isinstance(data, dict) else {}
    return {
        "evidence_id": str(_attr(evidence, "id")),
        "evidence_type": _text(_attr(evidence, "evidence_type")),
        "passed": data.get("passed") if isinstance(data.get("passed"), bool) else None,
        "score": float(data["score"]) if isinstance(data.get("score"), (int, float)) else None,
        "time_spent_seconds": data.get("time_spent_seconds") if isinstance(data.get("time_spent_seconds"), int) else None,
        "hints_used": data.get("hints_used") if isinstance(data.get("hints_used"), int) else None,
        "attempt_number": data.get("attempt_number") if isinstance(data.get("attempt_number"), int) else None,
        "diagnosis_codes": [
            str(code) for code in data.get("diagnosis_codes", [])
            if isinstance(code, str)
        ][:4],
        "repair_id": _str_id(data.get("repair_id")),
    }


def _safe_misconceptions(values: Any) -> list[dict[str, Any]]:
    if not isinstance(values, list):
        return []
    result = []
    for value in values[:4]:
        if not isinstance(value, dict):
            continue
        item = {
            key: value[key]
            for key in ("misconception_id", "name", "subject", "confidence", "matched_evidence", "repair_activity")
            if key in value
        }
        if isinstance(item.get("matched_evidence"), list):
            item["matched_evidence"] = [str(x) for x in item["matched_evidence"][:4]]
        if item:
            result.append(item)
    return result


def _safe_plan(plan: Any) -> Optional[dict[str, Any]]:
    if not isinstance(plan, dict):
        return None
    safe = {
        key: plan[key]
        for key in (
            "version", "next_action", "skill_id", "primary_diagnosis",
            "diagnosis_codes", "guided_step", "observed_failure", "summary",
        )
        if key in plan
    }
    retest = plan.get("retest")
    if isinstance(retest, dict):
        safe["retest"] = {
            key: retest[key]
            for key in ("required", "evidence_type", "fresh_question", "hints_allowed")
            if key in retest
        }
    misconception = plan.get("misconception")
    if isinstance(misconception, dict):
        safe["misconception"] = {
            key: misconception[key]
            for key in ("misconception_id", "name", "subject", "confidence", "repair_activity", "resolution_criteria")
            if key in misconception
        }
    steps = plan.get("steps")
    if isinstance(steps, list):
        safe_steps = []
        for step in steps[:8]:
            if not isinstance(step, dict):
                continue
            projected = {
                key: step[key]
                for key in ("step", "kind", "title", "description", "evidence_required")
                if key in step
            }
            # The existing misconception plan can contain the literal
            # unfamiliar retest prompt. The retest endpoint owns that content;
            # the guided mission must not reveal it early.
            if projected.get("kind") == "verify":
                projected["description"] = "Complete a fresh unfamiliar question through the independent retest route."
            safe_steps.append(projected)
        safe["steps"] = safe_steps
    return safe


def _safe_intelligence(result: dict[str, Any]) -> dict[str, Any]:
    diagnosis = result.get("diagnosis") if isinstance(result.get("diagnosis"), dict) else {}
    repair = result.get("repair") if isinstance(result.get("repair"), dict) else {}
    retest = result.get("retest") if isinstance(result.get("retest"), dict) else {}
    mastery = result.get("mastery") if isinstance(result.get("mastery"), dict) else {}
    evidence = result.get("evidence") if isinstance(result.get("evidence"), dict) else {}
    visualization = result.get("visualization") if isinstance(result.get("visualization"), dict) else None

    # The visualization projection is already allow-listed by the canonical
    # intelligence service, but retain only its public, non-grading fields.
    safe_visualization = None
    if visualization is not None:
        safe_visualization = _strip_private({
            key: visualization[key]
            for key in ("status", "question_id", "content_version", "binding", "request", "context", "reason")
            if key in visualization
        })

    return {
        "status": result.get("status"),
        "attempt_id": result.get("attempt_id"),
        "question_id": result.get("question_id"),
        "reason": result.get("reason"),
        "evidence": {
            key: evidence[key]
            for key in ("quality", "server_graded", "trust_status", "evidence_type", "failure_classification", "failure_fields")
            if key in evidence
        },
        "diagnosis": {
            key: diagnosis[key]
            for key in ("status", "source", "subject", "question_type", "codes", "computed_codes", "recorded_codes", "reason")
            if key in diagnosis
        } | {"misconceptions": _safe_misconceptions(diagnosis.get("misconceptions"))},
        "visualization": safe_visualization,
        "repair": {
            "status": repair.get("status"),
            "mission_id": _str_id(repair.get("mission_id")),
            "plan": _safe_plan(repair.get("plan")),
        },
        "retest": {
            key: retest[key]
            for key in ("required", "status", "independent", "fresh_question", "hints_allowed", "selection_source", "available", "start_endpoint", "gate", "reason")
            if key in retest
        },
        "mastery": {
            key: mastery[key]
            for key in ("advance_allowed", "gate", "required_evidence_type", "fresh_question_required", "hints_allowed", "current_level", "current_score", "reason", "retest_status")
            if key in mastery
        },
    }


class QuestionLearningFlowService:
    """Compose the canonical persisted question learning loop."""

    def __init__(
        self,
        session: Any,
        *,
        attempt_repo: Any = None,
        evidence_repo: Any = None,
        submission_repo: Any = None,
        skill_repo: Any = None,
        mission_repo: Any = None,
        skill_state_repo: Any = None,
        learning_service: Any = None,
        intelligence: Any = None,
        question_finder: Optional[Callable[..., Awaitable[list[dict]]]] = None,
        retest_starter: Optional[Callable[..., Awaitable[dict]]] = None,
    ) -> None:
        self.session = session
        self.attempt_repo = attempt_repo or LearningAttemptRepository(session)
        self.evidence_repo = evidence_repo or LearningEvidenceRepository(session)
        self.submission_repo = submission_repo or CodingSubmissionRepository(session)
        self.skill_repo = skill_repo or SkillRepository(session)
        self.mission_repo = mission_repo or RepairMissionRepository(session)
        self.skill_state_repo = skill_state_repo or LearnerSkillStateRepository(session)
        self.learning_service = learning_service or PostgresLearningService(session)
        self.intelligence = intelligence or QuestionIntelligenceService(session)
        self.question_finder = question_finder
        self.retest_starter = retest_starter

    async def _owned_attempt(self, user_id: UUID, attempt_id: UUID) -> Any:
        attempt = await self.attempt_repo.get_by_id(attempt_id)
        if attempt is None or _uuid(_attr(attempt, "user_id"), "attempt owner") != user_id:
            raise HTTPException(404, "Attempt not found")
        return attempt

    async def project_attempt(self, user_id: UUID | str, attempt_id: UUID | str) -> dict[str, Any]:
        uid = _uuid(user_id, "user")
        aid = _uuid(attempt_id, "attempt")
        attempt = await self._owned_attempt(uid, aid)
        rows = await self.evidence_repo.get_by_attempt(aid)
        return {
            "flow": "question_learning",
            "status": "persisted" if rows else "evidence_missing",
            "attempt": _safe_attempt(attempt),
            "evidence": [_safe_evidence(row) for row in rows],
            "mastery": {
                "advance_allowed": bool(
                    _attr(attempt, "passed", False)
                    and _attr(attempt, "evidence_type") == "independent"
                    and (_attr(attempt, "attempt_metadata", {}) or {}).get("server_graded") is True
                ),
                "source": "canonical_postgres_learning_service",
            },
        }

    async def persist_submission(self, user_id: UUID | str, submission_id: UUID | str) -> dict[str, Any]:
        """Project one owned, already-graded compiler submission into learning.

        The request contains only the submission identity. Score, pass state,
        case counts and release version are all read from the server-owned
        submission and current trusted question release.
        """

        uid = _uuid(user_id, "user")
        sid = _uuid(submission_id, "submission")
        submission = await self.submission_repo.get_by_id(sid)
        if submission is None or _uuid(_attr(submission, "user_id"), "submission owner") != uid:
            raise HTTPException(404, "Submission not found")

        question_id = _text(_attr(submission, "question_id"))
        if not question_id:
            raise HTTPException(409, "Submission has no question identity")

        execution = _attr(submission, "execution_result", {})
        execution = execution if isinstance(execution, dict) else {}
        state = _text(execution.get("execution_state"))
        status = _text(_attr(submission, "status"))
        if status not in {"accepted", "wrong_answer"} or state in {"pending", "timeout", "cancelled", "error"}:
            return {
                "flow": "question_learning",
                "status": "infrastructure_failure" if state in {"timeout", "cancelled", "error", "pending"} else "not_gradable",
                "persisted": False,
                "submission_id": str(sid),
                "question_id": question_id,
                "mastery_impact": "none",
                "reason": "Authoritative compiler evidence is not complete; mastery was not changed.",
            }
        if execution.get("grading_valid") is not True:
            return {
                "flow": "question_learning",
                "status": "evidence_rejected",
                "persisted": False,
                "submission_id": str(sid),
                "question_id": question_id,
                "mastery_impact": "none",
                "reason": "The compiler did not provide valid authoritative grading evidence.",
            }

        # A completed, valid compiler result still needs a live trusted
        # release before it can affect learning state.  Incomplete/error
        # results returned above never need a content lookup because they do
        # not write evidence or mastery.
        from app.services.question_store import get_grading_question

        question = await get_grading_question(question_id, session=self.session)
        if question is None:
            raise HTTPException(409, "Question release is not currently trusted and published")

        passed_count, total_count, all_passed = _validated_case_outcomes(execution)
        if (status == "accepted") is not all_passed:
            raise HTTPException(503, "Compiler status does not match case outcomes")

        # Never use the client request key as the learning identity.  It may
        # legally be reused by a client for another persisted submission.
        learning_key = _learning_idempotency_key(sid)
        existing = await self.attempt_repo.get_by_idempotency_key(uid, learning_key)
        if existing is not None:
            projection = await self.project_attempt(uid, _attr(existing, "id"))
            return {
                "flow": "question_learning",
                "status": "deduplicated",
                "persisted": True,
                "submission_id": str(sid),
                "question_id": question_id,
                "attempt": projection["attempt"],
                "evidence": projection["evidence"],
                "mastery_impact": "unchanged_on_retry",
            }

        assessment_session_id = uuid4()
        encounter = QuestionEncounter(
            user_id=uid,
            assessment_session_id=assessment_session_id,
            question_id=question_id,
        )
        self.session.add(encounter)
        await self.session.flush()
        score = round((passed_count / total_count) * 10, 6)
        result = await self.learning_service.record_activity(
            user_id=uid,
            activity_type="practice",
            score=score,
            activity_data={
                "skill_id": question.get("skill_id"),
                "question_id": question_id,
                "idempotency_key": learning_key,
                "content_version": str(question.get("version") or "unknown"),
                "grading_version": "released-coding-v1",
                "language": _text(_attr(submission, "language")) or "unknown",
                "submitted_answer": _attr(submission, "code", ""),
                "source": "question_learning_adapter",
                "server_graded": True,
                "grading_valid": True,
                "verification_version": "released-coding-v1",
                "all_passed": all_passed,
                "passed_count": passed_count,
                "total": total_count,
                "time_spent_seconds": 0,
                "hints_used": 0,
                "attempt_number": 1,
                "source_bank": question.get("source") or question.get("source_bank"),
            },
            award_reward=all_passed,
            encounter_id=encounter.id,
            assessment_session_id=assessment_session_id,
        )
        event_id = result.get("event_id") if isinstance(result, dict) else None
        projection = None
        if event_id:
            projection = await self.project_attempt(uid, event_id)
        return {
            "flow": "question_learning",
            "status": "persisted",
            "persisted": True,
            "submission_id": str(sid),
            "question_id": question_id,
            "attempt": projection["attempt"] if projection else {"attempt_id": event_id},
            "evidence": projection["evidence"] if projection else [],
            "learning": {
                key: result[key]
                for key in ("passed", "score", "repair_id", "mastery_after", "deduplicated")
                if isinstance(result, dict) and key in result
            },
            "mastery_impact": "updated_from_authoritative_compiler_evidence",
        }

    async def diagnose(self, user_id: UUID | str, attempt_id: UUID | str) -> dict[str, Any]:
        uid = _uuid(user_id, "user")
        aid = _uuid(attempt_id, "attempt")
        await self._owned_attempt(uid, aid)
        result = await self.intelligence.analyze_incorrect_attempt(uid, aid)
        if result.get("status") == "not_found":
            raise HTTPException(404, "Attempt not found")
        if result.get("status") == "not_incorrect":
            raise HTTPException(409, "Question intelligence requires an incorrect attempt")
        return _safe_intelligence(result)

    async def guided_repair(self, user_id: UUID | str, attempt_id: UUID | str) -> dict[str, Any]:
        result = await self.diagnose(user_id, attempt_id)
        repair = result.get("repair") or {}
        mission_id = _str_id(repair.get("mission_id"))
        if result.get("status") != "repair_pending" or not mission_id:
            raise HTTPException(409, "A trusted independent failure with an open repair mission is required")
        uid = _uuid(user_id, "user")
        mission = await self.mission_repo.get_by_id(_uuid(mission_id, "repair mission"))
        if mission is None or _uuid(_attr(mission, "user_id"), "mission owner") != uid:
            raise HTTPException(404, "Repair mission not found")
        if _text(_attr(mission, "status")) not in {"open", "in_progress"}:
            raise HTTPException(409, "Repair mission is no longer open")
        return {
            "flow": "question_learning",
            "status": "guided_repair_ready",
            "mission": {
                "mission_id": str(_attr(mission, "id")),
                "title": _text(_attr(mission, "title")),
                "description": _text(_attr(mission, "description")),
                "status": _text(_attr(mission, "status")),
                "tier": _text(_attr(mission, "tier")),
                "estimated_minutes": _attr(mission, "estimated_minutes"),
            },
            "plan": repair.get("plan"),
            "diagnosis": result.get("diagnosis"),
            "visualization": result.get("visualization"),
            "retest": result.get("retest"),
        }

    async def start_independent_retest(self, user_id: UUID | str, attempt_id: UUID | str) -> dict[str, Any]:
        uid = _uuid(user_id, "user")
        aid = _uuid(attempt_id, "attempt")
        attempt = await self._owned_attempt(uid, aid)
        result = await self.diagnose(uid, aid)
        mission_id = _str_id((result.get("repair") or {}).get("mission_id"))
        if not mission_id:
            raise HTTPException(409, "Open repair mission is required before an independent retest")
        mission = await self.mission_repo.get_by_id(_uuid(mission_id, "repair mission"))
        if mission is None or _uuid(_attr(mission, "user_id"), "mission owner") != uid:
            raise HTTPException(404, "Repair mission not found")
        if _text(_attr(mission, "status")) not in {"open", "in_progress"}:
            raise HTTPException(409, "Repair mission is no longer open")
        skill_id = _attr(attempt, "skill_id")
        skill = await self.skill_repo.get_by_id(_uuid(skill_id, "skill")) if skill_id else None
        skill_name = _text(_attr(skill, "name"))
        if not skill_name:
            raise HTTPException(409, "Canonical skill is unavailable for this retest")
        if self.retest_starter is None:
            from app.services import released_assessment
            starter = released_assessment.start
        else:
            starter = self.retest_starter
        view = await starter(self.session, uid, skill_name, repair_mission_id=_uuid(mission_id, "repair mission"))
        if not isinstance(view, dict):
            raise HTTPException(503, "Independent assessment did not return a valid session")
        return {
            "flow": "question_learning",
            "status": "independent_retest_ready",
            "independent": True,
            "fresh_question": True,
            "hints_allowed": False,
            "selection_source": "released_assessment",
            "assessment": _strip_private({
                key: view[key]
                for key in ("session_id", "completed", "question", "result", "repair_mission_id", "repair_resolution_verified", "check_kind")
                if key in view
            }),
        }

    async def next_recommendation(
        self,
        user_id: UUID | str,
        *,
        attempt_id: UUID | str | None = None,
        skill_id: str | None = None,
    ) -> dict[str, Any]:
        uid = _uuid(user_id, "user")
        current = None
        if attempt_id is not None:
            current = await self._owned_attempt(uid, _uuid(attempt_id, "attempt"))
            if not bool(_attr(current, "passed", False)):
                diagnosis = await self.diagnose(uid, _attr(current, "id"))
                repair = diagnosis.get("repair") or {}
                mission_id = _str_id(repair.get("mission_id"))
                if mission_id:
                    return {
                        "flow": "question_learning",
                        "status": "recommendation_ready",
                        "kind": "guided_repair",
                        "reason": "Repair the observed gap before another ordinary practice question.",
                        "mission_id": mission_id,
                        "endpoint": f"/api/v1/question-learning/attempts/{current.id}/repair",
                    }

        skill = None
        if skill_id:
            try:
                skill = await self.skill_repo.get_by_id(UUID(str(skill_id)))
            except (TypeError, ValueError, AttributeError):
                skill = await self.skill_repo.get_by_name(str(skill_id))
        elif current is not None and _attr(current, "skill_id"):
            raw_skill = _attr(current, "skill_id")
            try:
                skill = await self.skill_repo.get_by_id(_uuid(raw_skill, "skill"))
            except HTTPException:
                skill = await self.skill_repo.get_by_name(str(raw_skill))
        else:
            weak = await self.skill_state_repo.get_weak_skills(uid)
            if weak:
                weak = sorted(weak, key=lambda row: float(_attr(row, "score", 0) or 0))
                skill = await self.skill_repo.get_by_id(_uuid(_attr(weak[0], "skill_id"), "skill"))
        skill_name = _text(_attr(skill, "name"))
        if not skill_name:
            return {
                "flow": "question_learning",
                "status": "insufficient_evidence",
                "kind": "no_recommendation",
                "reason": "Choose or complete a canonical skill before the next question can be selected.",
            }

        if self.question_finder is None:
            from app.services.question_store import find
            finder = find
        else:
            finder = self.question_finder
        found = finder({"skill_id": skill_name}, session=self.session)
        candidates = await found if inspect.isawaitable(found) else found
        prior = await self.attempt_repo.get_by_user(uid, limit=500)
        seen = {_text(_attr(row, "question_id")) for row in prior}
        current_id = _text(_attr(current, "question_id")) if current is not None else None
        for candidate in candidates if isinstance(candidates, list) else []:
            projected = _safe_question(candidate)
            candidate_id = _text(projected.get("id")) if projected else None
            if not candidate_id or candidate_id in seen or candidate_id == current_id:
                continue
            return {
                "flow": "question_learning",
                "status": "recommendation_ready",
                "kind": "practice",
                "selection_source": "canonical_question_store",
                "skill_id": skill_name,
                "question": projected,
            }
        return {
            "flow": "question_learning",
            "status": "unavailable",
            "kind": "no_recommendation",
            "skill_id": skill_name,
            "reason": "No unused trusted question is currently available for this skill.",
        }


__all__ = ["QuestionLearningFlowService"]
