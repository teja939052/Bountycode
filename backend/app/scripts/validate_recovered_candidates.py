"""Produce deterministic execution evidence for recovered coding candidates.

This script is an evidence pass, never a trust transition. It uses the
canonical compiler-contract normalizer before execution, keeps function/class
contracts distinct from stdin/stdout contracts, and records why a candidate
could not be executed. A matching source expected output is still only
unverified source evidence; it never promotes a question.
"""

from __future__ import annotations

import argparse
import asyncio
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import shutil
import tempfile
import sys
from typing import Any, Awaitable, Callable, Mapping, Sequence

try:
    from app.services.compiler_contracts import (
        CompilerContractError,
        NormalizedCompilerContract,
        NormalizedTestCase,
        normalize_contract,
        normalize_test_cases,
        prepare_execution,
    )
    from app.services.local_sandbox import execute_local_python_batch
except ModuleNotFoundError:  # pragma: no cover
    backend = Path(__file__).resolve().parents[2]
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from app.services.compiler_contracts import (
        CompilerContractError,
        NormalizedCompilerContract,
        NormalizedTestCase,
        normalize_contract,
        normalize_test_cases,
        prepare_execution,
    )
    from app.services.local_sandbox import execute_local_python_batch


SUPPORTED_LANGUAGES = frozenset({"c", "cpp", "python", "java"})
LANGUAGE_ALIASES = {"c++": "cpp", "cxx": "cpp", "py": "python"}
RUNTIME_TOOLS = {
    "c": ("gcc",),
    "cpp": ("g++",),
    "java": ("javac", "java"),
}

Executor = Callable[..., Awaitable[Mapping[str, Any]]]


@dataclass(frozen=True)
class CaseClassification:
    """Safe preflight output; no input/expected/output values are copied."""

    language: str | None
    contract: NormalizedCompilerContract | None
    normalized_cases: tuple[NormalizedTestCase, ...]
    pending_reason_codes: tuple[str, ...]
    pending_reasons: tuple[str, ...]
    details: tuple[dict[str, Any], ...]

    @property
    def ready(self) -> bool:
        return not self.pending_reason_codes and bool(self.normalized_cases)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run deterministic execution evidence over recovered coding candidates."
    )
    parser.add_argument(
        "--bank",
        type=Path,
        default=Path("app/data/candidates/question_recovery_v1.json"),
        help="candidate bank JSON file; updated only when --output is omitted",
    )
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=int, default=10)
    parser.add_argument("--output", type=Path)
    return parser


def _language(payload: Mapping[str, Any]) -> str | None:
    value = payload.get("language")
    solution = payload.get("solution")
    if value is None and isinstance(solution, Mapping):
        value = solution.get("language")
    if not isinstance(value, str) or not value.strip():
        return None
    normalized = value.strip().lower()
    return LANGUAGE_ALIASES.get(normalized, normalized)


