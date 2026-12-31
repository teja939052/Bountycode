"""Normalize the existing Piston response at the provider boundary.

This adapter does not execute code, decide mastery, infer causes from error
strings, or expose a new API schema. A healthy provider can return a failed
student program; malformed/missing stage results are infrastructure failures.
"""
from math import isfinite


# Only explicit runtime outcomes and internally consistent legacy results can
# be used by either the formative diagnostic projection or batch grader.
_UNAVAILABLE = frozenset({
    "infrastructure_failure", "termination_unknown", "timeout", "resource_limit",
    "cancelled", "execution_unavailable", "output_limit",
})


def execution_category(result):
    if not isinstance(result, dict) or type(result.get("success")) is not bool:
        return "infrastructure_failure"
    outcome = result.get("outcome")
    if outcome is not None and not isinstance(outcome, str):
        return "infrastructure_failure"
    if outcome in _UNAVAILABLE:
        return outcome if not result["success"] else "infrastructure_failure"
    if result.get("error"):
        return "execution_unavailable"
    exit_code = result.get("exit_code")
    if type(exit_code) is not int:
        return "execution_unavailable"
    compile_error = result.get("compile_error")
    if compile_error is not None and not isinstance(compile_error, str):
        return "infrastructure_failure"
    if exit_code < 0 or exit_code >= 128:
        return "termination_unknown" if not result["success"] else "infrastructure_failure"
    if result["success"]:
        category = "success" if exit_code == 0 and not compile_error else "infrastructure_failure"
    elif exit_code == 0:
        category = "infrastructure_failure"
    elif compile_error:
        category = "compilation_failure"
    else:
        category = "runtime_failure"
    if outcome is not None and outcome != category:
        return "infrastructure_failure"
    return category


def _metric(value):
    if type(value) in (int, float) and 0 <= value <= 1e15 and isfinite(value):
        return value
    return 0


def _stage(value):
    if not isinstance(value, dict):
        return None
    code = value.get("code")
    signal = value.get("signal")
    if type(code) is not int and not (code is None and isinstance(signal, str) and signal):
        return None
    if signal is not None and not isinstance(signal, str):
        return None
    for key in ("stdout", "stderr", "output"):
        if value.get(key) is not None and not isinstance(value[key], str):
            return None
    return value


def _stdout(stage):
    return (stage.get("stdout") if stage.get("stdout") is not None else stage.get("output") or "").strip()


def _stderr(stage):
    return (stage.get("stderr") or "").strip()


def normalize_piston_response(payload, language):
    """Return (legacy response, provider_healthy), not a student diagnosis."""
    unavailable = {"success": False, "outcome": "infrastructure_failure",
                   "error": "Compiler returned an incomplete execution result."}
    if not isinstance(payload, dict):
        return unavailable, False
    compile_result = payload.get("compile")
    if compile_result is not None:
        compilation = _stage(compile_result)
        if compilation is None:
            return unavailable, False
        if compilation.get("signal") or compilation["code"] < 0 or compilation["code"] >= 128:
            return {"success": False, "outcome": "termination_unknown",
                    "error": "Compilation terminated by the runtime.", "language": language}, True
        if compilation.get("code") != 0:
            return {
                "success": False, "outcome": "compilation_failure", "exit_code": compilation.get("code"),
                "stdout": "", "stderr": _stderr(compilation),
                "compile_error": _stderr(compilation) or _stdout(compilation) or "Compilation failed.",
                "language": language, "execution_time": _metric(compilation.get("time")),
                "memory_usage": _metric(compilation.get("memory")),
            }, True
    execution = _stage(payload.get("run"))
    if execution is None:
        return unavailable, False
    success = execution.get("code") == 0 and not execution.get("signal")
    result = {
        "success": success, "outcome": "success" if success else "runtime_failure", "exit_code": execution.get("code"),
        "stdout": _stdout(execution), "stderr": _stderr(execution),
        "compile_error": None, "language": language,
        "grading_eligible": isinstance(execution.get("stdout"), str),
        "execution_time": _metric(execution.get("time")),
        "memory_usage": _metric(execution.get("memory")),
    }
    if execution.get("signal") or execution["code"] < 0 or execution["code"] >= 128:
        # A signal alone is not proof of an infinite loop or misconception.
        result["error"] = "Execution terminated by the runtime."
        result["outcome"] = "termination_unknown"
    return result, True


def case_projection(index, case, execution, normalize):
    """Project a completed case, or None when a grade cannot be trusted.

    Provider/transport errors (including ambiguous termination) must not be
    assigned a score. Do not copy provider error text into hidden case DTOs.
    """
    category = execution_category(execution)
    if category == "success":
        if not isinstance(execution.get("stdout"), str) or execution.get("grading_eligible") is False:
            return None
        actual = normalize(execution["stdout"])
        passed = actual == normalize(case.get("expected", case.get("expected_output", "")))
        error = None
    elif category in {"compilation_failure", "runtime_failure"}:
        if execution.get("grading_eligible") is False:
            return None
        actual = ""
        passed = False
        error = "Compilation failed." if category == "compilation_failure" else "Runtime failed."
    else:
        return None
    hidden = bool(case.get("is_hidden", False))
    return {
        "test_case_index": index + 1, "passed": passed, "is_hidden": hidden,
        "input": "[HIDDEN]" if hidden else case.get("input", ""),
        "expected": "[HIDDEN]" if hidden else case.get("expected", case.get("expected_output", "")),
        "actual": "[HIDDEN]" if hidden else actual,
        "error": "Execution failed on hidden case." if hidden and error else error,
        "execution_time": 0 if hidden else _metric(execution.get("execution_time")),
    }


def aggregate_cases(results, total):
    """Only complete authoritative case results may receive a numeric score."""
    if total <= 0 or len(results) != total or any(row is None for row in results):
        return {"success": False, "all_passed": False, "total_count": total,
                "error": "Grading unavailable; no score recorded. Please retry."}
    passed = sum(row["passed"] is True for row in results)
    return {
        "success": True, "all_passed": passed == total, "passed_count": passed,
        "total_count": total, "score": round(passed / total * 100, 1),
        "summary": f"{passed}/{total} Test Cases Passed", "results": results,
    }
