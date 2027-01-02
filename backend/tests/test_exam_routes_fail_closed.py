import pytest
from fastapi import HTTPException

from app.routes.exam import (
    AnswerReq,
    StartReq,
    answer,
    complete,
    diagnose,
    history,
    reassess,
    repair,
    report,
    start,
)


@pytest.mark.asyncio
async def test_legacy_exam_and_diagnostic_routes_fail_closed_without_fabricated_results():
    user = {"id": "user-1"}
    calls = [
        start(StartReq(topic="loops"), user),
        answer(AnswerReq(attempt_id="attempt-1", question_id="q1", answer="A"), user),
        complete("attempt-1", user),
        report("attempt-1", user),
        history(user),
        repair("loops", 5, user),
        reassess("loops", 5, user),
        diagnose("attempt-1", user),
    ]
    for call in calls:
        with pytest.raises(HTTPException) as error:
            await call
        assert error.value.status_code == 503
