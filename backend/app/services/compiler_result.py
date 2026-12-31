"""Normalize the existing Piston response at the provider boundary.

This adapter does not execute code, decide mastery, infer causes from error
strings, or expose a new API schema. A healthy provider can return a failed
student program; malformed/missing stage results are infrastructure failures.
"""
from math import isfinite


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
    unavailable = {"success": False, "error": "Compiler returned an incomplete execution result."}
    if not isinstance(payload, dict):
        return unavailable, False
    compile_result = payload.get("compile")
    if compile_result is not None:
        compilation = _stage(compile_result)
        if compilation is None:
            return unavailable, False
        if compilation.get("code") != 0 or compilation.get("signal"):
            return {
                "success": False, "exit_code": compilation.get("code"),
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
        "success": success, "exit_code": execution.get("code"),
        "stdout": _stdout(execution), "stderr": _stderr(execution),
        "compile_error": None, "language": language,
        "execution_time": _metric(execution.get("time")),
        "memory_usage": _metric(execution.get("memory")),
    }
    if execution.get("signal"):
        # A signal alone is not proof of an infinite loop or misconception.
        result["error"] = "Execution terminated by the runtime."
    return result, True
