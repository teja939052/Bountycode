from __future__ import annotations

import asyncio
import json
from copy import deepcopy
from typing import Any, Mapping

import pytest

from app.services.question_compiler_certification import certify_candidates, is_evidence_bound, payload_digest


def _candidate(candidate_id: str, *, language: str | None = "python", contract: Mapping[str, Any] | None = None, expected: tuple[str, str] = ("5", "6"), source: str | None = None) -> dict[str, Any]:
    source = source or "def add(left, right):\n    return left + right\n"
    payload: dict[str, Any] = {
        "id": f"question-{candidate_id}", "type": "coding", "language": language,
        "solution": {"language": language, "code": source},
        "visible_test_cases": [{"input": "[2,3]", "expected": expected[0]}],
        "hidden_test_cases": [{"input": "[10,-4]", "expected": expected[1]}],
    }
    if contract is not None:
        payload["execution_contract"] = dict(contract)
    return {
        "candidate_id": candidate_id, "domain": "coding", "payload": payload,
        "source_bank_path": "coding.json", "record_sha256": f"record-{candidate_id}",
        "source_evidence": {"record": {"source_file_sha256": f"source-{candidate_id}"}},
    }


def _runtime(language: str) -> dict[str, Any]:
    return {"language": language, "available": True, "required_tools": [], "missing_tools": []}


def _fake_result(inputs: list[str]) -> Mapping[str, Any]:
    return {"success": True, "results": [[True, "5" if not value.strip() or i == 0 else "6"] for i, value in enumerate(inputs)]}


async def _fake_python(_source: str, inputs: list[str], *, timeout: int, function_name: str) -> Mapping[str, Any]:
    del timeout, function_name
    return _fake_result(inputs)


async def _fake_native(_source: str, _language: str, inputs: list[str], *, timeout: int) -> Mapping[str, Any]:
    del timeout
    return _fake_result(inputs)


def _run(candidates: list[dict[str, Any]]) -> dict[str, Any]:
    return asyncio.run(certify_candidates(candidates, workers=2, timeout=2, python_executor=_fake_python, native_executor=_fake_native, runtime_checker=_runtime))


def test_count_reconciliation_accounts_for_every_materialized_input() -> None:
    good = _candidate("good")
    failed = _candidate("failed", expected=("6", "7"))
    missing_language = _candidate("missing-language", language=None)
    non_compiler = deepcopy(good)
    non_compiler["candidate_id"] = "non-compiler"
    non_compiler["payload"]["id"] = "question-non-compiler"
    non_compiler["payload"]["type"] = "single"
    non_compiler["domain"] = "aptitude"
    summary = _run([good, failed, missing_language, non_compiler])["summary"]
    assert summary["input_count"] == 4
    assert summary["compiler_applicable_count"] == 3
    assert summary["records_count"] == 3
    assert summary["status_counts"] == {"passed": 1, "failed": 1, "pending": 1}
    assert sum(summary["status_counts"].values()) == summary["records_count"]
    assert all(summary["count_reconciliation"].values())


def test_evidence_is_bound_to_exact_current_payload_and_identity() -> None:
    candidate = _candidate("bound")
    record = _run([candidate])["records"][0]
    assert record["payload_sha256"] == payload_digest(candidate["payload"])
    assert record["current_payload_sha256"] == payload_digest(candidate["payload"])
    assert is_evidence_bound(candidate, record)
    changed = deepcopy(candidate)
    changed["payload"]["question"] = "changed after certification"
    assert not is_evidence_bound(changed, record)
    encoded_record = json.dumps(record, sort_keys=True)
    assert "[10,-4]" not in encoded_record
    assert '"actual"' not in encoded_record
    assert '"expected"' not in encoded_record
    assert record["promotion_allowed"] is False
    assert record["release_eligible"] is False


def test_unavailable_runtime_is_pending_and_never_invokes_executor() -> None:
    calls = 0

    async def should_not_run(*_args: Any, **_kwargs: Any) -> Mapping[str, Any]:
        nonlocal calls
        calls += 1
        raise AssertionError("runtime executor must not run when unavailable")

    def unavailable(_language: str) -> dict[str, Any]:
        return {"language": "cpp", "available": False, "required_tools": ["g++"], "missing_tools": ["g++"]}

    candidate = _candidate("runtime-missing", language="cpp", contract={"kind": "class", "class_name": "Solution", "name": "add", "parameters": ["int", "int"], "returns": "int"}, source="class Solution { public: int add(int left, int right) { return left + right; } };")
    record = asyncio.run(certify_candidates([candidate], python_executor=should_not_run, native_executor=should_not_run, runtime_checker=unavailable))["records"][0]
    assert calls == 0
    assert record["status"] == "pending"
    assert record["pending_reason_codes"] == ["native_runtime_unavailable"]
    assert record["cases_available"] == 2
    assert record["cases_checked"] == 0
    assert record["score"] is None


@pytest.mark.parametrize(
    ("language", "contract", "source", "expected_kind"),
    [
        ("c", {"kind": "function", "name": "add", "parameters": ["int", "int"], "returns": "int"}, "int add(int left, int right) { return left + right; }", "function"),
        ("cpp", {"kind": "class", "class_name": "Solution", "name": "add", "parameters": ["int", "int"], "returns": "int"}, "class Solution { public: int add(int left, int right) { return left + right; } };", "class"),
        ("python", {"kind": "function", "name": "add", "parameters": ["int", "int"], "returns": "int"}, "def add(left, right):\n    return left + right\n", "function"),
        ("java", {"kind": "class", "class_name": "Solution", "name": "add", "parameters": ["int", "int"], "returns": "int"}, "public class Solution { public int add(int left, int right) { return left + right; } }", "class"),
        ("c", None, "#include <stdio.h>\nint main(void) { printf(\"5\\n\"); }", "stdin_stdout"),
        ("cpp", None, "#include <iostream>\nint main() { std::cout << 5 << '\\n'; }", "stdin_stdout"),
        ("python", None, "print(5)", "stdin_stdout"),
        ("java", None, "public class Main { public static void main(String[] args) { System.out.println(5); } }", "stdin_stdout"),
    ],
)
def test_each_language_preserves_function_class_and_stdio_contracts(language: str, contract: Mapping[str, Any] | None, source: str, expected_kind: str) -> None:
    candidate = _candidate(f"contract-{language}-{expected_kind}", language=language, contract=contract, source=source)
    if expected_kind == "stdin_stdout":
        candidate["payload"]["visible_test_cases"] = [{"input": "", "expected": "5"}]
        candidate["payload"]["hidden_test_cases"] = [{"input": "", "expected": "5"}]
    record = _run([candidate])["records"][0]
    assert record["status"] == "passed"
    assert record["contract"]["language"] == language
    assert record["contract"]["kind"] == expected_kind
    if expected_kind == "stdin_stdout":
        assert record["contract"]["entrypoint"] is None
    else:
        assert record["contract"]["entrypoint"]["name"] == "add"
        assert record["contract"]["entrypoint"]["parameters"] == ["int", "int"]
    assert record["cases_checked"] == 2
    assert record["cases_passed"] == 2
    assert record["score"] == 100.0
