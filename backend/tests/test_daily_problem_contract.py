"""Behavioral contracts for the PostgreSQL-backed daily coding surface."""

from uuid import uuid4

import pytest

from app.routes import daily_problem


def _grading_question():
    return {
        "id": "daily-fixture",
        "title": "Add two numbers",
        "question": "Print the sum of the two input numbers.",
        "difficulty": "easy",
        "topic": "Arrays",
        "companies": ["fixture-co"],
        "visible_test_cases": [{"input": "2 3", "expected": "5"}],
        "hidden_test_cases": [{"input": "10 7", "expected": "17"}],
        "constraints": ["-1000 <= n <= 1000"],
        "examples": [{"input": "2 3", "output": "5"}],
        "hints": ["Read both numbers before adding them."],
        "type": "coding",
    }


class _SolvedRepo:
    instances = []

    def __init__(self, session):
        self.created = []
        self.instances.append(self)

    async def list_by_user(self, user_id, limit=1000, offset=0):
        return []

    async def create(self, payload):
        self.created.append(payload)


@pytest.mark.asyncio
async def test_today_projection_keeps_hidden_tests_server_side(monkeypatch):
    question = _grading_question()
    monkeypatch.setattr(
        daily_problem,
        "_pick_problem",
        _async_value({"id": question["id"]}),
    )
    monkeypatch.setattr(daily_problem, "get_grading_question", _async_value(question))
    monkeypatch.setattr(daily_problem, "SolvedProblemRepository", _SolvedRepo)

    response = await daily_problem.get_today_problem(
        user={"id": str(uuid4())}, session=object()
    )

    assert response["problem"]["id"] == question["id"]
    assert response["problem"]["visible_test_cases"] == question["visible_test_cases"]
    assert "hidden_test_cases" not in response["problem"]


@pytest.mark.asyncio
async def test_failed_daily_submission_is_feedback_and_not_completion(monkeypatch):
    question = _grading_question()
    _SolvedRepo.instances = []
    recorded = []

    async def execute_code(code, language, stdin, timeout):
        return {"success": True, "stdout": "5\n" if stdin == "2 3" else "wrong\n"}

    class _Engine:
        pass

    _Engine.execute_code = staticmethod(execute_code)

    async def record(*args, **kwargs):
        recorded.append((args, kwargs))
        return {"xp_gained": 50}

    monkeypatch.setattr(daily_problem, "get_grading_question", _async_value(question))
    monkeypatch.setattr(daily_problem, "SolvedProblemRepository", _SolvedRepo)
    monkeypatch.setattr(daily_problem, "CodeExecutionEngine", lambda: _Engine())
    monkeypatch.setattr(daily_problem, "pg_record_practice", record)

    response = await daily_problem.submit_daily_problem(
        problem_id=question["id"],
        code="print('fixture')",
        language="python",
        user={"id": str(uuid4())},
        session=object(),
    )

    assert response["all_passed"] is False
    assert response["passed_count"] == 1
    assert response["xp_gained"] == 0
    assert _SolvedRepo.instances[-1].created == []
    assert recorded == []


@pytest.mark.asyncio
async def test_successful_daily_submission_records_completion(monkeypatch):
    question = _grading_question()
    _SolvedRepo.instances = []

    async def execute_code(code, language, stdin, timeout):
        return {"success": True, "stdout": "5\n" if stdin == "2 3" else "17\n"}

    class _Engine:
        pass

    _Engine.execute_code = staticmethod(execute_code)

    async def record(*args, **kwargs):
        return {"xp_gained": 50}

    monkeypatch.setattr(daily_problem, "get_grading_question", _async_value(question))
    monkeypatch.setattr(daily_problem, "SolvedProblemRepository", _SolvedRepo)
    monkeypatch.setattr(daily_problem, "CodeExecutionEngine", lambda: _Engine())
    monkeypatch.setattr(daily_problem, "pg_record_practice", record)

    response = await daily_problem.submit_daily_problem(
        problem_id=question["id"],
        code="print('fixture')",
        language="python",
        user={"id": str(uuid4())},
        session=object(),
    )

    assert response["all_passed"] is True
    assert response["total_cases"] == 2
    assert len(_SolvedRepo.instances[-1].created) == 1


def _async_value(value):
    async def resolve(*args, **kwargs):
        return value

    return resolve
