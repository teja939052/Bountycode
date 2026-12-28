"""Focused contract tests for the released coding -> learning evidence bridge."""

from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest

from app.models.learning import QuestionEncounter
from app.services import coding_submission as module
from app.services.coding_submission import CodingSubmissionService


class FakeSession:
    def __init__(self, encounter_id):
        self.added = []
        self.encounter_id = encounter_id

    def add(self, row):
        self.added.append(row)

    async def flush(self):
        for row in self.added:
            if isinstance(row, QuestionEncounter) and row.id is None:
                row.id = self.encounter_id


class FakeAssessments:
    def __init__(self, submission):
        self.submission = submission
        self.updated = None

    async def create_coding_submission(self, **_kwargs):
        return self.submission, False

    async def update_submission_result(self, submission_id, status, result, score):
        self.updated = (submission_id, status, result, score)
        self.submission.status = status
        self.submission.execution_result = result
        self.submission.score = score
        return self.submission

    async def store_execution_results(self, _submission_id, _results):
        return []


def _question(*, source="trusted_bank"):
    return {
        "id": "q-code-1",
        "version": "v3",
        "format": "code",
        "skill_id": "python.arrays",
        "language": "python",
        "source": source,
        "visible_test_cases": [{"input": "", "expected": "1"}],
        "hidden_test_cases": [{"input": "hidden", "expected": "1"}],
    }


def _judge(*, solved):
    return {
        "success": True,
        "execution_state": "completed",
        "grading_valid": True,
        "all_passed": solved,
        "passed_count": 2 if solved else 0,
        "total_count": 2,
        "score": 100 if solved else 0,
        "summary": "2/2 test cases passed" if solved else "0/2 test cases passed",
        "results": [{
            "test_case_index": 1,
            "is_hidden": False,
            "passed": solved,
            "input": "",
            "expected": "1",
            "actual": "1" if solved else "0",
            "execution_time": 2,
        }, {
            "test_case_index": 2,
            "is_hidden": True,
            "passed": solved,
            "input": "hidden",
            "expected": "1",
            "actual": "1" if solved else "0",
            "execution_time": 2,
        }],
    }


@pytest.mark.asyncio
async def test_server_graded_coding_submission_records_mastery_evidence(monkeypatch):
    user_id = uuid4()
    submission = SimpleNamespace(
        id=uuid4(), status="pending", execution_result={}, score=None, code=""
    )
    session = FakeSession(uuid4())
    service = CodingSubmissionService(session)
    service.assessments = FakeAssessments(submission)
    service.engine = SimpleNamespace(execute_against_test_cases=AsyncMock(return_value=_judge(solved=True)))
    writer = AsyncMock(return_value={
        "event_id": "learning-event-1",
        "mastery_after": "level_2",
        "repair_id": None,
        "xp_awarded": 12,
    })
    monkeypatch.setattr(module, "get_grading_question", AsyncMock(return_value=_question()))
    monkeypatch.setattr(module, "PostgresLearningService", lambda _session: SimpleNamespace(record_activity=writer))

    result = await service.submit(
        user_id=str(user_id),
        question_id="q-code-1",
        code="print(1)",
        language="python",
    )

    writer.assert_awaited_once()
    kwargs = writer.call_args.kwargs
    assert kwargs["user_id"] == user_id
    assert kwargs["score"] == 10
    assert kwargs["activity_data"]["server_graded"] is True
    assert kwargs["activity_data"]["_bound_encounter"] is True
    assert kwargs["activity_data"]["question_id"] == "q-code-1"
    assert kwargs["activity_data"]["idempotency_key"] == f"coding-submission:{submission.id}"
    assert isinstance(kwargs["encounter_id"], UUID)
    assert isinstance(kwargs["assessment_session_id"], UUID)
    assert kwargs["award_reward"] is True
    assert result["learning"] == {
        "event_id": "learning-event-1",
        "repair_id": None,
        "mastery_after": "level_2",
        "deduplicated": False,
    }
    assert result["xp_gained"] == 12


@pytest.mark.asyncio
async def test_failed_server_graded_submission_requests_repair_evidence(monkeypatch):
    submission = SimpleNamespace(
        id=uuid4(), status="pending", execution_result={}, score=None, code=""
    )
    session = FakeSession(uuid4())
    service = CodingSubmissionService(session)
    service.assessments = FakeAssessments(submission)
    service.engine = SimpleNamespace(execute_against_test_cases=AsyncMock(return_value=_judge(solved=False)))
    writer = AsyncMock(return_value={
        "event_id": "learning-event-2",
        "mastery_after": "level_1",
        "repair_id": "repair-1",
        "xp_awarded": 0,
    })
    monkeypatch.setattr(module, "get_grading_question", AsyncMock(return_value=_question()))
    monkeypatch.setattr(module, "PostgresLearningService", lambda _session: SimpleNamespace(record_activity=writer))

    result = await service.submit(
        user_id=str(uuid4()),
        question_id="q-code-1",
        code="print(0)",
        language="python",
        idempotency_key="client-attempt-1",
    )

    kwargs = writer.call_args.kwargs
    assert kwargs["score"] == 0
    assert kwargs["award_reward"] is False
    assert kwargs["activity_data"]["_bound_encounter"] is True
    assert kwargs["activity_data"]["idempotency_key"] == "client-attempt-1"
    assert result["status"] == "wrong_answer"
    assert result["learning"]["repair_id"] == "repair-1"
