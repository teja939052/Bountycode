import pytest

from app.services import question_execution_trace as trace_service


def _question(**overrides):
    value = {
        "id": "q-trace-1",
        "version": "v1",
        "format": "code",
        "type": "coding",
        "language": "python",
        "trust_status": "TRUSTED",
        "serving_status": "PUBLISHED",
    }
    value.update(overrides)
    return value


def _released(monkeypatch, question=None):
    async def released(*args, **kwargs):
        return question or _question()

    monkeypatch.setattr(trace_service.question_store, "get_student_question", released)


def _execution(monkeypatch, payload):
    async def execute(self, *args, **kwargs):
        return payload

    monkeypatch.setattr(trace_service.CodeExecutionEngine, "execute_code", execute)


@pytest.mark.asyncio
async def test_runtime_payload_separates_static_landmarks_from_real_execution(monkeypatch):
    _released(monkeypatch, _question(examples=[{"input": "1", "output": "2"}]))
    _execution(monkeypatch, {"success": True, "stdout": "2\n", "exit_code": 0, "execution_time": 0.01})

    result = await trace_service.build_question_execution_trace(
        "q-trace-1",
        trace_service.QuestionExecutionTraceRequest(code="value = 1\nprint(value + 1)", language="python", stdin="1"),
    )
    payload = result.model_dump()

    assert payload["evidence_kind"] == "runtime_verified"
    assert payload["trace_kind"] == "runtime_result"
    assert payload["execution_verified"] is True
    assert payload["source"] == "code_execution_engine"
    assert payload["steps_evidence_kind"] == "static_ast"
    assert payload["static_evidence"]["kind"] == "ast"
    assert payload["static_evidence"]["locations"] == [
        {"line": 1, "end_line": 1}, {"line": 2, "end_line": 2}
    ]
    assert payload["runtime_evidence"] == {
        "available": True,
        "verified": True,
        "engine": "CodeExecutionEngine.execute_code",
        "trace_available": False,
        "evidence_type": "execution_result",
        "status": "completed",
        "output_compared": False,
        "comparison_basis": None,
    }
    assert payload["diagnostic"] is None
    assert payload["earliest_divergence"] is None
    assert "stdout" not in payload
    assert "output" not in payload


@pytest.mark.asyncio
async def test_static_ast_payload_is_returned_when_execution_is_unavailable(monkeypatch):
    _released(monkeypatch)
    _execution(monkeypatch, {"success": False, "error": "Network error: compiler offline"})

    result = await trace_service.build_question_execution_trace(
        "q-trace-1",
        trace_service.QuestionExecutionTraceRequest(code="total = 0\nfor value in [1, 2]:\n    total += value", language="python"),
    )
    payload = result.model_dump()

    assert payload["evidence_kind"] == "static_ast"
    assert payload["trace_kind"] == "static_ast"
    assert payload["execution_verified"] is False
    assert payload["steps_evidence_kind"] == "static_ast"
    assert payload["static_evidence"]["available"] is True
    assert payload["runtime_evidence"]["status"] == "unavailable"
    assert payload["error_code"] == "EXECUTION_UNAVAILABLE"
    assert payload["diagnostic"]["kind"] == "unavailable"


@pytest.mark.asyncio
async def test_python_syntax_error_has_static_location_and_skips_execution(monkeypatch):
    _released(monkeypatch)

    async def should_not_execute(*args, **kwargs):
        raise AssertionError("syntax errors must not reach the execution engine")

    monkeypatch.setattr(trace_service.CodeExecutionEngine, "execute_code", should_not_execute)
    result = await trace_service.build_question_execution_trace(
        "q-trace-1",
        trace_service.QuestionExecutionTraceRequest(code="def ===invalid", language="python"),
    )
    payload = result.model_dump()

    assert payload["evidence_kind"] == "unavailable"
    assert payload["trace_kind"] == "unavailable"
    assert payload["source"] == "static_ast"
    assert payload["error_code"] == "SYNTAX_ERROR"
    assert payload["diagnostic"] == {
        "kind": "syntax",
        "phase": "static",
        "message": "The static parser rejected the source syntax.",
        "location": {"line": 1},
    }


@pytest.mark.asyncio
async def test_compiler_error_has_kind_and_source_location_without_raw_stderr(monkeypatch):
    _released(monkeypatch, _question(language="cpp"))
    _execution(monkeypatch, {
        "success": False,
        "compile_error": "main.cpp:7:4: error: use of undeclared identifier 'x'",
        "stderr": "main.cpp:7:4: error: use of undeclared identifier 'x'",
    })

    result = await trace_service.build_question_execution_trace(
        "q-trace-1",
        trace_service.QuestionExecutionTraceRequest(code="int main() { return x; }", language="cpp"),
    )
    payload = result.model_dump()

    assert payload["evidence_kind"] == "runtime_verified"
    assert payload["execution_verified"] is True
    assert payload["error_code"] == "COMPILATION_ERROR"
    assert payload["diagnostic"] == {
        "kind": "compilation",
        "phase": "runtime",
        "message": "The isolated compiler rejected the source before execution.",
        "location": {"line": 7, "column": 4},
    }
    assert "undeclared" not in payload["message"]
    assert "stderr" not in payload


