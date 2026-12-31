"""Formative evidence projection from the existing compiler and StaticJudge.

No mastery, diagnosis assertion, hidden tests, or raw source persistence.
Only explicit evidence is returned; reviewed diagnostic probes still decide
misconceptions in the cognitive repair protocol.
"""
import asyncio

from app.services.static_judge import StaticJudge


def execution_category(result):
    # Transport/unknown failures must take precedence over arbitrary text or
    # contradictory result fields. No guessing from submitted stdout/stderr.
    if not isinstance(result, dict) or type(result.get("success")) is not bool:
        return "infrastructure_failure"
    if result.get("outcome") in {"infrastructure_failure", "termination_unknown", "timeout",
                                  "resource_limit", "cancelled"}:
        return result["outcome"]
    if result.get("error"):
        return "execution_unavailable"
    if result.get("success") and result.get("exit_code") == 0:
        return "success"
    if not result["success"] and result.get("compile_error"):
        return "compilation_failure"
    if not result["success"] and type(result.get("exit_code")) is int and result["exit_code"] != 0:
        return "runtime_failure"
    return "execution_unavailable"


async def attach_practice_diagnostics(result, source, language):
    """Attach a safe additive DTO to practice-only responses, never to hidden grading."""
    category = execution_category(result)
    diagnostic = {"category": category, "scope": "formative_only",
                  "static_findings": [], "hypotheses": [],
                  "runtime_trace_supported": False, "mastery_eligible": False}
    if category in {"compilation_failure", "runtime_failure"}:
        try:
            analysis = await asyncio.to_thread(StaticJudge().analyze, source, language.lower())
        except (ValueError, RuntimeError, MemoryError):
            analysis = {"ast_valid": False, "syntax_capability": "unavailable"}
        diagnostic["syntax_tree_valid"] = analysis["ast_valid"]
        diagnostic["syntax_capability"] = analysis.get("syntax_capability",
            "syntax_tree" if analysis["ast_valid"] else "not_verified")
        # Only structural names and positions, never user-supplied strings.
        findings = analysis.get("ast_nodes", [])[:128]
        if language.lower() == "python" and analysis["ast_valid"]:
            findings = [{"kind": item["type"] + "_loop", "lineno": item["lineno"]}
                        for item in analysis["loops"][:128]]
        diagnostic["static_findings"] = findings
        diagnostic["next_action"] = "inspect_compiler_error"
        if any(n["kind"] in {"ARRAY_ACCESS", "subscript_expression"} for n in findings):
            # Candidate checks only; no diagnosis or specific cause is asserted.
            diagnostic["hypotheses"] = [
                {"kind": "array_bounds", "status": "unconfirmed", "probe": "Which indices are valid for the array?"},
                {"kind": "index_initialization", "status": "unconfirmed", "probe": "What is the index before the first access?"},
            ]
    elif category == "success":
        diagnostic["next_action"] = "continue_practice"
    else:
        diagnostic["next_action"] = "retry_execution"
    return {**result, "diagnostics": diagnostic}
