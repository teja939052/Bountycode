import pytest
from fastapi import HTTPException

from app.routes.system_design_tests import TestResult, evaluate_design


@pytest.mark.asyncio
async def test_unbound_system_design_answer_cannot_create_a_score_or_practice_evidence():
    with pytest.raises(HTTPException) as error:
        await evaluate_design(
            TestResult(question_id="unverified-id", answer="My design", time_taken=120),
            {"id": "user-1"},
        )
    assert error.value.status_code == 503