@pytest.mark.asyncio
async def test_timeout_and_runtime_error_are_distinct_verified_diagnostics(monkeypatch):
    _released(monkeypatch)
    _execution(monkeypatch, {"success": False, "error": "Code execution timed out (possible infinite loop)"})
    timeout = await trace_service.build_question_execution_trace(
        "q-trace-1", trace_service.QuestionExecutionTraceRequest(code="while True: pass", language="python")
    )
    assert timeout.model_dump()["error_code"] == "TIMEOUT"
    assert timeout.model_dump()["diagnostic"]["kind"] == "timeout"

    _execution(monkeypatch, {"success": False, "stderr": "NameError: missing_name", "exit_code": 1})
    runtime = await trace_service.build_question_execution_trace(
        "q-trace-1", trace_service.QuestionExecutionTraceRequest(code="print(missing_name)", language="python")
    )
    assert runtime.model_dump()["error_code"] == "RUNTIME_ERROR"
    assert runtime.model_dump()["diagnostic"]["kind"] == "runtime"
    assert runtime.model_dump()["execution_verified"] is True


@pytest.mark.asyncio
async def test_wrong_output_requires_matching_published_visible_example(monkeypatch):
    _released(monkeypatch, _question(examples=[{"input": "2", "output": "4"}]))
    _execution(monkeypatch, {"success": True, "stdout": "5\n", "exit_code": 0})

    result = await trace_service.build_question_execution_trace(
        "q-trace-1",
        trace_service.QuestionExecutionTraceRequest(code="print(5)", language="python", stdin="2\n"),
    )
    payload = result.model_dump()

    assert payload["error_code"] == "WRONG_OUTPUT"
    assert payload["diagnostic"] == {
        "kind": "wrong_output",
        "phase": "runtime",
        "message": "The executed output differed from the matching published visible example.",
    }
    assert payload["runtime_evidence"]["comparison_basis"] == "published_visible_example"
    assert "5" not in payload["message"]
    assert "4" not in payload["message"]
    assert "stdout" not in payload


def test_illustrative_trace_is_never_runtime_and_nested_secrets_are_removed():
    result = trace_service._project_trace(
        question_id="q-trace-1",
        question=_question(language="cpp"),
        language="cpp",
        trace={
            "success": True,
            "source": "ai_trace",
            "trace_kind": "illustrative",
            "execution_verified": True,
            "stdout": "secret-looking output",
            "steps": [{
                "step": 1,
                "line": 4,
                "variables": {"x": 1, "expected_output": "secret"},
                "data_structures": [{"result": 3, "private_test": "secret"}],
                "output": "must drop",
            }],
        },
    )
    payload = result.model_dump()

    assert payload["evidence_kind"] == "illustrative"
    assert payload["trace_kind"] == "illustrative"
    assert payload["execution_verified"] is False
    assert payload["steps_evidence_kind"] == "illustrative"
    assert payload["steps"] == [{
        "step": 1,
        "line": 4,
        "variables": {"x": 1},
        "data_structures": [{"result": 3}],
        "location": {"line": 4},
    }]
    assert "secret-looking output" not in result.model_dump_json()


def test_earliest_divergence_requires_explicit_runtime_verification():
    raw = {
        "source": "runtime",
        "execution_verified": True,
        "trace_kind": "runtime",
        "steps": [],
        "earliest_divergence": {"line": 9, "verified": False},
    }
    result = trace_service._project_trace(
        question_id="q-trace-1", question=_question(), language="python", trace=raw
    )
    assert result.earliest_divergence is None

    raw["earliest_divergence"] = {"line": 9, "step": 3, "verified": True}
    result = trace_service._project_trace(
        question_id="q-trace-1", question=_question(), language="python", trace=raw
    )
    assert result.earliest_divergence == {
        "verified": True,
        "location": {"line": 9},
        "step": 3,
        "message": "The first divergence was explicitly verified by the runtime trace.",
    }


def test_public_step_redacts_nested_answer_channels_and_keeps_location():
    projected = trace_service._public_step({
        "step": 1,
        "line": 3,
        "node_type": "Assign",
        "source_structure": {"end_line": 3},
        "variables": {"safe": 1, "nested": {"expected_output": "secret", "visible": 2}},
        "data_structures": [{"result": 3, "solution": "secret"}],
    })

    assert projected == {
        "step": 1,
        "line": 3,
        "node_type": "Assign",
        "source_structure": {"end_line": 3},
        "variables": {"safe": 1, "nested": {"visible": 2}},
        "data_structures": [{"result": 3}],
        "location": {"line": 3, "end_line": 3},
    }


@pytest.mark.asyncio
async def test_unreleased_question_is_not_used_as_trace_oracle(monkeypatch):
    async def missing(*args, **kwargs):
        return None

    monkeypatch.setattr(trace_service.question_store, "get_student_question", missing)
    with pytest.raises(trace_service.QuestionTraceNotFound):
        await trace_service.build_question_execution_trace(
            "quarantined", trace_service.QuestionExecutionTraceRequest(code="x=1", language="python")
        )


@pytest.mark.asyncio
async def test_language_contract_and_non_code_questions_fail_closed(monkeypatch):
    _released(monkeypatch, _question(language="java"))
    mismatch = await trace_service.build_question_execution_trace(
        "q-trace-1", trace_service.QuestionExecutionTraceRequest(code="x=1", language="python")
    )
    assert mismatch.evidence_kind == "unavailable"
    assert mismatch.error_code == "LANGUAGE_CONTRACT_MISMATCH"

    _released(monkeypatch, _question(format="single", type="mcq", language=""))
    not_code = await trace_service.build_question_execution_trace(
        "q-trace-1", trace_service.QuestionExecutionTraceRequest(code="x=1", language="python")
    )
    assert not_code.evidence_kind == "unavailable"
    assert not_code.error_code == "QUESTION_NOT_CODE"