def _contract_document(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Expose known legacy case aliases without mutating the payload."""

    document = dict(payload)
    if "visible_test_cases" not in document and "visible_cases" not in document:
        if "testcases" in document:
            document["visible_test_cases"] = document["testcases"]
    if "hidden_test_cases" not in document and "hidden_testcases" not in document:
        if "hidden_testcases" in document:
            document["hidden_test_cases"] = document["hidden_testcases"]
    return document


def _raw_case_buckets(document: Mapping[str, Any]) -> list[tuple[str, Any]]:
    if "test_cases" in document:
        raw = document.get("test_cases")
        return [("combined", case) for case in raw] if isinstance(raw, list) else [("combined", raw)]
    visible_key = "visible_test_cases" if "visible_test_cases" in document else "visible_cases"
    hidden_key = "hidden_test_cases" if "hidden_test_cases" in document else "hidden_testcases"
    buckets: list[tuple[str, Any]] = []
    visible, hidden = document.get(visible_key), document.get(hidden_key)
    if isinstance(visible, list):
        buckets.extend(("visible", case) for case in visible)
    elif visible is not None:
        buckets.append(("visible", visible))
    if isinstance(hidden, list):
        buckets.extend(("hidden", case) for case in hidden)
    elif hidden is not None:
        buckets.append(("hidden", hidden))
    return buckets


def _raw_case_detail(index: int, bucket: str, case: Any) -> dict[str, Any]:
    detail: dict[str, Any] = {
        "index": index,
        "visibility": bucket,
        "status": "ready",
        "reason_code": None,
    }
    if bucket == "combined":
        if not isinstance(case, Mapping):
            detail.update(status="pending", reason_code="malformed_case")
            return detail
        visibility = case.get("is_hidden")
        if type(visibility) is not bool:
            detail.update(status="pending", reason_code="missing_case_visibility")
            return detail
        detail["visibility"] = "hidden" if visibility else "visible"
    if not isinstance(case, Mapping):
        detail.update(status="pending", reason_code="malformed_case")
        return detail
    if "input" not in case:
        detail.update(status="pending", reason_code="missing_case_input")
        return detail
    if not isinstance(case["input"], str):
        detail.update(status="pending", reason_code="case_input_not_string")
        return detail
    has_expected = "expected" in case
    has_expected_output = "expected_output" in case
    if has_expected and has_expected_output and case["expected"] != case["expected_output"]:
        detail.update(status="pending", reason_code="conflicting_expected_output")
        return detail
    if not has_expected and not has_expected_output:
        detail.update(status="pending", reason_code="missing_expected_output")
        return detail
    expected = case.get("expected", case.get("expected_output"))
    if not isinstance(expected, str):
        detail.update(status="pending", reason_code="expected_output_not_string")
        return detail
    if expected.strip().lower() == "computed":
        detail.update(status="pending", reason_code="computed_expected_output")
    return detail


def _reason_message(code: str, *, error: str | None = None) -> str:
    messages = {
        "missing_language": "No C, C++, Python, or Java language was declared.",
        "unsupported_language": "The candidate declares a language outside the four supported compiler languages.",
        "invalid_compiler_contract": "The compiler contract is malformed and was not downgraded to stdin/stdout.",
        "no_test_cases": "No explicit visible/hidden grading cases were supplied.",
        "invalid_test_case_contract": "The grading cases do not satisfy the canonical contract, including the hidden-case requirement.",
        "malformed_case": "At least one grading case is not an object.",
        "missing_case_visibility": "Combined grading cases require an explicit boolean visibility flag.",
        "missing_case_input": "At least one grading case has no input.",
        "case_input_not_string": "Grading input must be a string at the executor boundary.",
        "conflicting_expected_output": "A grading case contains conflicting expected and expected_output values.",
        "missing_expected_output": "At least one grading case has no expected output.",
        "expected_output_not_string": "Expected output must be a string under the canonical compiler contract.",
        "computed_expected_output": "Expected output is computed or placeholder text, so no correctness oracle exists.",
        "missing_solution_code": "No executable reference solution code was supplied.",
        "non_coding_payload": "The selected coding domain contains a non-coding payload; compiler validation is not applicable.",
        "solution_contract_mismatch": "The reference solution cannot be adapted without changing its declared contract.",
        "native_runtime_unavailable": "The required native compiler/runtime is not available in this environment.",
        "native_validator_not_configured": "Native toolchains may exist, but this validator only executes the isolated Python oracle.",
        "executor_invalid_result": "The execution oracle returned an invalid result envelope.",
        "executor_error": "The execution oracle failed before producing complete case evidence.",
        "compile_error": "The reference solution did not compile in the execution oracle.",
        "case_execution_error": "At least one grading case raised an execution error.",
        "output_mismatch": "At least one unverified source expected output disagreed with local execution.",
    }
    message = messages.get(code, code)
    return f"{message} ({error})" if error else message


def classify_cases(payload: Mapping[str, Any]) -> CaseClassification:
    """Classify a payload without executing it or mutating its content."""

    language = _language(payload)
    document = _contract_document(payload)
    details = tuple(
        _raw_case_detail(index, bucket, case)
        for index, (bucket, case) in enumerate(_raw_case_buckets(document), start=1)
    )
    codes: list[str] = []
    if language is None:
        codes.append("missing_language")
    elif language not in SUPPORTED_LANGUAGES:
        codes.append("unsupported_language")
    if not details:
        codes.append("no_test_cases")
    else:
        codes.extend(
            detail["reason_code"]
            for detail in details
            if detail.get("status") == "pending" and detail.get("reason_code")
        )

    contract: NormalizedCompilerContract | None = None
    normalized: tuple[NormalizedTestCase, ...] = ()
    if not codes and language is not None:
        try:
            contract = normalize_contract(document, language)
        except CompilerContractError:
            codes.append("invalid_compiler_contract")
    if not codes and contract is not None:
        try:
            normalized = tuple(normalize_test_cases(document, contract))
        except CompilerContractError:
            codes.append("invalid_test_case_contract")

    unique_codes: list[str] = []
    for code in codes:
        if code not in unique_codes:
            unique_codes.append(code)
    return CaseClassification(
        language=language,
        contract=contract,
        normalized_cases=normalized,
        pending_reason_codes=tuple(unique_codes),
        pending_reasons=tuple(_reason_message(code) for code in unique_codes),
        details=details,
    )


def _classification_dict(classification: CaseClassification) -> dict[str, Any]:
    counts = Counter(detail.get("status", "unknown") for detail in classification.details)
    return {
        "total": len(classification.details),
        "ready": counts.get("ready", 0),
        "pending": counts.get("pending", 0),
        "by_status": dict(sorted(counts.items())),
        "details": [dict(detail) for detail in classification.details],
    }


def _runtime_pending_reason(language: str) -> str:
    tools = RUNTIME_TOOLS.get(language, ())
    if tools and any(shutil.which(tool) is None for tool in tools):
        return "native_runtime_unavailable"
    return ""


async def _communicate_process(
    command: Sequence[str],
    *,
    cwd: Path,
    stdin: str = "",
    timeout: int,
) -> tuple[int, str, str, str | None]:
    """Run one bounded native process and return stdout/stderr or a safe error."""

    try:
        process = await asyncio.create_subprocess_exec(
            *command,
            cwd=str(cwd),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except (OSError, ValueError) as exc:
        return -1, "", "", f"process_start_failed:{exc}"
    try:
        stdout, stderr = await asyncio.wait_for(
            process.communicate(stdin.encode("utf-8")), timeout=max(1, int(timeout))
        )
    except asyncio.TimeoutError:
        process.kill()
        await process.wait()
        return -1, "", "", "timeout"
    return (
        process.returncode or 0,
        stdout.decode("utf-8", errors="replace").strip(),
        stderr.decode("utf-8", errors="replace").strip(),
        None,
    )


async def execute_native_batch(
    source_code: str,
    language: str,
    inputs: Sequence[str],
    *,
    timeout: int = 10,
) -> dict[str, Any]:
    """Compile once and execute every prepared case in an isolated temp dir.

    ``prepare_execution`` has already produced the contract-preserving wrapper,
    so this runner never changes a function/class problem into stdin/stdout. It
    returns the same small result envelope as the Python oracle and never
    includes expected values or hidden case contents in the result.
    """

    normalized = LANGUAGE_ALIASES.get(language.strip().lower(), language.strip().lower())
    if normalized not in {"c", "cpp", "java"}:
        return {"success": False, "error": "native language required"}
    extension = {"c": "c", "cpp": "cpp", "java": "java"}[normalized]
    with tempfile.TemporaryDirectory(prefix="bountycode-question-cert-") as raw_dir:
        directory = Path(raw_dir)
        source_path = directory / f"Main.{extension}"
        source_path.write_text(source_code, encoding="utf-8", newline="\n")
        if normalized == "c":
            artifact = directory / "question_runner"
            compile_command = ["gcc", "-std=c11", "-O2", "-pipe", source_path.name, "-o", artifact.name]
            run_command = [str(artifact)]
        elif normalized == "cpp":
            artifact = directory / "question_runner"
            compile_command = ["g++", "-std=c++17", "-O2", "-pipe", source_path.name, "-o", artifact.name]
            run_command = [str(artifact)]
        else:
            compile_command = ["javac", "-encoding", "UTF-8", source_path.name]
            run_command = ["java", "-cp", str(directory), "Main"]

        compile_code, _, compile_stderr, compile_error = await _communicate_process(
            compile_command, cwd=directory, timeout=timeout
        )
        if compile_error or compile_code != 0:
            return {
                "success": False,
                "compile_error": compile_error or compile_stderr or "native compilation failed",
                "language": normalized,
            }

        results: list[list[Any]] = []
        for case_input in inputs:
            exit_code, stdout, stderr, error = await _communicate_process(
                run_command, cwd=directory, stdin=case_input, timeout=timeout
            )
            if error or exit_code != 0:
                results.append([False, error or stderr or f"native process exited with {exit_code}"])
            else:
                results.append([True, stdout])
        return {
            "success": all(row[0] is True for row in results),
            "results": results,
            "language": normalized,
            "source": "isolated_native_toolchain",
        }


def _solution(payload: Mapping[str, Any]) -> str | None:
    solution = payload.get("solution")
    if not isinstance(solution, Mapping):
        return None
    code = solution.get("code")
    return code if isinstance(code, str) and code.strip() else None


def _evidence_base(classification: CaseClassification) -> dict[str, Any]:
    return {
        "oracle": "existing_local_sandbox",
        "expected_output_source": "recovered_payload_unverified",
        "independent_correctness_verified": False,
        "language": classification.language,
        "contract": classification.contract.as_dict() if classification.contract else None,
        "case_classification": _classification_dict(classification),
        "cases_available": len(classification.normalized_cases),
        "cases_checked": 0,
        "cases_passed": 0,
        "pending_reason_codes": list(classification.pending_reason_codes),
        "pending_reasons": list(classification.pending_reasons),
    }


def _apply_execution_result(
    evidence: dict[str, Any],
    result: Mapping[str, Any],
    prepared: Any,
) -> None:
    """Convert an executor envelope into authoritative per-case counts."""

    if result.get("compile_error"):
        error = str(result.get("compile_error"))
        evidence.update(status="failed", failure_reason_code="compile_error", reason=_reason_message("compile_error", error=error))
        return
    if result.get("success") is not True:
        error = str(result.get("error") or "unknown execution error")
        evidence.update(status="failed", failure_reason_code="executor_error", reason=_reason_message("executor_error", error=error))
        return
    outputs = result.get("results")
    if not isinstance(outputs, list):
        evidence.update(status="failed", failure_reason_code="executor_invalid_result", reason=_reason_message("executor_invalid_result"))
        return
    expected_cases = prepared.test_cases
    evidence["cases_checked"] = len(outputs)
    case_results: list[dict[str, Any]] = []
    passed = 0
    failure_code: str | None = None
    for index, (row, expected_case) in enumerate(zip(outputs, expected_cases), start=1):
        detail = {
            "index": index,
            "visibility": "hidden" if expected_case.is_hidden else "visible",
            "status": "failed",
        }
        if not isinstance(row, list) or len(row) != 2 or row[0] is not True:
            detail["status"] = "error"
            failure_code = failure_code or "case_execution_error"
        elif str(row[1]).strip() == expected_case.expected.strip():
            detail["status"] = "passed"
            passed += 1
        else:
            failure_code = failure_code or "output_mismatch"
        case_results.append(detail)
    if len(outputs) != len(expected_cases):
        failure_code = failure_code or "executor_error"
    evidence["case_results"] = case_results
    evidence["cases_passed"] = passed
    if failure_code is None and len(outputs) == len(expected_cases):
        evidence.update(
            status="passed",
            reason="All supplied expected outputs matched isolated execution; this remains unverified source evidence.",
        )
    else:
        evidence.update(
            status="failed",
            failure_reason_code=failure_code or "executor_error",
            reason=_reason_message(failure_code or "executor_error"),
        )


def _set_runtime_evidence(candidate: dict[str, Any], status: str) -> None:
    runtime = candidate.setdefault("runtime_availability", {})
    if not isinstance(runtime, dict):
        return
    language = (candidate.get("execution_validation") or {}).get("language")
    entry = runtime.get(language) if isinstance(language, str) else None
    if isinstance(entry, dict):
        entry["runtime_evidence"] = status in {"passed", "failed"}
        entry["validator"] = "validate_recovered_candidates"
        entry["available"] = bool(
            entry.get("contract_declared")
            and entry.get("reference_evidence")
            and entry.get("runtime_evidence")
        )


def _quarantine_execution_failure(candidate: dict[str, Any], code: str) -> None:
    reasons = candidate.setdefault("quarantine_reasons", [])
    if not isinstance(reasons, list):
        reasons = []
        candidate["quarantine_reasons"] = reasons
    reason = "solution_execution_mismatch" if code == "output_mismatch" else "solution_execution_failed"
    if reason not in reasons:
        reasons.append(reason)
    candidate["status"] = "QUARANTINED"
    candidate["candidate_status"] = "QUARANTINED"


async def _validate_candidate(
    candidate: dict[str, Any],
    semaphore: asyncio.Semaphore,
    *,
    executor: Executor = execute_local_python_batch,
    timeout: int = 10,
) -> dict[str, Any]:
    payload = candidate.get("payload") if isinstance(candidate.get("payload"), Mapping) else {}
    classification = classify_cases(payload)
    evidence = _evidence_base(classification)
    evidence.update(status="pending", reason="")
    if str(payload.get("type") or "").strip().lower() != "coding":
        evidence["pending_reason_codes"] = ["non_coding_payload"]
        evidence["pending_reasons"] = [_reason_message("non_coding_payload")]
        evidence["reason"] = evidence["pending_reasons"][0]
        candidate["execution_validation"] = evidence
        candidate["release_eligible"] = False
        return candidate
    code = _solution(payload)
    pending_codes = list(evidence["pending_reason_codes"])
    pending_reasons = list(evidence["pending_reasons"])
    if code is None:
        pending_codes.append("missing_solution_code")
        pending_reasons.append(_reason_message("missing_solution_code"))
    if pending_codes:
        evidence["pending_reason_codes"] = list(dict.fromkeys(pending_codes))
        evidence["pending_reasons"] = list(dict.fromkeys(pending_reasons))
        evidence["reason"] = "; ".join(evidence["pending_reasons"])
    elif classification.contract is None:
        evidence["pending_reason_codes"] = ["invalid_compiler_contract"]
        evidence["pending_reasons"] = [_reason_message("invalid_compiler_contract")]
        evidence["reason"] = evidence["pending_reasons"][0]
    else:
        try:
            prepared = prepare_execution(code, classification.contract, classification.normalized_cases)
        except CompilerContractError as exc:
            evidence["pending_reason_codes"] = ["solution_contract_mismatch"]
            evidence["pending_reasons"] = [_reason_message("solution_contract_mismatch", error=str(exc))]
            evidence["reason"] = evidence["pending_reasons"][0]
        else:
            language = classification.language or ""
            if language != "python":
                runtime_reason = _runtime_pending_reason(language)
                if runtime_reason:
                    evidence["pending_reason_codes"] = [runtime_reason]
                    evidence["pending_reasons"] = [_reason_message(runtime_reason)]
                    evidence["reason"] = evidence["pending_reasons"][0]
                else:
                    async with semaphore:
                        result = await execute_native_batch(
                            prepared.source_code,
                            language,
                            [case.input for case in prepared.test_cases],
                            timeout=timeout,
                        )
                    if isinstance(result, Mapping):
                        _apply_execution_result(evidence, result, prepared)
                    else:
                        evidence.update(
                            status="failed",
                            failure_reason_code="executor_invalid_result",
                            reason=_reason_message("executor_invalid_result"),
                        )
            else:
                if classification.contract.is_stdio:
                    runner_source, function_name = prepared.source_code, ""
                elif (
                    classification.contract.kind == "function"
                    and classification.contract.entrypoint is not None
                    and classification.contract.entrypoint.receiver == "free"
                ):
                    runner_source, function_name = code, classification.contract.entrypoint.name
                else:
                    # The canonical adapter preserves class/static semantics. An
                    # empty function name forces program mode in the batch runner.
                    runner_source, function_name = prepared.source_code, ""
                async with semaphore:
                    result = await executor(
                        runner_source,
                        [case.input for case in prepared.test_cases],
                        timeout=timeout,
                        function_name=function_name,
                    )
                if isinstance(result, Mapping):
                    _apply_execution_result(evidence, result, prepared)
                else:
                    evidence.update(
                        status="failed",
                        failure_reason_code="executor_invalid_result",
                        reason=_reason_message("executor_invalid_result"),
                    )

    candidate["execution_validation"] = evidence
    checks = candidate.setdefault("automated_validation", {}).setdefault("checks", {})
    checks["candidate_code_executed"] = evidence["status"] in {"passed", "failed"}
    _set_runtime_evidence(candidate, evidence["status"])
    # Evidence can never make an unverified candidate releaseable.
    candidate["release_eligible"] = False
    if evidence["status"] == "failed":
        _quarantine_execution_failure(candidate, str(evidence.get("failure_reason_code", "executor_error")))
    return candidate


class RecoveredCandidateValidator:
    """Reusable bounded validator for one candidate or a whole bank."""

    def __init__(self, *, executor: Executor = execute_local_python_batch, timeout: int = 10) -> None:
        self.executor = executor
        self.timeout = max(1, int(timeout or 10))

    async def validate_candidate(
        self, candidate: dict[str, Any], semaphore: asyncio.Semaphore | None = None
    ) -> dict[str, Any]:
        return await _validate_candidate(
            candidate,
            semaphore or asyncio.Semaphore(1),
            executor=self.executor,
            timeout=self.timeout,
        )

    async def validate_candidates(
        self, candidates: Sequence[dict[str, Any]], *, workers: int = 4
    ) -> dict[str, Any]:
        semaphore = asyncio.Semaphore(max(1, min(int(workers or 1), 16)))
        results = await asyncio.gather(
            *(self.validate_candidate(candidate, semaphore) for candidate in candidates)
        )
        status_counts = Counter(
            result.get("execution_validation", {}).get("status", "missing")
            for result in results
        )
        reason_counts = Counter(
            code
            for result in results
            for code in result.get("execution_validation", {}).get("pending_reason_codes", [])
        )
        return {
            "candidates": list(results),
            "status_counts": dict(sorted(status_counts.items())),
            "pending_reason_counts": dict(sorted(reason_counts.items())),
            "checked": status_counts.get("passed", 0) + status_counts.get("failed", 0),
            "passed": status_counts.get("passed", 0),
            "failed": status_counts.get("failed", 0),
            "pending": status_counts.get("pending", 0),
        }


async def _validate(candidate: dict[str, Any], semaphore: asyncio.Semaphore) -> dict[str, Any]:
    """Compatibility wrapper for callers of the original script API."""

    return await _validate_candidate(candidate, semaphore)


async def _run(candidates: list[dict[str, Any]], workers: int, timeout: int = 10) -> tuple[int, int, int]:
    result = await RecoveredCandidateValidator(timeout=timeout).validate_candidates(
        candidates, workers=workers
    )
    return result["checked"], result["passed"], result["failed"]


def _load_candidates(data: Mapping[str, Any]) -> list[dict[str, Any]]:
    raw = data.get("candidates", data.get("questions", []))
    return [candidate for candidate in raw if isinstance(candidate, dict)] if isinstance(raw, list) else []


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    bank = args.bank.resolve()
    data = json.loads(bank.read_text(encoding="utf-8"))
    candidates = _load_candidates(data)
    coding = [
        candidate
        for candidate in candidates
        if candidate.get("domain") == "coding"
        or (
            isinstance(candidate.get("payload"), Mapping)
            and candidate["payload"].get("type") == "coding"
        )
    ]
    if args.limit > 0:
        coding = coding[: args.limit]
    checked, passed, failed = asyncio.run(_run(coding, args.workers, args.timeout))
    pending = len(coding) - checked
    summary = data.setdefault("summary", {})
    summary["runtime_execution_checked"] = checked
    summary["runtime_execution_passed"] = passed
    summary["runtime_execution_failed"] = failed
    summary["runtime_execution_pending"] = pending
    summary["release_eligible"] = 0
    data["candidate_code_executed"] = checked > 0
    data["candidates"] = candidates
    data.pop("questions", None)
    output = args.output.resolve() if args.output else bank
    output.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "bank": output.as_posix(),
        "coding_candidates": len(coding),
        "runtime_execution_checked": checked,
        "runtime_execution_passed": passed,
        "runtime_execution_failed": failed,
        "runtime_execution_pending": pending,
        "release_eligible": 0,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
