"""Question-bound execution evidence.

This module is deliberately an adapter, not another compiler or tracer.  It
binds a learner's source to a currently released question, delegates to the
canonical compiler/source inspection services, and applies a small public
projection so a trace can never become an answer-key or hidden-test channel.
"""
from __future__ import annotations

from copy import deepcopy
import re
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.services import question_store
from app.services.code_executor import CodeExecutionEngine
from app.services.source_analysis import inspect_source


TraceEvidenceKind = Literal["runtime_verified", "static_ast", "illustrative", "unavailable"]
StepEvidenceKind = Literal["runtime", "runtime_result", "static_ast", "illustrative", "unavailable"]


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
    trace_kind: StepEvidenceKind = "unavailable"
    source: str
    execution_verified: bool = False
    steps: list[dict[str, Any]] = Field(default_factory=list)
    steps_evidence_kind: StepEvidenceKind = "unavailable"
    static_evidence: dict[str, Any] = Field(default_factory=dict)
    runtime_evidence: dict[str, Any] = Field(default_factory=dict)
    diagnostic: dict[str, Any] | None = None
    earliest_divergence: dict[str, Any] | None = None
    message: str | None = None
    error_code: str | None = None


class QuestionTraceNotFound(LookupError):
    """The question is not currently released to the requesting learner."""


_SUPPORTED_LANGUAGES = {"c", "cpp", "python", "java"}
_SAFE_STEP_KEYS = {
    "step", "line", "code_snippet", "action", "variables", "pointers",
    "array_data", "active_indices", "data_structures", "explanation",
    "event", "status", "rows", "nodes", "amount", "result", "links",
    "node_type", "source_structure", "location", "end_line", "column",
}
_SECRET_KEYS = {
    "answer", "answers", "expected", "expected_output", "hidden",
    "hidden_test", "hidden_tests", "test_cases", "solution", "stdout",
    "output", "private", "correct_answer", "reference_solution",
}
_DIAGNOSTIC_CODES = {
    "syntax": "SYNTAX_ERROR",
    "compilation": "COMPILATION_ERROR",
    "runtime": "RUNTIME_ERROR",
    "timeout": "TIMEOUT",
    "wrong_output": "WRONG_OUTPUT",
    "unavailable": "EXECUTION_UNAVAILABLE",
}
_LOCATION_RE = re.compile(r"(?:^|[^\w])(?:line|ligne)\s*(\d+)(?:\s*[,:(]\s*(?:column|col)?\s*(\d+))?", re.I)
_FILE_LOCATION_RE = re.compile(r"(?:\.c|\.cc|\.cpp|\.java|\.py):?(\d+)(?::(\d+))?", re.I)


def _public_step(step: Any) -> dict[str, Any]:
    """Keep educational state while dropping answer/test/output side channels."""

    if not isinstance(step, dict):
        return {}

    def redact(value: Any) -> Any:
        if isinstance(value, dict):
            return {
                str(child_key): redact(child_value)
                for child_key, child_value in value.items()
                if not _is_secret_key(child_key)
            }
        if isinstance(value, list):
            return [redact(item) for item in value]
        return deepcopy(value)

    result: dict[str, Any] = {}
    for key, value in step.items():
        if _is_secret_key(key) or key not in _SAFE_STEP_KEYS:
            continue
        result[key] = redact(value)
    if "line" in result and "location" not in result:
        result["location"] = {"line": result["line"]}
        structure = result.get("source_structure")
        if isinstance(structure, dict) and isinstance(structure.get("end_line"), int):
            result["location"]["end_line"] = structure["end_line"]
    return result


def _is_secret_key(key: Any) -> bool:
    """Reject answer/output/test channels even when nested or aliased."""

    normalized = re.sub(r"[^a-z0-9]+", "_", str(key).lower()).strip("_")
    if normalized in _SECRET_KEYS:
        return True
    return any(
        token in normalized
        for token in (
            "hidden", "private", "answer", "expected", "solution", "output",
            "test_case", "answer_key", "reference_solution",
        )
    )


