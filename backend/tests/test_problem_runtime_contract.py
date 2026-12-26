"""The legacy problem runner must return actual executor evidence."""

import pytest

from app.models.problem import ProblemBase, StudentCodeSubmission
from app.routes import problems


@pytest.mark.asyncio
async def test_run_full_problem_uses_code_executor(monkeypatch):
    problem = ProblemBase(
        id="runtime-contract",
        title="Runtime contract",
        description="test",
        mode="full_coding",
        difficulty="easy",
        learning_goal="execute code",
        test_cases=[{"input": "1", "expected": "1"}],
    )
    problems.PROBLEMS_DB[problem.id] = problem

    class FakeEngine:
        def __init__(self, user_id):
            assert user_id == "student-1"

        async def execute_against_test_cases(self, source_code, language, test_cases):
            assert source_code == "print(1)"
            assert language == "python"
            assert test_cases == problem.test_cases
            return {
                "success": True,
                "all_passed": False,
                "passed_count": 0,
                "total_count": 1,
                "score": 0,
            }

    monkeypatch.setattr(problems, "CodeExecutionEngine", FakeEngine)
    try:
        result = await problems.run_full_problem(
            problem.id,
            StudentCodeSubmission(problem_id=problem.id, language="python", code="print(1)"),
            user={"id": "student-1"},
            judge=None,
        )
    finally:
        problems.PROBLEMS_DB.pop(problem.id, None)

    assert result.success is False
    assert result.score == 0
    assert result.passed_tests == 0
    assert result.total_tests == 1
    assert "placeholder" not in result.message.lower()
