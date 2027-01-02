"""Daily challenge uses released grading data without exposing hidden tests."""

from uuid import uuid4
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException

from app.routes import daily_problem


def test_stdio_case_contract_fails_closed_on_malformed_hidden_case():
    problem = {
        "visible_test_cases": [{"input": "1", "expected": "1"}],
        "hidden_test_cases": [{"input": 2, "expected": "2"}],
    }
    assert daily_problem._stdio_cases(problem, include_hidden=True) == ([], [])
    assert daily_problem._stdio_cases({}, include_hidden=True) == ([], [])


@pytest.mark.asyncio
async def test_picker_uses_only_released_topic_matched_coding_questions(monkeypatch):
    candidates = [
        {"id": "wrong-topic", "type": "coding", "topic": "Strings"},
        {"id": "array-1", "type": "coding", "topic": "Arrays & Hashing"},
    ]
    calls = {}

    async def find(query, *, session):
        calls["query"] = query
        calls["session"] = session
        return candidates

    async def grading_question(question_id, *, session):
        calls["question_id"] = question_id
        return {"id": question_id, "type": "coding",
                "visible_test_cases": [{"input": "1", "expected": "1"}]}

    monkeypatch.setattr(daily_problem, "question_store_find", find)
    monkeypatch.setattr(daily_problem, "get_grading_question", grading_question)
    session = object()
    result = await daily_problem._pick_problem(
        {"topic": "Arrays", "difficulty": "medium"}, "2027-01-02", session)
    assert result["id"] == "array-1"
    assert calls["query"] == {"type": "coding", "difficulty": "medium"}
    assert calls["question_id"] == "array-1" and calls["session"] is session


@pytest.mark.asyncio
async def test_picker_skips_released_items_without_grading_cases(monkeypatch):
    config = {"topic": "Arrays", "difficulty": "medium"}
    day = "2027-01-02"
    from hashlib import sha256
    offset = int(sha256(f"{day}:{config['topic']}:{config['difficulty']}".encode()).hexdigest(), 16) % 2
    ordered_ids = ["no-cases", "with-cases"]
    candidates = [{"id": ordered_ids[(index - offset) % 2], "type": "coding", "topic": "Arrays"}
                  for index in range(2)]
    looked_up = []

    async def find(query, *, session):
        return candidates

    async def grading_question(question_id, *, session):
        looked_up.append(question_id)
        return {"id": question_id, "type": "coding",
                "visible_test_cases": ([{"input": "1", "expected": "1"}]
                                       if question_id == "with-cases" else [])}

    monkeypatch.setattr(daily_problem, "question_store_find", find)
    monkeypatch.setattr(daily_problem, "get_grading_question", grading_question)
    selected = await daily_problem._pick_problem(config, day, object())
    assert selected["id"] == "with-cases"
    assert looked_up == ["no-cases", "with-cases"]


@pytest.mark.asyncio
async def test_today_projection_never_includes_hidden_test_payload(monkeypatch):
    problem = {
        "id": "released-code-1", "type": "coding", "topic": "Arrays",
        "question": "Read a value and print it.", "difficulty": "medium",
        "visible_test_cases": [{"input": "7", "expected": "7"}],
        "hidden_test_cases": [{"input": "99", "expected": "99"}],
        "solution": {"code": "print(input())"},
    }

    async def pick(*args, **kwargs):
        return problem

    class Repo:
        def __init__(self, session):
            pass

        async def lock_user_submission(self, *args, **kwargs):
            pass

        async def list_by_user(self, *args, **kwargs):
            return []

    monkeypatch.setattr(daily_problem, "_pick_problem", pick)
    monkeypatch.setattr(daily_problem, "SolvedProblemRepository", Repo)
    result = await daily_problem.get_today_problem(user={"id": str(uuid4())}, session=object())
    public = result["problem"]
    assert public["visible_test_cases"] == [{"input": "7", "expected": "7"}]
    assert public["hidden_test_count"] == 1
    assert "hidden_test_cases" not in public and "solution" not in public


@pytest.mark.asyncio
async def test_today_completion_flag_ignores_previous_day_attempts(monkeypatch):
    problem = {"id": "released-code-1", "type": "coding", "topic": "Arrays",
               "visible_test_cases": [{"input": "1", "expected": "1"}]}

    async def pick(*args, **kwargs):
        return problem

    class Repo:
        def __init__(self, session):
            pass

        async def lock_user_submission(self, *args, **kwargs):
            pass

        async def list_by_user(self, *args, **kwargs):
            return [type("Solved", (), {
                "problem_id": "released-code-1",
                "created_at": datetime.now(timezone.utc) - timedelta(days=1),
            })()]

    monkeypatch.setattr(daily_problem, "_pick_problem", pick)
    monkeypatch.setattr(daily_problem, "SolvedProblemRepository", Repo)
    result = await daily_problem.get_today_problem(user={"id": str(uuid4())}, session=object())
    assert result["already_completed"] is False


