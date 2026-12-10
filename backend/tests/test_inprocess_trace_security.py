"""Security regressions for untrusted-code trace endpoints.

Python submitted by a learner must NEVER execute inside the FastAPI process.
These tests deliberately avoid malicious payloads; raising an error is enough
to prove whether a code path executed without touching the host environment.
"""
import inspect
from unittest.mock import patch

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.services import code_tracer
from app.services.code_executor import CodeExecutionEngine
from app.routes.compiler import TraceCodeRequest, trace_code_execution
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
