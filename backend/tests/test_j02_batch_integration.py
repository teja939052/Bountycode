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


@pytest.mark.asyncio
async def test_private_batch_never_falls_back_to_external_or_local_provider(monkeypatch):
    from app.services import code_executor
    from types import SimpleNamespace
    engine = CodeExecutionEngine.__new__(CodeExecutionEngine)
    engine.execute_code = AsyncMock()
    cases = [{"input": "private fixture", "expected": "42", "is_hidden": True}]
    monkeypatch.setattr(code_executor, "get_settings", lambda: SimpleNamespace(
        DOCKER_SANDBOX_ENABLED=False))
    result = await engine.execute_against_test_cases("fixture", "java", cases)
    assert not result["success"] and "score" not in result
    engine.execute_code.assert_not_awaited()
    cases += [{"input":"private 2","expected":"42","is_hidden":True},
              {"input":"public","expected":"42","is_hidden":False}]
    result = await engine.execute_against_test_cases("fixture", "java", cases, protected=True)
    assert not result["success"]
    engine.execute_code.assert_not_awaited()


@pytest.mark.asyncio
async def test_protected_batch_uses_existing_isolated_docker_engine(monkeypatch):
    from app.services import code_executor, docker_sandbox
    from types import SimpleNamespace
    engine = CodeExecutionEngine.__new__(CodeExecutionEngine)
    engine.execute_code = AsyncMock()
    sandbox = SimpleNamespace(execute=AsyncMock(return_value=docker_sandbox.SandboxResult(
        success=True, exit_code=0, stdout="42", outcome="success")))
    monkeypatch.setattr(docker_sandbox, "get_docker_sandbox", lambda: sandbox)
    monkeypatch.setattr(code_executor, "get_settings", lambda: SimpleNamespace(
        DOCKER_SANDBOX_ENABLED=True, DOCKER_SANDBOX_NETWORK_DISABLED=True,
        DOCKER_SANDBOX_READ_ONLY_ROOTFS=True))
    result = await engine.execute_against_test_cases("fixture", "java",
        [{"input": "private fixture", "expected": "42", "is_hidden": True}])
    assert result["score"] == 100 and "private fixture" not in str(result)
    sandbox.execute.assert_awaited_once_with("fixture", "java", "private fixture", 5)
    engine.execute_code.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("case", [{"input": [1], "expected":"1"}, {"input":"1"},
                                  {"input":"1", "expected":None},
                                  {"input":"1", "expected":"1", "is_hidden":"false"}])
async def test_malformed_contract_rejected_without_execution(case):
    engine = CodeExecutionEngine.__new__(CodeExecutionEngine)
    runner = AsyncMock()
    result = await engine.execute_against_test_cases("fixture","python",[case],execute_case=runner)
    assert not result["success"] and "score" not in result
    runner.assert_not_awaited()


@pytest.mark.asyncio
async def test_legacy_protected_cases_default_to_redacted():
    engine = CodeExecutionEngine.__new__(CodeExecutionEngine)
    runner = AsyncMock(return_value={"success":True, "exit_code":0, "stdout":"private expected"})
    cases = [{"input":"private input", "expected":"private expected"},
             {"input":"h1", "expected":"private expected", "is_hidden":True},
             {"input":"h2", "expected":"private expected", "is_hidden":True},
             {"input":"public", "expected":"private expected", "is_hidden":False}]
    result = await engine.execute_against_test_cases("fixture","python",cases,
                                                      protected=True,execute_case=runner)
    assert result["score"] == 100
    assert result["results"][0]["is_hidden"] is True
    assert "private input" not in str(result) and "private expected" not in str(result["results"][:3])


def test_oa_public_projection_hides_unmarked_and_protected_cases():
    from app.routes.oa import _public_oa_question, _to_oa_code
    q = _to_oa_code({"testcases":[{"input":[1], "expected":2}],
                     "hidden_testcases":[{"input":[987], "expected":1974}],
                     "solution":{"code":"def solve(n):\n    return n*2"}},
                    "code", {"label":"Coding","minutes":5}, 0)
    q["test_cases"].append({"input":"unknown private", "expected":"secret"})
    q["_correct_index"] = 0
    result = _public_oa_question(q)
    assert len(result["test_cases"]) == 1
    assert result["test_cases"][0]["is_hidden"] is False
    assert "987" not in str(result) and "1974" not in str(result)
    assert "unknown private" not in str(result) and "_correct_index" not in result


@pytest.mark.asyncio
async def test_protected_batch_requires_visible_and_two_hidden_cases():
    engine = CodeExecutionEngine.__new__(CodeExecutionEngine)
    runner = AsyncMock()
    for cases in ([{"input":"1","expected":"2","is_hidden":False}],
                  [{"input":"1","expected":"2","is_hidden":False},
                   {"input":"2","expected":"4","is_hidden":True},
                   {"input":"3","expected":"6"}]):
        response = await engine.execute_against_test_cases("fixture","python",cases,
                                                           protected=True,execute_case=runner)
        assert not response["success"] and "score" not in response
    runner.assert_not_awaited()
