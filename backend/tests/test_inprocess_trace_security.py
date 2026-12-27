"""Security regressions for untrusted-code trace endpoints.

Python submitted by a learner must NEVER execute inside the FastAPI process.
These tests deliberately avoid malicious payloads; raising an error is enough
to prove whether a code path executed without touching the host environment.
"""
import inspect

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.services import code_tracer
from app.services.code_executor import CodeExecutionEngine
from app.routes.compiler import TraceCodeRequest, trace_code_execution, SourceAnalysisRequest, source_analysis
from app.routes.visualizations import TraceRequest, generate_code_trace


def test_python_tracer_never_executes_user_code():
    result = code_tracer.execute_with_trace("raise RuntimeError('RUNNING_USER_CODE')")
    assert result["steps"] == []
    assert result["output"] == ""
    assert "isolated" in result["error"].lower()
    assert "exec(compile(" not in inspect.getsource(code_tracer.execute_with_trace)


@pytest.mark.asyncio
async def test_compiler_python_trace_endpoint_fails_closed_without_queueing():
    with pytest.raises(HTTPException) as error:
        await trace_code_execution(
            TraceCodeRequest(code="print('hello')", language="python"),
            user={"id": "test-user"},
        )
    assert error.value.status_code == 503
    assert "isolated" in error.value.detail.lower()


@pytest.mark.asyncio
async def test_visualization_python_trace_endpoint_fails_closed():
    with pytest.raises(HTTPException) as error:
        await generate_code_trace(
            TraceRequest(code="x = 1", language="python"),
            user={"id": "test-user"},
        )
    assert error.value.status_code == 503


@pytest.mark.asyncio
async def test_engine_python_trace_does_not_execute_code():
    result = await CodeExecutionEngine().generate_execution_trace(
        "raise RuntimeError('SHOULD_NOT_RUN')", "python"
    )
    assert result["success"] is False
    assert result["steps"] == []
    assert result["source"] == "disabled"


def test_trace_input_size_is_bounded_before_runtime():
    with pytest.raises(ValidationError):
        TraceRequest(code="x" * 16001, language="python")
    with pytest.raises(ValidationError):
        TraceRequest(code="x = 1", stdin="y" * 10001)


@pytest.mark.asyncio
async def test_source_inspection_does_not_reenable_unsafe_execution():
    for language, code, source in [
        ("python", "raise RuntimeError('not executed')", "static_ast"),
        ("c", "int main(){return 0;}", "static_lexical"),
        ("cpp", "int main(){return 0;}", "static_lexical"),
        ("java", "class Main { void f(){return;} }", "static_lexical"),
    ]:
        result = await source_analysis(SourceAnalysisRequest(code=code, language=language), user={"id": "test-user"})
        assert result["source"] == source
        assert result["execution_verified"] is False
        assert all(not s["variables"] for s in result["steps"])
    with pytest.raises(ValidationError):
        SourceAnalysisRequest(code="x"*20001, language="python")


@pytest.mark.asyncio
async def test_structure_route_returns_only_static_evidence():
    for lang, code in (("java", "class Main {void f(){return;}}"),
                       ("cpp", "int f(){return 4;}"), ("c", "int f(){return 4;}"),
                       ("python", "raise RuntimeError('never run')")):
        result = await source_analysis(SourceAnalysisRequest(code=code, language=lang, structure=True),
                                       user={"id":"test-user"})
        assert result["source"] == "static_ast" and result["execution_verified"] is False
        assert result["steps"] and all(not step["variables"] for step in result["steps"])
