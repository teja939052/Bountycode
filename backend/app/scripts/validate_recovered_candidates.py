"""Execute a bounded Python oracle pass over recovered candidate content.

This is deliberately a validation pass, not a trust transition. It uses the
existing restricted local batch runner, preserves the source expected outputs,
and records execution evidence beside each candidate. C/C++/Java remain
pending unless the native toolchain/compiler evidence is actually available.
"""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
import sys
from typing import Any, Mapping, Sequence

try:
    from app.services.local_sandbox import execute_local_python_batch
except ModuleNotFoundError:  # pragma: no cover
    backend = Path(__file__).resolve().parents[2]
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from app.services.local_sandbox import execute_local_python_batch


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run real local Python execution evidence over recovered candidates.")
    parser.add_argument("--bank", type=Path, default=Path("app/data/candidates/question_recovery_v1.json"))
    parser.add_argument("--limit", type=int, default=0, help="limit coding candidates; 0 means all emitted coding candidates")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path)
    return parser


def _arg_count(payload: Mapping[str, Any]) -> int | None:
    params = payload.get("function_params") or payload.get("parameters")
    if isinstance(params, list):
        return len(params)
    contract = payload.get("execution_contract")
    if isinstance(contract, Mapping) and isinstance(contract.get("parameters"), list):
        return len(contract["parameters"])
    return None


def _case_input(raw: Any, count: int | None) -> str | None:
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except (TypeError, ValueError):
            return None
    if count is not None and count > 1:
        if not isinstance(raw, list) or len(raw) != count:
            return None
        args = raw
    elif count == 1:
        if isinstance(raw, list) and len(raw) == 1:
            args = raw
        else:
            args = [raw]
    else:
        args = raw if isinstance(raw, list) else [raw]
    return json.dumps(args, ensure_ascii=False, separators=(",", ":"))


def _expected_text(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, bool):
        return str(value)
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _cases(payload: Mapping[str, Any]) -> tuple[list[str], list[str], str | None]:
    raw_cases = []
    for key in ("visible_test_cases", "test_cases", "testcases", "hidden_test_cases", "hidden_testcases"):
        value = payload.get(key)
        if isinstance(value, list):
            raw_cases.extend(value)
    inputs: list[str] = []
    expected: list[str] = []
    count = _arg_count(payload)
    for case in raw_cases:
        if not isinstance(case, Mapping):
            continue
        value = case.get("input")
        target = case.get("expected", case.get("expected_output"))
        if target is None or target == "computed":
            continue
        rendered = _case_input(value, count)
        if rendered is None:
            continue
        inputs.append(rendered)
        expected.append(_expected_text(target))
    language = payload.get("language")
    solution = payload.get("solution")
    if not language and isinstance(solution, Mapping):
        language = solution.get("language")
    return inputs, expected, str(language).lower() if language else None


async def _validate(candidate: dict[str, Any], semaphore: asyncio.Semaphore) -> dict[str, Any]:
    payload = candidate.get("payload") if isinstance(candidate.get("payload"), Mapping) else {}
    inputs, expected, language = _cases(payload)
    solution = payload.get("solution") if isinstance(payload.get("solution"), Mapping) else {}
    code = solution.get("code") if isinstance(solution, Mapping) else None
    function_name = payload.get("function_name") or payload.get("method_name") or ""
    evidence: dict[str, Any] = {
        "status": "pending",
        "oracle": "existing_local_sandbox",
        "cases_available": len(inputs),
        "cases_checked": 0,
        "cases_passed": 0,
        "reason": "No executable Python case contract was available.",
    }
    if language != "python":
        evidence["reason"] = "Native runtime not executed by this Python-only pass."
    elif not isinstance(code, str) or not code.strip():
        evidence["reason"] = "No solution code was present."
    elif not inputs:
        evidence["reason"] = "No structured expected-output cases were safe to execute."
    else:
        async with semaphore:
            result = await execute_local_python_batch(
                code, inputs, timeout=10, function_name=str(function_name or "")
            )
        evidence["cases_checked"] = len(result.get("results", [])) if isinstance(result, Mapping) else 0
        if not result.get("success"):
            evidence["status"] = "failed"
            evidence["reason"] = str(result.get("error") or result.get("compile_error") or "Local sandbox failed")
        elif result.get("compile_error"):
            evidence["status"] = "failed"
            evidence["reason"] = str(result["compile_error"])
        else:
            outputs = result.get("results") or []
            passed = 0
            for index, row in enumerate(outputs):
                if not isinstance(row, list) or len(row) != 2 or row[0] is not True:
                    continue
                if index < len(expected) and str(row[1]).strip() == expected[index]:
                    passed += 1
            evidence["cases_passed"] = passed
            evidence["status"] = "passed" if passed == len(expected) and len(expected) > 0 else "failed"
            evidence["reason"] = (
                "All supplied source expected outputs matched the local execution oracle."
                if evidence["status"] == "passed"
                else "At least one supplied source expected output disagreed with local execution."
            )
    candidate["execution_validation"] = evidence
    checks = candidate.setdefault("automated_validation", {}).setdefault("checks", {})
    checks["candidate_code_executed"] = evidence["status"] in {"passed", "failed"}
    runtime = candidate.setdefault("runtime_availability", {}).get("python")
    if isinstance(runtime, dict) and evidence["status"] in {"passed", "failed"}:
        runtime["runtime_evidence"] = True
        runtime["available"] = bool(
            runtime.get("contract_declared") and runtime.get("reference_evidence") and runtime.get("runtime_evidence")
        )
    if evidence["status"] == "failed" and "solution_execution_mismatch" not in candidate.setdefault("quarantine_reasons", []):
        candidate["quarantine_reasons"].append("solution_execution_mismatch")
        candidate["status"] = "QUARANTINED"
        candidate["candidate_status"] = "QUARANTINED"
    return candidate


async def _run(candidates: list[dict[str, Any]], workers: int) -> tuple[int, int, int]:
    semaphore = asyncio.Semaphore(max(1, min(int(workers), 16)))
    results = await asyncio.gather(*(_validate(candidate, semaphore) for candidate in candidates))
    checked = sum(result.get("execution_validation", {}).get("status") in {"passed", "failed"} for result in results)
    passed = sum(result.get("execution_validation", {}).get("status") == "passed" for result in results)
    failed = sum(result.get("execution_validation", {}).get("status") == "failed" for result in results)
    return checked, passed, failed


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    bank = args.bank.resolve()
    data = json.loads(bank.read_text(encoding="utf-8"))
    candidates = data.get("candidates", data.get("questions", []))
    coding = [candidate for candidate in candidates if isinstance(candidate, dict)
              and isinstance(candidate.get("payload"), Mapping)
              and candidate["payload"].get("type") == "coding"]
    if args.limit > 0:
        coding = coding[: args.limit]
    checked, passed, failed = asyncio.run(_run(coding, args.workers))
    summary = data.setdefault("summary", {})
    summary["runtime_execution_checked"] = checked
    summary["runtime_execution_passed"] = passed
    summary["runtime_execution_failed"] = failed
    summary["release_eligible"] = 0
    data["candidate_code_executed"] = checked > 0
    data["candidates"] = candidates
    data.pop("questions", None)
    output = args.output.resolve() if args.output else bank
    output.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"bank": output.as_posix(), "coding_candidates": len(coding),
                      "runtime_execution_checked": checked,
                      "runtime_execution_passed": passed,
                      "runtime_execution_failed": failed,
                      "release_eligible": 0}, sort_keys=True))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
