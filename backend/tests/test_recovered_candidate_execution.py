from __future__ import annotations

import asyncio

from app.scripts.validate_recovered_candidates import (
    RecoveredCandidateValidator,
    classify_cases,
)


def _candidate(**payload):
    return {
        "candidate_id": "candidate-execution-1",
        "release_eligible": False,
        "runtime_availability": {
            "python": {"contract_declared": False, "reference_evidence": True, "runtime_evidence": False}
        },
        "payload": {
            "id": "execution-1",
            "type": "coding",
            "language": "python",
            "solution": {"language": "python", "code": "def solve(x):\n    return x + 1"},
            "execution_contract": {
                "kind": "function",
                "name": "solve",
                "parameters": ["int"],
                "returns": "int",
                "receiver": "free",
            },
            "hidden_test_cases": [{"input": "[1]", "expected": "2"}],
            **payload,
        },
    }


def test_function_contract_is_preserved_and_cases_are_normalized():
    classification = classify_cases(_candidate()["payload"])
    assert classification.ready is True
    assert classification.contract is not None
    assert classification.contract.kind == "function"
    assert classification.normalized_cases[0].is_hidden is True


def test_missing_expected_output_is_pending_not_stdin_stdout_fallback():
    payload = _candidate()["payload"]
    payload["hidden_test_cases"] = [{"input": "1"}]
    classification = classify_cases(payload)
    assert classification.ready is False
    assert "missing_expected_output" in classification.pending_reason_codes


def test_native_runtime_is_pending_when_toolchain_is_not_available():
    candidate = _candidate(language="java", solution={"language": "java", "code": "class Main {}"})
    result = asyncio.run(RecoveredCandidateValidator().validate_candidates([candidate]))
    row = result["candidates"][0]
    assert row["execution_validation"]["status"] == "pending"
    assert row["execution_validation"]["pending_reason_codes"]
    assert row["release_eligible"] is False


def test_python_execution_uses_authoritative_case_count_and_never_promotes():
    async def executor(code, inputs, *, timeout, function_name):
        assert function_name == "solve"
        assert inputs == ["[1]"]
        return {"success": True, "results": [[True, "2"]]}

    candidate = _candidate()
    result = asyncio.run(
        RecoveredCandidateValidator(executor=executor).validate_candidates([candidate])
    )
    row = result["candidates"][0]
    assert row["execution_validation"]["status"] == "passed"
    assert row["execution_validation"]["cases_checked"] == 1
    assert row["execution_validation"]["cases_passed"] == 1
    assert row["release_eligible"] is False
