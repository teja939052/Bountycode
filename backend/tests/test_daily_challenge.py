from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.routes import daily_challenge, daily_problem


@pytest.mark.asyncio
async def test_legacy_daily_challenge_get_projects_canonical_public_problem(monkeypatch):
    public_problem = {
        "id": "released-1",
        "question_title": "Released problem",
        "visible_test_cases": [{"input": "1", "expected": "2"}],
        "hidden_test_count": 3,
    }
    calls = []

    async def get_today_problem(*, user, session):
        calls.append((user, session))
        return {"date": "2027-01-02", "problem": public_problem, "already_completed": False}

    monkeypatch.setattr(daily_problem, "get_today_problem", get_today_problem)
    user, session = {"id": str(uuid4())}, object()
    result = await daily_challenge.get_daily_challenge(user=user, session=session)

    assert calls == [(user, session)]
    assert result["problem"] == public_problem
    assert result["mission_problems"] == [{**public_problem, "domain": "coding"}]
    assert result["status"] == "new"


@pytest.mark.asyncio
@pytest.mark.parametrize("all_passed, expected_status, expected_dcu_count", [
    (True, "completed", 1),
    (False, "attempted", 0),
])
async def test_legacy_submit_uses_canonical_grader_and_only_records_full_pass(
    monkeypatch, all_passed, expected_status, expected_dcu_count
):
    user_id = str(uuid4())
    submit_calls = []
    dcu_rows = []

    async def submit_daily_problem(**kwargs):
        submit_calls.append(kwargs)
        return {"all_passed": all_passed, "passed_count": 2 if all_passed else 1,
                "total_cases": 2, "xp_gained": 9}

    class DcuRepository:
        def __init__(self, session):
            pass

        async def create(self, row):
            dcu_rows.append(row)

    monkeypatch.setattr(daily_problem, "submit_daily_problem", submit_daily_problem)
    monkeypatch.setattr(daily_challenge, "DailyChallengeUserRepository", DcuRepository)
    payload = daily_challenge.DailyChallengeSubmission(
        problem_id="released-1", code="print(2)", language="python"
    )
    result = await daily_challenge.submit_daily_challenge(
        payload=payload, user={"id": user_id}, session=object()
    )

    assert len(submit_calls) == 1
    assert submit_calls[0]["problem_id"] == "released-1"
    assert result["status"] == expected_status
    assert result["score"] == (100 if all_passed else 50)
    assert len(dcu_rows) == expected_dcu_count
    if dcu_rows:
        assert dcu_rows[0]["user_id"].hex == user_id.replace("-", "")
        assert dcu_rows[0]["score"] == 100


@pytest.mark.asyncio
async def test_legacy_submit_rejects_missing_solution_fields():
    with pytest.raises(HTTPException) as error:
        await daily_challenge.submit_daily_challenge(
            payload=None, user={"id": str(uuid4())}, session=object()
        )
    assert error.value.status_code == 422
