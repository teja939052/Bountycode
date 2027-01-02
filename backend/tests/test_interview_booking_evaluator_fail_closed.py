import pytest
from fastapi import HTTPException

from app.routes.interview_booking import SubmitAnswersRequest, start_booking, submit_booking_answers


@pytest.mark.asyncio
async def test_booking_start_does_not_issue_placeholder_questions():
    with pytest.raises(HTTPException) as error:
        await start_booking("booking-1", {"id": "user-1"}, object())
    assert error.value.status_code == 503


@pytest.mark.asyncio
async def test_booking_submit_does_not_fabricate_score_or_reward():
    with pytest.raises(HTTPException) as error:
        await submit_booking_answers(
            "booking-1",
            SubmitAnswersRequest(answers=[{"question_id": "q1", "answer_text": "answer"}]),
            {"id": "user-1"},
            object(),
        )
    assert error.value.status_code == 503
