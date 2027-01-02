from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.routes import coding


@pytest.mark.asyncio
async def test_coding_start_does_not_issue_llm_authored_grading_cases():
    with pytest.raises(HTTPException) as error:
        await coding.start_coding_challenge(
            coding.StartCodingChallenge(topic="arrays"),
            user={"id": str(uuid4())}, session=object(),
        )
    assert error.value.status_code == 503


@pytest.mark.asyncio
async def test_legacy_generated_attempt_cannot_be_scored_or_rewarded(monkeypatch):
    user_id, submission_id = uuid4(), uuid4()
    submission = SimpleNamespace(
        id=submission_id, user_id=user_id, language="python", status="in_progress",
        execution_result={"challenge": {"title": "unreviewed", "test_cases": [
            {"input": "x", "expected_output": "y"}
        ]}},
    )

    class AssessmentService:
        def __init__(self, session):
            pass

        async def get_coding_submission(self, requested_id, *, lock=False):
            return submission

    async def forbidden(*args, **kwargs):
        raise AssertionError("unreleased challenge reached execution")

    monkeypatch.setattr(coding, "PostgresAssessmentService", AssessmentService)
    monkeypatch.setattr(coding.code_engine, "execute_against_test_cases", forbidden)
    monkeypatch.setattr(coding, "pg_record_practice", forbidden)

    with pytest.raises(HTTPException) as error:
        await coding.submit_coding_answer(
            coding.SubmitCodingAnswer(challenge_id=str(submission_id), code="print('y')"),
            user={"id": str(user_id)}, session=object(),
        )
    assert error.value.status_code == 503
