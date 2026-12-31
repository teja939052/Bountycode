"""Test existing grade orchestration with a controlled provider boundary."""
import pytest
from unittest.mock import AsyncMock
from app.services.code_executor import CodeExecutionEngine


@pytest.mark.asyncio
async def test_batch_uses_requested_timeout_and_rejects_partial_result():
    engine = CodeExecutionEngine.__new__(CodeExecutionEngine)
    runner = AsyncMock(side_effect=[
        {"success": True, "exit_code": 0, "stdout": "2"},
        {"success": False, "error": "private provider error"},
    ])
    cases = [{"input": "1", "expected": "2"}, {"input": "hidden fixture", "expected": "4", "is_hidden": True}]
    response = await engine.execute_against_test_cases("fixture", "java", cases, timeout=7, execute_case=runner)
    assert not response["success"]
    assert "score" not in response and "results" not in response
    assert runner.await_count == 2
    assert all(call.args[-1] == 7 for call in runner.await_args_list)
    assert "private provider error" not in str(response)


@pytest.mark.asyncio
async def test_disabled_function_runner_never_grades_stdout_as_function_result():
    engine = CodeExecutionEngine.__new__(CodeExecutionEngine)
    runner = AsyncMock()
    response = await engine.execute_against_test_cases(
        "fixture", "python", [{"input": "1", "expected": "2"}], function_name="solve", execute_case=runner)
    assert not response["success"]
    assert "score" not in response
    runner.assert_not_awaited()
