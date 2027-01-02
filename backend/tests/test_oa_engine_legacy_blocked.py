"""The duplicate in-memory OA router must not issue unverified assessment evidence."""
import pytest
from fastapi import HTTPException

from app.routes import oa_engine


@pytest.mark.asyncio
async def test_legacy_start_and_submission_fail_closed():
    user = {"id": "fixture-user"}
    request = oa_engine.StartOARequest(company="tcs")

    with pytest.raises(HTTPException) as start_error:
        await oa_engine.start_oa_test(request, user=user)
    assert start_error.value.status_code == 503

    with pytest.raises(HTTPException) as submit_error:
        await oa_engine.submit_oa_answer(
            "fixture-session",
            oa_engine.SubmitOAAnswer(question_id="q1", answer="def solve(): pass"),
            user=user,
        )
    assert submit_error.value.status_code == 503


@pytest.mark.asyncio
async def test_legacy_question_and_completion_fail_closed():
    user = {"id": "fixture-user"}

    with pytest.raises(HTTPException) as question_error:
        await oa_engine.get_oa_question_by_category("tcs", "Arrays", user=user)
    assert question_error.value.status_code == 503

    with pytest.raises(HTTPException) as completion_error:
        await oa_engine.complete_oa_test("fixture-session", user=user)
    assert completion_error.value.status_code == 503
