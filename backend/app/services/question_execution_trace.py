"""Question-bound execution evidence.

This module is deliberately an adapter, not another compiler or tracer.  It
binds a learner's source to a currently released question, delegates to the
canonical compiler/source inspection services, and applies a small public
projection so a trace can never become an answer-key or hidden-test channel.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.services import question_store
from app.services.code_executor import CodeExecutionEngine
from app.services.source_analysis import inspect_source


TraceEvidenceKind = Literal["runtime_verified", "static_ast", "illustrative", "unavailable"]


class QuestionExecutionTraceRequest(BaseModel):
    """Learner-owned source and visible input only.

    Hidden tests, expected answers, and reference solutions are intentionally
    not accepted by this contract.
    """

    code: str = Field(min_length=1, max_length=120_000)
    language: str = Field(min_length=1, max_length=32)
    stdin: str = Field(default="", max_length=50_000)


class QuestionExecutionTraceResponse(BaseModel):
    question_id: str
    question_version: str | None = None
    language: str
    evidence_kind: TraceEvidenceKind
    source: str
    execution_verified: bool = False
    steps: list[dict[str, Any]] = Field(default_factory=list)
    message: str | None = None
    error_code: str | None = None


class QuestionTraceNotFound(LookupError):
    """The question is not currently released to the requesting learner."""


_SUPPORTED_LANGUAGES = {"c", "cpp", "python", "java"}
_SAFE_STEP_KEYS = {
    "step", "line", "code_snippet", "action", "variables", "pointers",
    "array_data", "active_indices", "data_structures", "explanation",
    "event", "status", "rows", "nodes", "amount", "result", "links",
}
_SECRET_KEYS = {
    "answer", "answers", "expected", "expected_output", "hidden",
    "hidden_test", "hidden_tests", "test_cases", "solution", "stdout",
    "output",
}


def _public_step(step: Any) -> dict[str, Any]:
    """Keep educational state while dropping answer/test/output side channels."""

    if not isinstance(step, dict):
        return {}

    def redact(value: Any) -> Any:
        if isinstance(value, dict):
            return {
                str(child_key): redact(child_value)
                for child_key, child_value in value.items()
                if str(child_key).lower() not in _SECRET_KEYS
            }
        if isinstance(value, list):
            return [redact(item) for item in value]
        return deepcopy(value)

    result: dict[str, Any] = {}
    for key, value in step.items():
        normalized = str(key).lower()
        if normalized in _SECRET_KEYS or key not in _SAFE_STEP_KEYS:
            continue
        result[key] = redact(value)
    return result


def _kind_for(trace: dict[str, Any]) -> TraceEvidenceKind:
    if trace.get("execution_verified") is True:
        return "runtime_verified"
    source = str(trace.get("source", ""))
    if source in {"static_ast", "static_lexical"} or trace.get("trace_kind") in {"static", "static_ast"}:
        return "static_ast"
    if trace.get("trace_kind") in {"illustrative", "simulated"} or source in {"ai_trace", "simulated"}:
        return "illustrative"
    return "unavailable"


def _project_trace(
    *, question_id: str, question: dict[str, Any], language: str, trace: dict[str, Any]
) -> QuestionExecutionTraceResponse:
    kind = _kind_for(trace)
    verified = kind == "runtime_verified"
    steps = [_public_step(step) for step in trace.get("steps", [])]
    steps = [step for step in steps if step]
    # A non-runtime trace must not carry fields that look like measured output.
    message = trace.get("message") or trace.get("error")
    if kind == "illustrative":
        message = "Illustrative path only; no program execution or output was recorded."
    elif kind == "static_ast":
        message = "Static AST landmarks only; no program execution or output was recorded."
    elif kind == "runtime_verified":
        message = "Runtime trace verified by the isolated compiler execution service."
    return QuestionExecutionTraceResponse(
        question_id=question_id,
        question_version=question.get("version"),
        language=language,
        evidence_kind=kind,
        source=str(trace.get("source", "unavailable")),
        execution_verified=verified,
        steps=steps,
        message=message,
        error_code=None if kind != "unavailable" else "TRACE_UNAVAILABLE",
    )


async def build_question_execution_trace(
    question_id: str,
    request: QuestionExecutionTraceRequest,
    *,
    session=None,
) -> QuestionExecutionTraceResponse:
    """Build evidence for a released coding question and learner source.

    Release resolution is performed before any compiler/inspection call.  A
    question absent from the current trusted publication set is indistinguish-
    able from a missing question to callers, preventing quarantined content
    from being used as a trace oracle.
    """

    question = await question_store.get_student_question(question_id, session=session)
    if not question:
        raise QuestionTraceNotFound(question_id)

    language = request.language.strip().lower()
    if language not in _SUPPORTED_LANGUAGES:
        return QuestionExecutionTraceResponse(
            question_id=question_id,
            question_version=question.get("version"),
            language=language,
            evidence_kind="unavailable",
            source="unavailable",
            message="Question tracing supports C, C++, Java and Python.",
            error_code="LANGUAGE_UNSUPPORTED",
        )

    question_language = str(question.get("language") or "").strip().lower()
    if question_language and question_language not in {language, "any", "multi", "multilingual"}:
        return QuestionExecutionTraceResponse(
            question_id=question_id,
            question_version=question.get("version"),
            language=language,
            evidence_kind="unavailable",
            source="unavailable",
            message="The selected language is not part of this question's published contract.",
            error_code="LANGUAGE_CONTRACT_MISMATCH",
        )

    if question.get("format") not in {"code", "coding"} and question.get("type") not in {"coding", "code"}:
        return QuestionExecutionTraceResponse(
            question_id=question_id,
            question_version=question.get("version"),
            language=language,
            evidence_kind="unavailable",
            source="unavailable",
            message="Execution traces are available only for coding questions.",
            error_code="QUESTION_NOT_CODE",
        )

    if language == "python":
        # The canonical Python tracer intentionally refuses in-process exec.
        # Source analysis is safe and may expose static AST landmarks only.
        trace = inspect_source(request.code, language)
    else:
        trace = await CodeExecutionEngine(user_id="question-trace").generate_execution_trace(
            code=request.code,
            language=language,
            stdin=request.stdin,
        )
        # Never allow an AI/static fallback to be labelled as a runtime trace.
        if trace.get("execution_verified") is not True:
            trace["execution_verified"] = False

    return _project_trace(
        question_id=question_id,
        question=question,
        language=language,
        trace=trace,
    )
