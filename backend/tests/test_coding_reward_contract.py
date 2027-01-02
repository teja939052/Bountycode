"""Coding route must pass one bounded score and one retry-safe reward key."""
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.routes import coding


@pytest.mark.asyncio
@pytest.mark.parametrize("percent,expected_reward_score", [(100, 10.0), (50, 5.0), (0, 0.0)])
async def test_coding_submission_normalizes_percentage_before_canonical_reward(
    monkeypatch, percent, expected_reward_score,
):
    user_id = uuid4()
    submission_id = uuid4()
    submission = SimpleNamespace(
        id=submission_id, user_id=user_id, language="python",
        execution_result={"challenge": {"test_cases": [{"input": "1", "expected": "2"}]}},
    )
    calls = {"reward": [], "lock": []}

    class AssessmentService:
        def __init__(self, session):
            pass

        async def get_coding_submission(self, requested_id, *, lock=False):
            calls["lock"].append((requested_id, lock))
            return submission

        async def update_submission_result(self, *args):
            calls["updated"] = args

        async def store_execution_results(self, *args):
            calls["stored"] = args

    class Engine:
        async def execute_against_test_cases(self, *args, **kwargs):
            return {"success": True, "total_count": 1, "score": percent,
                    "passed_count": int(percent == 100), "test_case_results": []}

    async def record_practice(session, uid, activity, score, metadata=None, role="sde", idempotency_key=None):
        calls["reward"].append((uid, activity, score, idempotency_key))
        return {"xp_gained": 7}

    monkeypatch.setattr(coding, "PostgresAssessmentService", AssessmentService)
    monkeypatch.setattr(coding, "code_engine", Engine())
    monkeypatch.setattr(coding, "pg_record_practice", record_practice)
    monkeypatch.setattr(coding.question_store, "_questions", [])

    result = await coding.submit_coding_answer(
        coding.SubmitCodingAnswer(challenge_id=str(submission_id), code="print(2)"),
        user={"id": str(user_id), "role": "sde"}, session=object(),
    )

    assert result["score"] == percent
    assert calls["lock"] == [(submission_id, True)]
    assert calls["reward"] == [(
        str(user_id), "coding", expected_reward_score, f"coding-submission:{submission_id}",
    )]


@pytest.mark.asyncio
@pytest.mark.parametrize("score", [True, -1, 100.1, float("nan"), "100"])
async def test_coding_route_rejects_invalid_grader_score_before_reward(monkeypatch, score):
    user_id = uuid4()
    submission_id = uuid4()
    submission = SimpleNamespace(
        id=submission_id, user_id=user_id, language="python",
        execution_result={"challenge": {"test_cases": [{"input": "1", "expected": "2"}]}},
    )
    rewards = []

    class AssessmentService:
        def __init__(self, session):
            pass

        async def get_coding_submission(self, requested_id, *, lock=False):
            return submission

    class Engine:
        async def execute_against_test_cases(self, *args, **kwargs):
            return {"success": True, "total_count": 1, "score": score}

    async def record_practice(*args, **kwargs):
        rewards.append((args, kwargs))
        return {"xp_gained": 1}

    monkeypatch.setattr(coding, "PostgresAssessmentService", AssessmentService)
    monkeypatch.setattr(coding, "code_engine", Engine())
    monkeypatch.setattr(coding, "pg_record_practice", record_practice)

    with pytest.raises(HTTPException) as error:
        await coding.submit_coding_answer(
            coding.SubmitCodingAnswer(challenge_id=str(submission_id), code="print(2)"),
            user={"id": str(user_id)}, session=object(),
        )
    assert error.value.status_code == 503
    assert rewards == []
