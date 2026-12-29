"""Real PostgreSQL lifecycle for the question-to-mastery adapter.

The fixture creates a disposable schema inside the explicitly configured local
``bountycode_test`` database.  Question content is a small reviewed fixture
resolved through the normal release boundary; it is never written to
PostgreSQL.  Every assertion below reads server-owned state from PostgreSQL.
"""

from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.models.assessments import CodingSubmission
from app.models.learning import (
    LearningAttempt,
    LearningEvidence,
    LearningSession,
    LearnerSkillState,
    QuestionEncounter,
    RepairMission,
    Skill,
)
from app.services import released_assessment
from app.services.question_learning_flow import (
    QuestionLearningFlowService,
    _learning_idempotency_key,
    _validated_case_outcomes,
)
from tests.pg_release_fixture import release_pg


def test_compiler_aggregate_is_derived_from_complete_case_outcomes():
    assert _validated_case_outcomes(
        {
            "passed_count": 1,
            "total_count": 2,
            "all_passed": False,
            "results": [{"passed": True}, {"passed": False}],
        }
    ) == (1, 2, False)

    with pytest.raises(HTTPException) as error:
        _validated_case_outcomes(
            {
                "passed_count": 0,
                "total_count": 1,
                "all_passed": False,
                "results": [],
            }
        )
    assert error.value.status_code == 503


def test_learning_idempotency_is_scoped_to_server_submission_identity():
    first = uuid4()
    second = uuid4()
    assert _learning_idempotency_key(first) != _learning_idempotency_key(second)
    assert _learning_idempotency_key(first) == _learning_idempotency_key(first)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_question_learning_adapter_real_postgres_lifecycle(release_pg, monkeypatch):
    """Persist compiler evidence, diagnose, repair, retest, and select next."""

    factory, user_id = release_pg
    initial_id = "pg-flow-initial"
    retest_id = "pg-flow-retest"
    next_id = "pg-flow-next"

    async with factory.begin() as session:
        skill = Skill(
            name="dsa.arrays",
            topic="dsa",
            sub_topic="arrays",
            difficulty="easy",
            prerequisites=[],
            content_version="fixture-v1",
            is_active=True,
        )
        session.add(skill)
        await session.flush()

        releases = {
            initial_id: {
                "id": initial_id,
                "version": "fixture-v1",
                "skill_id": skill.name,
                "type": "coding",
                "format": "code",
                "difficulty": "easy",
                "trust_status": "TRUSTED",
                "source": "reviewed_fixture",
                "pattern": "dsa.bubble_sort",
                "examples": [{"input": {"array": [3, 1, 2]}}],
                "hidden_test_cases": [{"input": "private", "expected": "private"}],
                "answer": "private solution",
            },
            retest_id: {
                "id": retest_id,
                "version": "fixture-v1",
                "skill_id": skill.name,
                "format": "single",
                "assessment_only": True,
                "difficulty": "easy",
                "trust_status": "TRUSTED",
                "question": "Which traversal visits an array from left to right?",
                "options": ["Sequential scan", "Random access only"],
                "correct_index": 0,
            },
        }

        async def reviewed_release(question_id, **_kwargs):
            return releases.get(question_id)

        async def reserved_items(_session, skill_id=None):
            if skill_id is None or skill_id == skill.name:
                return [releases[retest_id]]
            return []

        monkeypatch.setattr(
            "app.services.question_store.get_grading_question", reviewed_release
        )
        monkeypatch.setattr(released_assessment, "get_grading_question", reviewed_release)
        monkeypatch.setattr(released_assessment, "reserved_assessment_items", reserved_items)

        submission = CodingSubmission(
            user_id=user_id,
            question_id=initial_id,
            code="return [3, 1, 2]",
            language="python",
            status="wrong_answer",
            idempotency_key="client-key-reused-by-another-submission",
            execution_result={
                "execution_state": "completed",
                "grading_valid": True,
                "passed_count": 1,
                "total_count": 2,
                "all_passed": False,
                "results": [{"passed": True}, {"passed": False}],
            },
        )
        session.add(submission)
        await session.flush()
        submission_id = submission.id

        service = QuestionLearningFlowService(
            session,
            question_finder=lambda _query, **_kwargs: _fresh_question(next_id),
        )

        persisted = await service.persist_submission(user_id, submission_id)
        assert persisted["status"] == "persisted"
        assert persisted["persisted"] is True
        assert persisted["attempt"]["passed"] is False
        assert persisted["evidence"][0]["passed"] is False
        assert "private solution" not in str(persisted)
        attempt_id = UUID(persisted["attempt"]["attempt_id"])

        # The learning event is bound to the server-owned submission UUID, not
        # to the reusable client request key.
        attempt = (
            await session.execute(
                select(LearningAttempt).where(LearningAttempt.id == attempt_id)
            )
        ).scalar_one()
        assert attempt.idempotency_key == f"question-learning:submission:{submission_id}"
        assert attempt.evidence_type == "independent"
        assert attempt.attempt_metadata["server_graded"] is True

        diagnosis = await service.diagnose(user_id, attempt_id)
        assert diagnosis["status"] == "repair_pending"
        assert diagnosis["diagnosis"]["status"] == "observed"
        mission_id = UUID(diagnosis["repair"]["mission_id"])
        assert diagnosis["retest"]["fresh_question"] is True
        assert "private solution" not in str(diagnosis)

        repair = await service.guided_repair(user_id, attempt_id)
        assert repair["status"] == "guided_repair_ready"
        assert repair["mission"]["mission_id"] == str(mission_id)

        mission = (
            await session.execute(
                select(RepairMission).where(
                    RepairMission.id == mission_id,
                    RepairMission.user_id == user_id,
                )
            )
        ).scalar_one()
        assert mission.status == "open"

        retest = await service.start_independent_retest(user_id, attempt_id)
        assert retest["status"] == "independent_retest_ready"
        assert retest["independent"] is True
        assert retest["fresh_question"] is True
        assert retest["hints_allowed"] is False
        retest_session_id = UUID(retest["assessment"]["session_id"])
        assert retest["assessment"]["question"]["id"] == retest_id
        assert "correct_index" not in str(retest)

        # Complete the independent retest through the canonical released
        # assessment writer, not by mutating mastery in the adapter.
        retest_result = await released_assessment.answer(
            session,
            user_id,
            retest_session_id,
            uuid4(),
            "0",
            "fixture-v1",
        )
        assert retest_result["completed"] is True
        assert retest_result["result"]["correct"] is True
        assert retest_result["result"]["repair_resolution_verified"] is True

        mission = (
            await session.execute(
                select(RepairMission).where(RepairMission.id == mission_id)
            )
        ).scalar_one()
        assert mission.status == "completed"

        state = (
            await session.execute(
                select(LearnerSkillState).where(
                    LearnerSkillState.user_id == user_id,
                    LearnerSkillState.skill_id == skill.id,
                )
            )
        ).scalar_one()
        assert state.total_attempts == 2
        assert state.score > 0

        recommendation = await service.next_recommendation(
            user_id, skill_id=skill.name
        )
        assert recommendation["kind"] == "practice"
        assert recommendation["question"]["id"] == next_id
        assert "answer" not in recommendation["question"]

        persisted_attempts = (
            await session.execute(
                select(LearningAttempt).where(LearningAttempt.user_id == user_id)
            )
        ).scalars().all()
        assert len(persisted_attempts) == 2
        assert {row.question_id for row in persisted_attempts} == {initial_id, retest_id}

        evidence = (
            await session.execute(
                select(LearningEvidence).where(LearningEvidence.user_id == user_id)
            )
        ).scalars().all()
        assert len(evidence) == 2
        assert {row.evidence_type for row in evidence} == {"independent"}

        encounters = (
            await session.execute(
                select(QuestionEncounter).where(QuestionEncounter.user_id == user_id)
            )
        ).scalars().all()
        assert {row.question_id for row in encounters} == {initial_id, retest_id}

        sessions = (
            await session.execute(
                select(LearningSession).where(LearningSession.user_id == user_id)
            )
        ).scalars().all()
        assert len(sessions) == 1
        assert sessions[0].completed is True


