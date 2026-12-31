"""J02/J04: no fabricated traces or legacy runtime scores."""
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import HTTPException

from app.routes import compiler, visualizations, problems
from app.services.code_executor import CodeExecutionEngine


@pytest.mark.asyncio
@pytest.mark.parametrize("language", ["python", "java", "c", "cpp", "javascript"])
async def test_runtime_trace_fails_closed_for_every_language(language, monkeypatch):
    # If any trace path attempts to enqueue or use a model, the test fails.
    enqueue = AsyncMock(side_effect=AssertionError("unverified trace queued"))
    ai = AsyncMock(side_effect=AssertionError("learner code sent to model"))
    monkeypatch.setattr(compiler.job_queue, "enqueue", enqueue)
    monkeypatch.setattr(visualizations, "chat_completion", ai)
    request = SimpleNamespace(code="synthetic fixture", language=language, stdin="fixture")
    outcome = await CodeExecutionEngine.generate_execution_trace(None, request.code, language, request.stdin)
    assert outcome["success"] is False
    assert outcome["source"] == "disabled" and outcome["steps"] == []
    assert "stdout" not in outcome
    for handler in (compiler.trace_code_execution, visualizations.generate_code_trace):
        with pytest.raises(HTTPException) as rejected:
            await handler(request, user={"id": "fixture"})
        assert rejected.value.status_code == 503
        assert "isolated" in rejected.value.detail
    enqueue.assert_not_awaited()
    ai.assert_not_awaited()


@pytest.mark.asyncio
async def test_legacy_runtime_never_returns_a_fake_grade(monkeypatch):
    monkeypatch.setattr(problems, "PROBLEMS_DB", {"fixture": object()})
    judge = Mock()
    submission = SimpleNamespace(code="not executed")
    for problem_id, expected in (("missing", 404), ("fixture", 503)):
        with pytest.raises(HTTPException) as rejected:
            await problems.run_full_problem(problem_id, submission, user={"id": "fixture"}, judge=judge)
        assert rejected.value.status_code == expected
    assert not judge.mock_calls
    assert not hasattr(submission, "problem_id")


@pytest.mark.asyncio
@pytest.mark.parametrize("payload,healthy", [
    ({"compile": {"code": 1, "stderr": "syntax error"}}, True),
    ({"run": {"code": 1, "stderr": "runtime error"}}, True),
    ({"compile": {"code": 0}}, False),
])
async def test_student_failures_do_not_open_provider_breaker(payload, healthy, monkeypatch):
    import asyncio
    from app.services import code_executor

    engine = CodeExecutionEngine.__new__(CodeExecutionEngine)
    engine._piston_url = "https://example.invalid/execute"
    engine._piston_headers = {}
    response = SimpleNamespace(status_code=200, json=lambda: payload)
    engine._get_client = AsyncMock(return_value=SimpleNamespace(post=AsyncMock(return_value=response)))
    engine._get_semaphore = AsyncMock(return_value=asyncio.Semaphore(1))
    engine._check_circuit_breaker = AsyncMock(return_value=True)
    engine._record_success = AsyncMock()
    engine._record_failure = AsyncMock()
    engine._try_fallback = AsyncMock(return_value={})
    monkeypatch.setattr(code_executor.request_metrics, "record", AsyncMock())
    result = await engine.execute_code("synthetic code fixture", "java")
    assert not result["success"]
    if healthy:
        engine._record_success.assert_awaited_once()
        engine._record_failure.assert_not_awaited()
        engine._try_fallback.assert_not_awaited()
    else:
        engine._record_success.assert_not_awaited()
        engine._record_failure.assert_awaited_once()
        engine._try_fallback.assert_awaited_once()