def _location_from_step(step: dict[str, Any]) -> dict[str, int] | None:
    location = step.get("location")
    if isinstance(location, dict):
        line = location.get("line")
        if isinstance(line, int) and line > 0:
            result = {"line": line}
            for key in ("column", "end_line", "end_column"):
                value = location.get(key)
                if isinstance(value, int) and value >= 0:
                    result[key] = value
            return result
    line = step.get("line")
    if not isinstance(line, int) or line < 1:
        return None
    result = {"line": line}
    structure = step.get("source_structure")
    if isinstance(structure, dict) and isinstance(structure.get("end_line"), int):
        result["end_line"] = structure["end_line"]
    return result


def _source_locations(steps: list[dict[str, Any]]) -> list[dict[str, int]]:
    locations: list[dict[str, int]] = []
    seen: set[tuple[tuple[str, int], ...]] = set()
    for step in steps:
        location = _location_from_step(step)
        if location is None:
            continue
        marker = tuple(sorted(location.items()))
        if marker not in seen:
            seen.add(marker)
            locations.append(location)
    return locations


def _static_projection(trace: dict[str, Any], steps: list[dict[str, Any]]) -> dict[str, Any]:
    source = str(trace.get("source", "unavailable"))
    is_static = source in {"static_ast", "static_lexical"} or trace.get("trace_kind") in {"static", "static_ast"}
    return {
        "available": is_static,
        "kind": "ast" if source == "static_ast" else "lexical" if source == "static_lexical" else "unavailable",
        "verified": False,
        "step_count": len(steps) if is_static else 0,
        "locations": _source_locations(steps) if is_static else [],
    }


def _diagnostic_location(message: Any, diagnostic: Any = None) -> dict[str, int] | None:
    if isinstance(diagnostic, dict):
        line = diagnostic.get("line")
        if isinstance(line, int) and line > 0:
            result = {"line": line}
            column = diagnostic.get("column")
            if isinstance(column, int) and column > 0:
                result["column"] = column
            return result
    text = str(message or "")
    match = _FILE_LOCATION_RE.search(text) or _LOCATION_RE.search(text)
    if not match:
        return None
    groups = match.groups()
    result = {"line": int(groups[0])}
    if len(groups) > 1 and groups[1] and int(groups[1]) > 0:
        result["column"] = int(groups[1])
    return result


def _diagnostic(kind: str, *, location: dict[str, int] | None = None) -> dict[str, Any]:
    messages = {
        "syntax": "The static parser rejected the source syntax.",
        "compilation": "The isolated compiler rejected the source before execution.",
        "runtime": "The isolated program terminated with a runtime error.",
        "timeout": "The isolated execution exceeded its time limit.",
        "wrong_output": "The executed output differed from the matching published visible example.",
        "unavailable": "No authoritative compiler result is available right now.",
    }
    result: dict[str, Any] = {"kind": kind, "phase": "static" if kind == "syntax" else "runtime"}
    result["message"] = messages[kind]
    if location is not None:
        result["location"] = location
    return result


def _earliest_verified_divergence(trace: dict[str, Any], *, runtime_verified: bool) -> dict[str, Any] | None:
    """Only project a divergence explicitly certified by a runtime trace."""

    if not runtime_verified:
        return None
    raw = trace.get("earliest_divergence") or trace.get("first_divergence")
    if not isinstance(raw, dict) or raw.get("verified") is not True:
        return None
    location = _diagnostic_location(raw.get("message"), raw)
    if location is None:
        return None
    result: dict[str, Any] = {"verified": True, "location": location}
    if isinstance(raw.get("step"), int) and raw["step"] > 0:
        result["step"] = raw["step"]
    result["message"] = "The first divergence was explicitly verified by the runtime trace."
    return result


def _kind_for(trace: dict[str, Any]) -> TraceEvidenceKind:
    source = str(trace.get("source", ""))
    trace_kind = trace.get("trace_kind")
    if source in {"ai_trace", "simulated"} or trace_kind in {"illustrative", "simulated"}:
        return "illustrative"
    if trace.get("execution_verified") is True and trace_kind in {"runtime", "runtime_verified"}:
        return "runtime_verified"
    if source in {"static_ast", "static_lexical"} or trace.get("trace_kind") in {"static", "static_ast"}:
        return "static_ast"
    return "unavailable"


