"""Database-backed learner cycle contract.

This is intentionally an integration test: every assertion reads the
PostgreSQL rows written by ``PostgresLearningService``.  It does not replace
the release authority with a fake store; the tiny question resolver is only a
test-owned, reviewed-release fixture so the test can exercise the persistence
fan-out without depending on production content rows.

Run with an isolated local database only::

    $env:BOUNTYCODE_TEST_DATABASE_URL =
        "postgresql+asyncpg://postgres:postgres@127.0.0.1:5432/bountycode_test"
    python -m pytest tests/test_learning_cycle_postgres.py -q
"""

from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.models.learning import (
    LearningAttempt,
    LearnerSkillState,
    QuestionEncounter,
    RepairMission,
    ReviewCard,
    Skill,
    LearningEvidence,
)
from app.services.postgres_learning import PostgresLearningService
from tests.pg_release_fixture import canonical_release_pg


@pytest.mark.integration
@pytest.mark.asyncio
async def test_failure_retest_mastery_and_revision_are_persisted(canonical_release_pg, monkeypatch):
    """A failed independent check opens repair; a new independent retest
    updates mastery and schedules revision, all in PostgreSQL.
    """
    factory, user_id = canonical_release_pg
    assessment_session_id = uuid4()

    async with factory.begin() as session:
        skill = Skill(
            name="dsa.arrays.pg_release_fixture",
            topic="dsa",
            sub_topic="arrays",
            difficulty="easy",
            prerequisites=[],
            content_version="fixture-v1",
            is_active=True,
        )
        session.add(skill)
        await session.flush()

        first = QuestionEncounter(
            user_id=user_id,
            assessment_session_id=assessment_session_id,
            question_id="pg-cycle-fail",
        )
        second = QuestionEncounter(
            user_id=user_id,
            assessment_session_id=assessment_session_id,
            question_id="pg-cycle-retest",
        )
        session.add_all([first, second])
        await session.flush()

        async def reviewed_release(question_id, **_kwargs):
            return {
                "id": question_id,
                "version": "fixture-v1",
                "skill_id": skill.name,
                "difficulty": "easy",
            }

        monkeypatch.setattr(
            "app.services.question_store.get_grading_question", reviewed_release
        )

        service = PostgresLearningService(session)
        failed = await service.record_activity(
            user_id=user_id,
            activity_type="assessment",
            score=2,
            assessment_session_id=assessment_session_id,
            encounter_id=first.id,
            award_reward=False,
            activity_data={
                "skill_id": skill.name,
                "question_id": first.question_id,
                "content_version": "fixture-v1",
                "grading_version": "fixture-v1",
                "server_graded": True,
                "submitted_answer": "wrong",
                "source": "released_assessment",
                "idempotency_key": "pg-cycle-fail-v1",
                "hints_used": 0,
                "attempt_number": 1,
            },
        )
        assert failed["passed"] is False
        assert failed["repair_id"] is not None
        assert failed["repair_plan"]["next_action"] == "guided_repair"
        assert failed["repair_plan"]["primary_diagnosis"] == "CONCEPT_GAP"
        assert failed["repair_plan"]["observed_failure"] == {
            "score": 2.0,
            "time_spent_seconds": 0,
            "hints_used": 0,
        }
        assert failed["repair_plan"]["retest"] == {
            "required": True,
            "evidence_type": "independent",
            "fresh_question": True,
            "hints_allowed": False,
        }

        mission = (
            await session.execute(
                select(RepairMission).where(
                    RepairMission.id == failed["repair_id"],
                    RepairMission.user_id == user_id,
                )
            )
        ).scalar_one()
        assert mission.status == "open"
        assert mission.description == failed["repair_plan"]["summary"]

        failed_evidence = (
            await session.execute(
                select(LearningEvidence).where(
                    LearningEvidence.user_id == user_id,
                    LearningEvidence.attempt_id == UUID(failed["event_id"]),
                )
            )
        ).scalar_one()
        assert failed_evidence.evidence_type == "independent"
        assert failed_evidence.evidence_data["repair_plan"] == failed["repair_plan"]

        passed = await service.record_activity(
            user_id=user_id,
            activity_type="assessment",
            score=10,
            assessment_session_id=assessment_session_id,
            encounter_id=second.id,
            award_reward=False,
            activity_data={
                "skill_id": skill.name,
                "question_id": second.question_id,
                "content_version": "fixture-v1",
                "grading_version": "fixture-v1",
                "server_graded": True,
                "submitted_answer": "correct",
                "source": "released_assessment",
                "repair_mission_id": str(failed["repair_id"]),
                "idempotency_key": "pg-cycle-retest-v1",
                "hints_used": 0,
                "attempt_number": 1,
            },
        )
        assert passed["passed"] is True
        assert passed["bkt_updated"] is True
        assert passed["repair_resolved"] is True

        mission = (
            await session.execute(
                select(RepairMission).where(
                    RepairMission.id == failed["repair_id"],
                    RepairMission.user_id == user_id,
                )
            )
        ).scalar_one()
        assert mission.status == "completed"
        assert mission.completed_at is not None

        attempts = (
            await session.execute(
                select(LearningAttempt)
                .where(LearningAttempt.user_id == user_id)
                .order_by(LearningAttempt.created_at)
            )
        ).scalars().all()
        assert [attempt.passed for attempt in attempts] == [False, True]
        assert all(attempt.evidence_type == "independent" for attempt in attempts)
        assert all(
            (attempt.attempt_metadata or {}).get("server_graded") is True
            for attempt in attempts
        )
        assert attempts[1].attempt_metadata["repair_mission_id"] == str(failed["repair_id"])
        assert (await session.execute(select(LearningEvidence).where(
            LearningEvidence.user_id == user_id,
            LearningEvidence.attempt_id == attempts[1].id,
        ))).scalar_one().evidence_data["repair_id"] == str(failed["repair_id"])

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

        card = (
            await session.execute(
                select(ReviewCard).where(
                    ReviewCard.user_id == user_id,
                    ReviewCard.problem_id == str(skill.id),
                )
            )
        ).scalar_one()
        assert card.next_review is not None
        assert card.repetitions >= 0
