"""Evidence-only compiler certification for materialized coding questions.

The service reuses the repository's compiler contract normalizer and isolated
Python/native harnesses. It emits only identity, digest, contract metadata, and
opaque case outcomes; it never emits question content, answers, hidden tests,
source code, or trust transitions.
"""

from __future__ import annotations

import asyncio
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import sys
from typing import Any, Awaitable, Callable, Iterable, Mapping, Sequence

from app.scripts.validate_recovered_candidates import (
    CaseClassification,
    classify_cases,
    execute_native_batch,
)
from app.services.compiler_contracts import (
    CompilerContractError,
    PreparedExecution,
    prepare_execution,
)
from app.services.local_sandbox import execute_local_python_batch
from app.services.question_release_readiness import load_materialized_candidates


SERVICE_VERSION = "question-compiler-certification.v1"
ARTIFACT_VERSION = "question-compiler-certification-artifact.v1"
SUPPORTED_LANGUAGES = frozenset({"c", "cpp", "python", "java"})
RUNTIME_TOOLS = {"c": ("gcc",), "cpp": ("g++",), "python": ("python",), "java": ("javac", "java")}
_ALIASES = {"c++": "cpp", "cxx": "cpp", "py": "python"}
_STATUSES = ("passed", "failed", "pending")

PythonExecutor = Callable[..., Awaitable[Mapping[str, Any]]]
NativeExecutor = Callable[..., Awaitable[Mapping[str, Any]]]
RuntimeChecker = Callable[[str], Mapping[str, Any]]


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _payload(candidate: Mapping[str, Any]) -> Mapping[str, Any]:
    value = candidate.get("payload")
    return value if isinstance(value, Mapping) else {}


