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


def test_oa_starter_never_exposes_reference_solution():
    from app.routes.oa import _to_oa_code, _public_oa_question
    source = {"type": "coding", "language": "python", "function_name": "solve",
              "function_contract": {"version": "typed-function-v1", "parameters": ["int32"], "returns": "int32"},
              "solution": {"code": "def solve(n): return 918273645"},
              "visible_test_cases": [{"args": [1], "expected": 2}],
              "hidden_test_cases": [{"args": [918273645], "expected": 0}, {"args": [3], "expected": 6}]}
    q = _to_oa_code(source, "coding", {"label": "Coding", "minutes": 5}, 0)
    dto = _public_oa_question(q)
    assert dto["starter_code"]["python"] == "def solve(arg_0):\n    pass"
    assert len(dto["test_cases"]) == 1 and "918273645" not in str(dto)
    assert len(q["test_cases"]) == 3


@pytest.mark.asyncio
async def test_oa_start_rejects_client_opt_out_of_release_gate():
    from app.routes.oa import StartOARequest, start_oa
    from fastapi import HTTPException
    session = AsyncMock()
    with pytest.raises(HTTPException) as err:
        await start_oa("tcs", StartOARequest(verified_only=False), user={"plan": "free"}, session=session)
    assert err.value.status_code == 422
    session.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_oa_coding_grades_only_live_reserved_release_and_never_detached_cases(monkeypatch):
    from app.routes.oa import SubmitOAItem, _score_code
    from app.services import question_store, code_executor
    from types import SimpleNamespace
    from fastapi import HTTPException
    source = {"id": "fixture", "version": "v1", "format": "code", "assessment_only": True,
              "language": "python", "visible_test_cases": [{"input": "1", "expected": "2"}],
              "hidden_test_cases": [{"input": "2", "expected": "4"}, {"input": "3", "expected": "6"}]}
    loader = AsyncMock(return_value=source)
    monkeypatch.setattr(question_store, "get_grading_question", loader)
    runner = AsyncMock(return_value={"success": True, "total_count": 3, "score": 100})
    monkeypatch.setattr(code_executor, "CodeExecutionEngine", lambda: SimpleNamespace(execute_against_test_cases=runner))
    q = {"question_id": "fixture", "version": "v1", "test_cases": [{"input": "untrusted", "expected": "fake"}]}
    item = SubmitOAItem(question_uid="coding-0", answer="fixture", language="python")
    assert (await _score_code(item, q, session=object()))[0] == 100
    assert runner.await_args.kwargs["protected"] is True
    assert all(c["input"] != "untrusted" for c in runner.await_args.kwargs["test_cases"])
    assert loader.await_args.kwargs["lock"] is True
    loader.side_effect = [source, None]
    with pytest.raises(HTTPException) as error:
        await _score_code(item, q, session=object())
    assert error.value.status_code == 409
