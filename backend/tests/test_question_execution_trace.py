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


@pytest.mark.asyncio
async def test_python_question_trace_is_static_ast_and_never_runtime(monkeypatch):
    async def released(*args, **kwargs):
        return _question()

    monkeypatch.setattr(trace_service.question_store, "get_student_question", released)
    result = await trace_service.build_question_execution_trace(
        "q-trace-1",
        trace_service.QuestionExecutionTraceRequest(
            code="total = 0\nfor value in [1, 2]:\n    total += value\n",
            language="python",
        ),
    )

    assert result.evidence_kind == "static_ast"
    assert result.execution_verified is False
    assert result.source == "static_ast"
    assert result.steps
    assert "output" not in result.model_dump()


@pytest.mark.asyncio
async def test_non_python_ai_trace_is_explicitly_illustrative(monkeypatch):
    async def released(*args, **kwargs):
        return _question(language="cpp")

    async def illustrative(*args, **kwargs):
        return {
            "success": True,
            "source": "ai_trace",
            "trace_kind": "illustrative",
            "execution_verified": False,
            "stdout": "secret-looking output",
            "steps": [{"step": 1, "variables": {"x": 1}, "output": "must drop"}],
        }

    monkeypatch.setattr(trace_service.question_store, "get_student_question", released)
    monkeypatch.setattr(trace_service.CodeExecutionEngine, "generate_execution_trace", illustrative)
    result = await trace_service.build_question_execution_trace(
        "q-trace-1",
        trace_service.QuestionExecutionTraceRequest(code="int main() { return 0; }", language="cpp"),
    )

    assert result.evidence_kind == "illustrative"
    assert result.execution_verified is False
    assert result.steps == [{"step": 1, "variables": {"x": 1}}]
    assert "secret-looking output" not in result.model_dump_json()


def test_non_python_static_landmarks_are_not_presented_as_runtime():
    raw = trace_service.inspect_source("int main() { return 0; }", "cpp")
    result = trace_service._project_trace(
        question_id="q-trace-1",
        question=_question(language="cpp"),
        language="cpp",
        trace=raw,
    )

    assert raw["source"] == "static_lexical"
    assert result.evidence_kind == "static_ast"
    assert result.execution_verified is False


def test_public_step_redacts_nested_answer_channels():
    projected = trace_service._public_step({
        "step": 1,
        "variables": {"safe": 1, "nested": {"expected_output": "secret", "visible": 2}},
        "data_structures": [{"result": 3, "solution": "secret"}],
    })

    assert projected == {
        "step": 1,
        "variables": {"safe": 1, "nested": {"visible": 2}},
        "data_structures": [{"result": 3}],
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
    async def released(*args, **kwargs):
        return _question(language="java")

    monkeypatch.setattr(trace_service.question_store, "get_student_question", released)
    mismatch = await trace_service.build_question_execution_trace(
        "q-trace-1", trace_service.QuestionExecutionTraceRequest(code="x=1", language="python")
    )
    assert mismatch.evidence_kind == "unavailable"
    assert mismatch.error_code == "LANGUAGE_CONTRACT_MISMATCH"

    async def aptitude(*args, **kwargs):
        return _question(format="single", type="mcq", language="")

    monkeypatch.setattr(trace_service.question_store, "get_student_question", aptitude)
    not_code = await trace_service.build_question_execution_trace(
        "q-trace-1", trace_service.QuestionExecutionTraceRequest(code="x=1", language="python")
    )
    assert not_code.evidence_kind == "unavailable"
    assert not_code.error_code == "QUESTION_NOT_CODE"

