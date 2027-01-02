import pytest
from fastapi import HTTPException

from app.routes.mock_interview import (
    AnswerSubmit,
    StartInterviewRequest,
    get_interview_result,
    get_sample_questions,
    start_mock_interview,
    submit_interview_answer,
)


@pytest.mark.asyncio
async def test_legacy_mock_interview_paths_fail_closed():
    user = {"id": "user-1"}
    calls = [
        start_mock_interview(StartInterviewRequest(), user),
        submit_interview_answer(
            "attempt-1",
            AnswerSubmit(interview_id="attempt-1", question="q", answer="a"),
            user,
        ),
        get_interview_result("attempt-1", user),
        get_sample_questions("sde", "technical", "easy", user),
    ]
    for call in calls:
        with pytest.raises(HTTPException) as error:
            await call
        assert error.value.status_code == 503
