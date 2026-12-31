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