@pytest.mark.asyncio
async def test_submit_rejects_problem_without_supported_tests_before_execution(monkeypatch):
    problem = {"id": "released-code-1", "type": "coding", "topic": "Arrays",
               "visible_test_cases": [], "hidden_test_cases": []}

    async def grading_question(*args, **kwargs):
        return problem

    async def pick(*args, **kwargs):
        return problem

    class Repo:
        def __init__(self, session):
            pass

        async def lock_user_submission(self, *args, **kwargs):
            pass

        async def list_by_user(self, *args, **kwargs):
            return []

    monkeypatch.setattr(daily_problem, "get_grading_question", grading_question)
    monkeypatch.setattr(daily_problem, "_pick_problem", pick)
    monkeypatch.setattr(daily_problem, "SolvedProblemRepository", Repo)
    with pytest.raises(HTTPException) as error:
        await daily_problem.submit_daily_problem(
            problem_id="released-code-1", code="print(1)", language="python",
            user={"id": str(uuid4())}, session=object())
    assert error.value.status_code == 422


@pytest.mark.asyncio
@pytest.mark.parametrize("second_output,expected_status,expected_passed", [
    ("3", "solved", True),
    ("wrong", "attempted", False),
])
async def test_submit_records_only_real_test_results(
    monkeypatch, second_output, expected_status, expected_passed,
):
    uid = str(uuid4())
    problem = {
        "id": "released-code-1", "type": "coding", "topic": "Arrays",
        "visible_test_cases": [{"input": "1", "expected": "2"}],
        "hidden_test_cases": [{"input": "2", "expected": "3"}],
    }
    stored = []
    practice = []

    async def grading_question(*args, **kwargs):
        return problem

    async def pick(*args, **kwargs):
        return problem

    class Repo:
        def __init__(self, session):
            pass

        async def lock_user_submission(self, *args, **kwargs):
            pass

        async def list_by_user(self, *args, **kwargs):
            return []

        async def create(self, record):
            stored.append(record)

    class Executor:
        async def execute_code(self, code, language, stdin, timeout):
            return {"success": True, "stdout": "2\n" if stdin == "1" else second_output + "\n"}

    async def record_practice(session, user_id, activity, score, metadata, *, role, idempotency_key):
        practice.append({"score": score, "metadata": metadata, "idempotency_key": idempotency_key})
        return {"xp_gained": 11}

    monkeypatch.setattr(daily_problem, "get_grading_question", grading_question)
    monkeypatch.setattr(daily_problem, "_pick_problem", pick)
    monkeypatch.setattr(daily_problem, "SolvedProblemRepository", Repo)
    monkeypatch.setattr(daily_problem, "CodeExecutionEngine", Executor)
    monkeypatch.setattr(daily_problem, "pg_record_practice", record_practice)
    result = await daily_problem.submit_daily_problem(
        problem_id="released-code-1", code="print(2)", language="python",
        user={"id": uid}, session=object())
    assert result["all_passed"] is expected_passed
    assert result["passed_count"] == (2 if expected_passed else 1)
    assert stored[0]["status"] == expected_status
    assert practice[0]["metadata"]["total"] == 2
    assert practice[0]["idempotency_key"] == f"daily-problem:{daily_problem._today_key()}:released-code-1"
    assert result["xp_gained"] == 11


@pytest.mark.asyncio
async def test_today_projection_preserves_failed_attempt_status_and_real_score(monkeypatch):
    problem = {"id": "released-code-1", "type": "coding", "topic": "Arrays",
               "visible_test_cases": [{"input": "1", "expected": "1"}]}

    async def pick(*args, **kwargs):
        return problem

    class Repo:
        def __init__(self, session):
            pass

        async def list_by_user(self, *args, **kwargs):
            return [type("Solved", (), {
                "problem_id": "released-code-1", "status": "attempted", "score": 50,
                "created_at": datetime.now(timezone.utc),
            })()]

    monkeypatch.setattr(daily_problem, "_pick_problem", pick)
    monkeypatch.setattr(daily_problem, "SolvedProblemRepository", Repo)
    result = await daily_problem.get_today_problem(user={"id": str(uuid4())}, session=object())
    assert result["already_attempted"] is True
    assert result["already_completed"] is False
    assert result["score"] == 50
    assert result["completed_at"] is None