def _project_trace(
    *, question_id: str, question: dict[str, Any], language: str, trace: dict[str, Any]
) -> QuestionExecutionTraceResponse:
    kind = _kind_for(trace)
    verified = kind == "runtime_verified"
    steps = [_public_step(step) for step in trace.get("steps", [])]
    steps = [step for step in steps if step]
    static_evidence = _static_projection(trace, steps)
    diagnostic = None
    diagnostic_raw = trace.get("diagnostic")
    if isinstance(diagnostic_raw, dict) and diagnostic_raw.get("kind") == "syntax":
        diagnostic = _diagnostic("syntax", location=_diagnostic_location(diagnostic_raw.get("message"), diagnostic_raw))
    # A non-runtime trace must not carry fields that look like measured output.
    message = None
    if kind == "illustrative":
        message = "Illustrative path only; no program execution or output was recorded."
    elif kind == "static_ast":
        message = "Static AST landmarks only; no program execution or output was recorded."
    elif kind == "runtime_verified":
        message = "Runtime trace verified by the isolated compiler execution service."
    else:
        message = "No authoritative execution trace is available."
    trace_kind: StepEvidenceKind = {
        "runtime_verified": "runtime",
        "static_ast": "static_ast",
        "illustrative": "illustrative",
        "unavailable": "unavailable",
    }[kind]
    return QuestionExecutionTraceResponse(
        question_id=question_id,
        question_version=question.get("version"),
        language=language,
        evidence_kind=kind,
        trace_kind=trace_kind,
        source=str(trace.get("source", "unavailable")),
        execution_verified=verified,
        steps=steps,
        steps_evidence_kind="static_ast" if static_evidence["available"] else trace_kind,
        static_evidence=static_evidence,
        runtime_evidence={
            "available": verified,
            "verified": verified,
            "engine": "CodeExecutionEngine.generate_execution_trace" if verified else None,
        },
        diagnostic=diagnostic,
        earliest_divergence=_earliest_verified_divergence(trace, runtime_verified=verified),
        message=message,
        error_code=None if kind != "unavailable" else "TRACE_UNAVAILABLE",
    )


