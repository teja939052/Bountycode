"""Real PostgreSQL contract for released coding -> learning persistence."""

from types import SimpleNamespace
from uuid import UUID

import pytest
from sqlalchemy import select

from app.models.assessments import CodingSubmission
from app.models.learning import LearningAttempt, LearningEvidence, RepairMission, Skill
from app.services.coding_submission import CodingSubmissionService
from tests.pg_release_fixture import release_pg


@pytest.mark.integration
@pytest.mark.asyncio
async def test_failed_released_coding_submission_persists_learning_repair(
    release_pg, monkeypatch
):
    factory, user_id = release_pg

    async with factory.begin() as session:
        skill = Skill(
            name="python.arrays",
            topic="python",
            sub_topic="arrays",
            difficulty="easy",
            prerequisites=[],
            content_version="fixture-v1",
            is_active=True,
        )
        session.add(skill)
        await session.flush()

        question = {
            "id": "pg-coding-learning-1",
            "format": "code",
            "version": "fixture-v1",
            "skill_id": skill.name,
            "language": "python",
            "source": "trusted_fixture",
            "visible_test_cases": [{"input": "1", "expected": "2"}],
            "hidden_test_cases": [{"input": "2", "expected": "3"}],
        }

        async def reviewed_release(*_args, **_kwargs):
            return question

        monkeypatch.setattr(
            "app.services.coding_submission.get_grading_question", reviewed_release
        )
        monkeypatch.setattr(
            "app.services.question_store.get_grading_question", reviewed_release
        )

        service = CodingSubmissionService(session)
        service.engine = SimpleNamespace(
            execute_against_test_cases=_failed_judge
        )
        result = await service.submit(
            user_id=str(user_id),
            question_id=question["id"],
            code="print(0)",
            language="python",
            idempotency_key="pg-coding-learning-fail-v1",
        )

        assert result["status"] == "wrong_answer"
        assert result["solved"] is False
        assert result["learning"]["repair_id"] is not None

        submission = (
            await session.execute(
                select(CodingSubmission).where(
                    CodingSubmission.id == UUID(result["submission_id"])
                )
            )
        ).scalar_one()
        assert submission.status == "wrong_answer"
        assert submission.execution_result["all_passed"] is False

        attempt = (
            await session.execute(
                select(LearningAttempt).where(
                    LearningAttempt.user_id == user_id,
                    LearningAttempt.question_id == question["id"],
                )
            )
        ).scalar_one()
        assert attempt.evidence_type == "independent"
        assert attempt.attempt_metadata["server_graded"] is True

        evidence = (
            await session.execute(
                select(LearningEvidence).where(
                    LearningEvidence.attempt_id == attempt.id
                )
            )
        ).scalar_one()
        assert evidence.evidence_data["repair_id"] == result["learning"]["repair_id"]

        mission = (
            await session.execute(
                select(RepairMission).where(
                    RepairMission.id == UUID(result["learning"]["repair_id"]),
                    RepairMission.user_id == user_id,
                )
            )
        ).scalar_one()
        assert mission.status == "open"


async def _failed_judge(*, source_code, language, test_cases, function_name):
    assert source_code == "print(0)"
    assert language == "python"
    assert function_name == ""
    return {
        "success": True,
        "all_passed": False,
        "passed_count": 0,
        "total_count": len(test_cases),
        "score": 0,
        "summary": "0/2 test cases passed",
        "results": [
            {
                # Compiler evidence is one-based at the judge boundary.
                "test_case_index": 1,
                "is_hidden": False,
                "passed": False,
                "input": "1",
                "expected": "2",
                "actual": "0",
                "execution_time": 1,
            },
            {
                "test_case_index": 2,
                "is_hidden": True,
                "passed": False,
                "input": "2",
                "expected": "3",
                "actual": "0",
                "execution_time": 1,
            },
        ],
    }
