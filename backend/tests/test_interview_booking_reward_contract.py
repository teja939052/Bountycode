"""Interview booking completion is row-locked and grants through one ledger key."""
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.routes import interview_booking


@pytest.mark.asyncio
@pytest.mark.parametrize("feedback_score,expected", [(7, 7.0), (0, 0.0), (20, 5.0), (True, 5.0)])
async def test_booking_completion_bounds_formative_score_and_deduplicates_reward(
    monkeypatch, feedback_score, expected,
):
    user_id, booking_id = uuid4(), uuid4()
    booking = SimpleNamespace(
        id=booking_id, user_id=user_id, status="in_progress", notes='[{"id":"q1","question":"Explain"}]',
        role="SDE", company="general", interview_type="technical",
    )
    calls = {"lock": [], "reward": []}

    class BookingRepo:
        def __init__(self, session):
            pass

        async def get_by_id(self, requested_id, *, lock=False):
            calls["lock"].append((requested_id, lock))
            return booking

        async def update(self, requested_id, patch):
            calls["updated"] = patch

    async def evaluate_answer(*args, **kwargs):
        return {"score": feedback_score, "strengths": [], "improvements": []}

    async def record_practice(session, uid, activity, score, metadata, *, role, idempotency_key):
        calls["reward"].append((uid, activity, score, idempotency_key))
        return {"xp_gained": 8}

    monkeypatch.setattr(interview_booking, "InterviewBookingRepository", BookingRepo)
    monkeypatch.setattr(interview_booking, "evaluate_answer", evaluate_answer)
    monkeypatch.setattr(interview_booking, "pg_record_practice", record_practice)

    result = await interview_booking.submit_booking_answers(
        str(booking_id), interview_booking.SubmitAnswersRequest(answers=[
            {"question_id": "q1", "answer_text": "A considered answer", "time_taken_seconds": 30}
        ]),
        user={"id": str(user_id), "role": "sde"}, session=object(),
    )

    assert result["overall_score"] == expected
    assert calls["lock"] == [(booking_id, True)]
    assert calls["reward"] == [
        (str(user_id), "interview", expected, f"interview-booking:{booking_id}")
    ]
