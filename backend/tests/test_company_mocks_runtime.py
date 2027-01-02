"""Company mock route contracts for the PostgreSQL assessment owner."""
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.routes import company_mocks as route


def test_safe_question_projection_excludes_answer_keys_and_hidden_cases():
    public = route._safe_question_dict({
        "id": "q-1", "question": "Implement a function", "function_name": "solve",
        "answer": "private", "correct_answer": "private", "hidden_test_cases": [{"expected": 9}],
        "visible_test_cases": [{"input": "1", "expected": 1}],
    })

    assert public["id"] == "q-1"
    assert "answer" not in public
    assert "correct_answer" not in public
    assert "hidden_test_cases" not in public
    assert "visible_test_cases" not in public


@pytest.mark.asyncio
async def test_owned_mock_loader_requests_row_lock_when_mutating():
    attempt_id, user_id = uuid4(), uuid4()
    calls = []
    attempt = type("Attempt", (), {
        "id": attempt_id, "user_id": user_id, "attempt_metadata": {"status": "in_progress"},
    })()

    class Service:
        async def get_assessment_attempt(self, requested_id, *, lock=False):
            calls.append((requested_id, lock))
            return attempt

    loaded, metadata = await route._load_owned_mock_session(
        Service(), str(attempt_id), str(user_id), lock=True
    )
    assert loaded is attempt
    assert metadata == {"status": "in_progress"}
    assert calls == [(attempt_id, True)]


@pytest.mark.asyncio
async def test_owned_mock_loader_rejects_another_users_attempt():
    attempt_id = uuid4()
    attempt = type("Attempt", (), {
        "id": attempt_id, "user_id": uuid4(), "attempt_metadata": {},
    })()

    class Service:
        async def get_assessment_attempt(self, requested_id, *, lock=False):
            assert requested_id == attempt_id
            return attempt

    with pytest.raises(HTTPException) as error:
        await route._load_owned_mock_session(Service(), str(attempt_id), str(uuid4()))
    assert error.value.status_code == 403