def _normalize_visible_output(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    return "\n".join(line.rstrip() for line in value.replace("\r\n", "\n").splitlines()).strip()


def _visible_expected_output(question: dict[str, Any], stdin: str) -> str | None:
    """Return an expected value only for an exact, published visible example."""

    requested = _normalize_visible_output(stdin)
    if requested is None:
        return None
    for example in question.get("examples", []):
        if not isinstance(example, dict) or "output" not in example:
            continue
        example_input = _normalize_visible_output(example.get("input"))
        if example_input is not None and example_input == requested:
            return _normalize_visible_output(example.get("output"))
    return None


def _execution_kind(result: dict[str, Any]) -> str:
    if result.get("timed_out") is True or result.get("timeout") is True:
        return "timeout"
    state = str(result.get("execution_state") or result.get("status") or "").lower()
    error = str(result.get("error") or result.get("stderr") or "").lower()
    if "timeout" in state or "timed out" in error or "time limit" in error:
        return "timeout"
    compile_error = result.get("compile_error")
    if compile_error or state in {"compile", "compilation", "compile_error"}:
        return "compilation"
    if any(token in error for token in ("compiler temporarily unavailable", "network error", "piston api", "circuit breaker", "unavailable")):
        return "unavailable"
    if result.get("success") is True:
        return "success"
    if result.get("success") is False:
        return "runtime"
    return "unavailable"


def _project_execution(
    *, question_id: str, question: dict[str, Any], language: str,
    static_trace: dict[str, Any], execution: dict[str, Any], stdin: str,
) -> QuestionExecutionTraceResponse:
    static_steps = [_public_step(step) for step in static_trace.get("steps", [])]
    static_steps = [step for step in static_steps if step]
    static_evidence = _static_projection(static_trace, static_steps)
    outcome = _execution_kind(execution)
    runtime_verified = outcome in {"success", "compilation", "runtime", "timeout"}
    diagnostic_kind = None
    if outcome == "compilation":
        diagnostic_kind = "compilation"
    elif outcome == "runtime":
        diagnostic_kind = "runtime"
    elif outcome == "timeout":
        diagnostic_kind = "timeout"
    elif outcome == "unavailable":
        diagnostic_kind = "unavailable"
    elif outcome == "success":
        expected = _visible_expected_output(question, stdin)
        actual = _normalize_visible_output(execution.get("stdout"))
        if expected is not None and actual != expected:
            diagnostic_kind = "wrong_output"

    diagnostic = _diagnostic(diagnostic_kind) if diagnostic_kind else None
    if diagnostic_kind in {"compilation", "runtime"}:
        raw_message = execution.get("compile_error") or execution.get("stderr") or execution.get("error")
        location = _diagnostic_location(raw_message)
        if location is not None:
            diagnostic["location"] = location

    runtime_evidence = {
        "available": runtime_verified,
        "verified": runtime_verified,
        "engine": "CodeExecutionEngine.execute_code" if runtime_verified else None,
        "trace_available": False,
        "evidence_type": "execution_result" if runtime_verified else None,
        "status": "completed" if outcome == "success" else outcome,
        "output_compared": diagnostic_kind == "wrong_output",
        "comparison_basis": "published_visible_example" if diagnostic_kind == "wrong_output" else None,
    }
    if outcome == "unavailable":
        return QuestionExecutionTraceResponse(
            question_id=question_id, question_version=question.get("version"), language=language,
            evidence_kind="static_ast" if static_evidence["available"] else "unavailable",
            trace_kind="static_ast" if static_evidence["available"] else "unavailable",
            source=str(static_trace.get("source", "unavailable")), execution_verified=False,
            steps=static_steps, steps_evidence_kind="static_ast" if static_evidence["available"] else "unavailable",
            static_evidence=static_evidence, runtime_evidence=runtime_evidence,
            diagnostic=diagnostic, message=diagnostic["message"] if diagnostic else "Static source evidence is available; runtime execution is unavailable.",
            error_code=_DIAGNOSTIC_CODES.get("unavailable"),
        )

    return QuestionExecutionTraceResponse(
        question_id=question_id, question_version=question.get("version"), language=language,
        evidence_kind="runtime_verified", trace_kind="runtime_result", source="code_execution_engine",
        execution_verified=True, steps=static_steps, steps_evidence_kind="static_ast" if static_evidence["available"] else "unavailable",
        static_evidence=static_evidence, runtime_evidence=runtime_evidence,
        diagnostic=diagnostic,
        earliest_divergence=_earliest_verified_divergence(execution, runtime_verified=runtime_verified),
        message=diagnostic["message"] if diagnostic else "Isolated execution completed; no visible expected output was available for comparison.",
        error_code=_DIAGNOSTIC_CODES.get(diagnostic_kind) if diagnostic_kind else None,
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

    # Always retain bounded source evidence.  This parser never executes the
    # learner's code; Python uses the real AST and the other languages use the
    # conservative lexical landmarks provided by source_analysis.
    static_trace = inspect_source(request.code, language)
    static_diagnostic = static_trace.get("diagnostic")
    if isinstance(static_diagnostic, dict) and static_diagnostic.get("kind") == "syntax":
        steps = [_public_step(step) for step in static_trace.get("steps", [])]
        return QuestionExecutionTraceResponse(
            question_id=question_id,
            question_version=question.get("version"),
            language=language,
            evidence_kind="unavailable",
            trace_kind="unavailable",
            source="static_ast",
            execution_verified=False,
            steps=[step for step in steps if step],
            steps_evidence_kind="static_ast",
            static_evidence=_static_projection(static_trace, steps),
            runtime_evidence={"available": False, "verified": False, "engine": None, "status": "not_started"},
            diagnostic=_diagnostic("syntax", location=_diagnostic_location(static_diagnostic.get("message"), static_diagnostic)),
            message="The static parser rejected the source syntax; execution was not attempted.",
            error_code=_DIAGNOSTIC_CODES["syntax"],
        )

    # The question-bound adapter must use a real isolated execution result.
    # CodeExecutionEngine may use its configured remote/local sandbox fallback,
    # but this adapter never calls its illustrative AI trace generator.
    execution = await CodeExecutionEngine(user_id="question-trace").execute_code(
        code=request.code,
        language=language,
        stdin=request.stdin,
    )
    return _project_execution(
        question_id=question_id,
        question=question,
        language=language,
        static_trace=static_trace,
        execution=execution if isinstance(execution, dict) else {},
        stdin=request.stdin,
    )