def payload_digest(payload: Mapping[str, Any]) -> str:
    encoded = json.dumps(
        dict(payload), sort_keys=True, separators=(",", ":"),
        ensure_ascii=False, allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def is_compiler_applicable(candidate: Mapping[str, Any]) -> bool:
    payload = _payload(candidate)
    return (
        _text(payload.get("type") or payload.get("question_type")).lower() == "coding"
        or _text(candidate.get("domain")).lower() == "coding"
    )


def select_compiler_questions(candidates: Iterable[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    return [candidate for candidate in candidates if is_compiler_applicable(candidate)]


def source_question_identity(candidate: Mapping[str, Any]) -> dict[str, Any]:
    source_evidence = candidate.get("source_evidence")
    source_record = source_evidence.get("record") if isinstance(source_evidence, Mapping) else None
    return {
        "candidate_id": candidate.get("candidate_id"),
        "question_id": _payload(candidate).get("id"),
        "domain": candidate.get("domain"),
        "source_bank_path": candidate.get("source_bank_path"),
        "source_record_sha256": candidate.get("record_sha256") or (
            source_record.get("source_file_sha256") if isinstance(source_record, Mapping) else None
        ),
    }


def evidence_binding(candidate: Mapping[str, Any], evidence: Mapping[str, Any]) -> tuple[bool, str]:
    identity = source_question_identity(candidate)
    try:
        current = payload_digest(_payload(candidate))
    except (TypeError, ValueError):
        return False, "current_payload_digest_unavailable"
    if evidence.get("source_question_identity") != identity:
        return False, "source_question_identity_mismatch"
    if evidence.get("candidate_id") != identity.get("candidate_id"):
        return False, "candidate_identity_mismatch"
    if evidence.get("question_id") != identity.get("question_id"):
        return False, "question_identity_mismatch"
    if evidence.get("payload_sha256") != current or evidence.get("current_payload_sha256") != current:
        return False, "payload_digest_mismatch"
    return True, "exact_current_payload_and_source_identity"


def is_evidence_bound(candidate: Mapping[str, Any], evidence: Mapping[str, Any]) -> bool:
    return evidence_binding(candidate, evidence)[0]


def runtime_availability(language: str) -> dict[str, Any]:
    normalized = _ALIASES.get(_text(language).lower(), _text(language).lower())
    required = RUNTIME_TOOLS.get(normalized, ())
    if normalized == "python":
        available = Path(sys.executable).is_file()
        return {"language": normalized, "available": available, "required_tools": list(required), "missing_tools": [] if available else ["python"]}
    paths = {tool: shutil.which(tool) for tool in required}
    missing = [tool for tool, path in paths.items() if path is None]
    return {"language": normalized, "available": bool(required) and not missing, "required_tools": list(required), "missing_tools": missing}


def _solution_code(payload: Mapping[str, Any]) -> str | None:
    for key in ("solution", "reference_solution"):
        value = payload.get(key)
        if isinstance(value, Mapping):
            code = value.get("code")
            if isinstance(code, str) and code.strip():
                return code
        elif isinstance(value, str) and value.strip():
            return value
    return None


def _prepare_document(payload: Mapping[str, Any]) -> dict[str, Any]:
    document = dict(payload)
    # Materialized legacy coding rows use test_cases for visible cases and a
    # separate hidden_test_cases bucket. Adapt only this unambiguous split form;
    # explicitly tagged combined cases remain subject to the canonical validator.
    hidden_present = any(key in document for key in ("hidden_test_cases", "hidden_testcases"))
    combined = document.get("test_cases")
    if isinstance(combined, list) and hidden_present and all(
        isinstance(case, Mapping) and type(case.get("is_hidden")) is not bool for case in combined
    ) and not any(key in document for key in ("visible_test_cases", "visible_cases")):
        document["visible_test_cases"] = combined
        document.pop("test_cases", None)
    if "visible_test_cases" not in document and "visible_cases" not in document and "testcases" in document:
        document["visible_test_cases"] = document["testcases"]
    if "hidden_test_cases" not in document and "hidden_testcases" in document:
        document["hidden_test_cases"] = document["hidden_testcases"]
    return document


def _reason(code: str) -> str:
    return {
        "missing_solution_code": "No executable reference solution code was supplied.",
        "source_question_identity_missing": "Candidate and question identities are required for bound evidence.",
        "payload_digest_unavailable": "The current payload could not be canonically hashed.",
        "compiler_contract_prepare_failed": "The reference solution could not be prepared under its declared compiler contract.",
        "native_runtime_unavailable": "The required native compiler/runtime is not available in this environment.",
        "executor_invalid_result": "The compiler harness returned an invalid result envelope.",
        "executor_error": "The isolated compiler harness failed before complete case evidence was produced.",
        "compile_error": "The reference solution did not compile in the isolated runtime.",
        "case_execution_error": "At least one grading case raised an execution error.",
        "output_mismatch": "At least one supplied expected output disagreed with isolated execution.",
        "runtime_timeout": "The isolated runtime timed out before complete case evidence was produced.",
    }.get(code, code)


def _unique(values: Iterable[str]) -> list[str]:
    return list(dict.fromkeys(value for value in values if value))


def _record(candidate: Mapping[str, Any], digest: str | None, classification: CaseClassification) -> dict[str, Any]:
    identity = source_question_identity(candidate)
    contract = classification.contract
    language = classification.language or ""
    return {
        "certification_version": SERVICE_VERSION,
        "candidate_id": identity.get("candidate_id"),
        "question_id": identity.get("question_id"),
        "source_question_identity": identity,
        "payload_sha256": digest,
        "content_digest": digest,
        "current_payload_sha256": digest,
        "language": classification.language,
        "contract": contract.as_dict() if contract else None,
        "contract_kind": contract.kind if contract else None,
        "cases_available": len(classification.normalized_cases),
        "cases_checked": 0,
        "cases_passed": 0,
        "score": None,
        "case_results": [],
        "status": "pending",
        "pending_reason_codes": [],
        "pending_reasons": [],
        "failure_reason_code": None,
        "runtime": runtime_availability(language),
        "expected_output_source": "materialized_payload_unverified",
        "independent_correctness_verified": False,
        "trust_status": "UNVERIFIED",
        "serving_status": "QUARANTINED",
        "promotion_allowed": False,
        "release_eligible": False,
    }


def _pending(record: dict[str, Any], codes: Iterable[str]) -> dict[str, Any]:
    codes = _unique(codes)
    record.update(status="pending", pending_reason_codes=codes, pending_reasons=[_reason(code) for code in codes])
    return record


def _failed(record: dict[str, Any], code: str) -> dict[str, Any]:
    record.update(status="failed", failure_reason_code=code)
    return record


def _apply_result(record: dict[str, Any], result: Mapping[str, Any], prepared: PreparedExecution) -> dict[str, Any]:
    if result.get("compile_error"):
        return _failed(record, "compile_error")
    raw = result.get("results")
    if not isinstance(raw, list):
        return _failed(record, "executor_invalid_result")
    cases = prepared.test_cases
    usable = raw[: len(cases)]
    outcomes: list[dict[str, Any]] = []
    passed = 0
    failure: str | None = None
    for index, (row, case) in enumerate(zip(usable, cases), start=1):
        if not isinstance(row, (list, tuple)) or len(row) != 2 or row[0] is not True:
            status = "error"
            failure = failure or "case_execution_error"
        else:
            actual = row[1] if isinstance(row[1], str) else str(row[1])
            if actual.strip() == case.expected.strip():
                status = "passed"
                passed += 1
            else:
                status = "failed"
                failure = failure or "output_mismatch"
        outcomes.append({"case_index": index, "status": status})
    complete = len(raw) == len(cases) and len(usable) == len(cases)
    record["case_results"] = outcomes
    record["cases_checked"] = len(outcomes)
    record["cases_passed"] = passed
    if complete and cases:
        record["score"] = round(passed / len(cases) * 100, 1)
    if not complete:
        return _failed(record, failure or "executor_invalid_result")
    if result.get("success") is not True:
        return _failed(record, failure or "executor_invalid_result")
    if passed == len(cases):
        record["status"] = "passed"
        return record
    return _failed(record, failure or "output_mismatch")


async def _certify_one(candidate: Mapping[str, Any], *, timeout: int, python_executor: PythonExecutor, native_executor: NativeExecutor, runtime_checker: RuntimeChecker) -> dict[str, Any]:
    payload = _payload(candidate)
    try:
        digest = payload_digest(payload)
    except (TypeError, ValueError):
        digest = None
    classification = classify_cases(_prepare_document(payload))
    record = _record(candidate, digest, classification)
    identity = source_question_identity(candidate)
    if digest is None:
        return _pending(record, ["payload_digest_unavailable"])
    if not _text(identity.get("candidate_id")) or not _text(identity.get("question_id")):
        return _pending(record, ["source_question_identity_missing"])
    pending = list(classification.pending_reason_codes)
    if _solution_code(payload) is None:
        pending.append("missing_solution_code")
    if pending:
        return _pending(record, pending)
    contract = classification.contract
    if contract is None or not classification.normalized_cases:
        return _pending(record, ["compiler_contract_prepare_failed"])
    code = _solution_code(payload)
    assert code is not None
    try:
        prepared = prepare_execution(code, contract, classification.normalized_cases)
    except CompilerContractError:
        return _pending(record, ["compiler_contract_prepare_failed"])
    available = dict(runtime_checker(contract.language))
    record["runtime"] = {
        "language": available.get("language", contract.language),
        "available": available.get("available") is True,
        "required_tools": list(available.get("required_tools", [])),
        "missing_tools": list(available.get("missing_tools", [])),
    }
    if available.get("available") is not True:
        return _pending(record, ["native_runtime_unavailable"])
    inputs = [case.input for case in prepared.test_cases]
    try:
        if contract.language == "python":
            if contract.is_stdio:
                runner_source, function_name = prepared.source_code, ""
            elif contract.entrypoint is not None and contract.entrypoint.receiver == "free":
                runner_source, function_name = code, contract.entrypoint.name
            else:
                runner_source, function_name = prepared.source_code, ""
            result = await python_executor(runner_source, inputs, timeout=timeout, function_name=function_name)
        else:
            result = await native_executor(prepared.source_code, contract.language, inputs, timeout=timeout)
    except (asyncio.TimeoutError, TimeoutError, ProcessLookupError):
        return _failed(record, "runtime_timeout")
    except Exception:
        # The existing harness is the execution authority, but a harness-level
        # failure must remain row-local evidence rather than aborting the bank.
        return _failed(record, "executor_error")
    if not isinstance(result, Mapping):
        return _failed(record, "executor_invalid_result")
    return _apply_result(record, result, prepared)


def _summary(input_count: int, selected_count: int, records: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    statuses = Counter(_text(record.get("status")) or "pending" for record in records)
    languages = Counter(_text(record.get("language")) or "<missing>" for record in records)
    contracts = Counter(_text(record.get("contract_kind")) or "<invalid>" for record in records)
    for status in _STATUSES:
        statuses.setdefault(status, 0)
    total_statuses = sum(statuses.values())
    return {
        "input_count": input_count,
        "compiler_applicable_count": selected_count,
        "records_count": len(records),
        "not_applicable_count": input_count - selected_count,
        "status_counts": {status: statuses[status] for status in _STATUSES},
        "language_counts": dict(sorted(languages.items())),
        "contract_kind_counts": dict(sorted(contracts.items())),
        "cases_available": sum(int(record.get("cases_available", 0) or 0) for record in records),
        "cases_checked": sum(int(record.get("cases_checked", 0) or 0) for record in records),
        "cases_passed": sum(int(record.get("cases_passed", 0) or 0) for record in records),
        "scoreable_records": sum(record.get("score") is not None for record in records),
        "count_reconciliation": {
            "selected_equals_records": selected_count == len(records),
            "statuses_equal_records": total_statuses == len(records),
            "all_records_accounted_for": selected_count == len(records) == total_statuses,
        },
    }


async def certify_candidates(candidates: Sequence[Mapping[str, Any]], *, workers: int = 4, timeout: int = 10, python_executor: PythonExecutor = execute_local_python_batch, native_executor: NativeExecutor = execute_native_batch, runtime_checker: RuntimeChecker = runtime_availability) -> dict[str, Any]:
    selected = select_compiler_questions(candidates)
    semaphore = asyncio.Semaphore(max(1, min(int(workers or 1), 16)))

    async def run(candidate: Mapping[str, Any]) -> dict[str, Any]:
        async with semaphore:
            return await _certify_one(candidate, timeout=max(1, int(timeout or 10)), python_executor=python_executor, native_executor=native_executor, runtime_checker=runtime_checker)

    records = await asyncio.gather(*(run(candidate) for candidate in selected))
    return {
        "artifact_version": ARTIFACT_VERSION,
        "service_version": SERVICE_VERSION,
        "processed": len(records),
        "policy": {
            "database_accessed": False, "llm_used": False, "payloads_emitted": False,
            "answers_emitted": False, "private_tests_emitted": False,
            "promotion_allowed": False, "release_eligible": False,
            "trust_transition_performed": False, "trust_status": "UNVERIFIED",
            "serving_status": "QUARANTINED",
        },
        "summary": _summary(len(candidates), len(selected), records),
        "records": records,
    }


async def certify_materialized_questions(root: str | Path | None = None, *, workers: int = 4, timeout: int = 10, python_executor: PythonExecutor = execute_local_python_batch, native_executor: NativeExecutor = execute_native_batch, runtime_checker: RuntimeChecker = runtime_availability) -> dict[str, Any]:
    bank, candidates = load_materialized_candidates(root)
    report = await certify_candidates(candidates, workers=workers, timeout=timeout, python_executor=python_executor, native_executor=native_executor, runtime_checker=runtime_checker)
    report["content"] = {
        "bank_version": bank.get("bank_version"), "manifest_path": bank.get("manifest_path"),
        "manifest_sha256": bank.get("manifest_sha256"), "manifest_declared_count": bank.get("declared_count"),
        "materialized_count": len(candidates), "compiler_applicable_count": report["summary"]["compiler_applicable_count"],
    }
    reconciliation = report["summary"]["count_reconciliation"]
    reconciliation["manifest_equals_materialized"] = bank.get("declared_count") == len(candidates)
    reconciliation["materialized_compiler_records_reconcile"] = report["summary"]["compiler_applicable_count"] == report["summary"]["records_count"]
    return report


def process_materialized_questions(root: str | Path | None = None, *, workers: int = 4, timeout: int = 10, python_executor: PythonExecutor = execute_local_python_batch, native_executor: NativeExecutor = execute_native_batch, runtime_checker: RuntimeChecker = runtime_availability) -> dict[str, Any]:
    return asyncio.run(certify_materialized_questions(root, workers=workers, timeout=timeout, python_executor=python_executor, native_executor=native_executor, runtime_checker=runtime_checker))


# Compatibility names for operator callers that use the bank terminology.
select_compiler_candidates = select_compiler_questions
certify_materialized_bank = certify_materialized_questions


__all__ = [
    "ARTIFACT_VERSION", "RUNTIME_TOOLS", "SERVICE_VERSION", "SUPPORTED_LANGUAGES",
    "certify_candidates", "certify_materialized_bank", "certify_materialized_questions", "evidence_binding",
    "is_compiler_applicable", "is_evidence_bound", "payload_digest",
    "process_materialized_questions", "runtime_availability", "select_compiler_candidates",
    "select_compiler_questions",
    "source_question_identity",
]