@pytest.mark.integration
@pytest.mark.asyncio
async def test_empty_compiler_case_results_are_rejected_without_learning_write(
    release_pg, monkeypatch
):
    """Reported counters cannot replace missing individual case evidence."""

    factory, user_id = release_pg
    async with factory.begin() as session:
        skill = Skill(
            name="dsa.arrays.contract",
            topic="dsa",
            sub_topic="arrays",
            difficulty="easy",
            prerequisites=[],
            content_version="fixture-v1",
            is_active=True,
        )
        session.add(skill)
        await session.flush()
        question_id = "pg-flow-empty-results"

        async def reviewed_release(_question_id, **_kwargs):
            return {
                "id": question_id,
                "version": "fixture-v1",
                "skill_id": skill.name,
                "trust_status": "TRUSTED",
            }

        monkeypatch.setattr(
            "app.services.question_store.get_grading_question", reviewed_release
        )
        submission = CodingSubmission(
            user_id=user_id,
            question_id=question_id,
            code="pass",
            language="python",
            status="wrong_answer",
            execution_result={
                "execution_state": "completed",
                "grading_valid": True,
                "passed_count": 0,
                "total_count": 1,
                "all_passed": False,
                "results": [],
            },
        )
        session.add(submission)
        await session.flush()

        with pytest.raises(HTTPException) as error:
            await QuestionLearningFlowService(session).persist_submission(
                user_id, submission.id
            )
        assert error.value.status_code == 503
        assert "invalid grading contract" in str(error.value.detail)

        count = (
            await session.execute(
                select(LearningAttempt).where(LearningAttempt.user_id == user_id)
            )
        ).scalars().all()
        assert count == []


def _fresh_question(question_id):
    return [
        {
            "id": question_id,
            "version": "fixture-v1",
            "type": "coding",
            "format": "code",
            "question": "Sort the visible values.",
            "title": "Fresh arrays practice",
            "topic": "arrays",
            "difficulty": "easy",
            "skill_id": "dsa.arrays",
            "trust_status": "TRUSTED",
            "serving_status": "released",
        }
    ]

