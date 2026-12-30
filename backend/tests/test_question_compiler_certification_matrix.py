from __future__ import annotations

import asyncio
import json
from typing import Any, Mapping

from app.services.question_compiler_certification import certify_candidates, select_language_matrix


def _candidate(payload: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "candidate_id": "matrix-candidate",
        "domain": "coding",
        "payload": dict(payload),
        "source_bank_path": "coding.json",
        "record_sha256": "record-matrix-candidate",
    }


def _runtime(language: str) -> dict[str, Any]:
    return {"language": language, "available": True, "required_tools": [], "missing_tools": []}


def _result(inputs: list[str]) -> Mapping[str, Any]:
    return {
        "success": True,
        "results": [[True, "5" if index == 0 else "6"] for index, _ in enumerate(inputs)],
    }


async def _fake_python(_source: str, inputs: list[str], *, timeout: int, function_name: str) -> Mapping[str, Any]:
    del timeout, function_name
    return _result(inputs)


async def _fake_native(_source: str, _language: str, inputs: list[str], *, timeout: int) -> Mapping[str, Any]:
    del timeout
    return _result(inputs)


def _run(payload: Mapping[str, Any]) -> dict[str, Any]:
    return asyncio.run(
        certify_candidates(
            [_candidate(payload)],
            python_executor=_fake_python,
            native_executor=_fake_native,
            runtime_checker=_runtime,
        )
    )


def _cases() -> dict[str, Any]:
    return {
        "visible_test_cases": [{"input": "[2,3]", "expected": "5"}],
        "hidden_test_cases": [{"input": "[10,-4]", "expected": "6"}],
    }


def test_selector_accepts_both_solution_mapping_names_and_reports_missing_languages() -> None:
    matrix = select_language_matrix(
        {
            "type": "coding",
            "reference_solutions": {"C": "int add(int left, int right) { return left + right; }"},
            "solutions": {
                "C++": {"code": "class Solution {};"},
                "Python": {"source": "def add(left, right):\n    return left + right\n"},
            },
        }
    )

    assert matrix["explicit"] is True
    assert matrix["implemented_languages"] == ["c", "cpp", "python"]
    assert matrix["missing_language_implementations"] == ["java"]
    assert matrix["complete"] is False
    assert matrix["implementations"]["cpp"]["source_key"] == "solutions"


def test_matrix_certification_preserves_each_declared_contract() -> None:
    payload = {
        "id": "matrix-question",
        "type": "coding",
        **_cases(),
        "solutions": {
            "C": {
                "code": "int add(int left, int right) { return left + right; }",
                "execution_contract": {"kind": "function", "name": "add", "parameters": ["int", "int"], "returns": "int"},
            },
            "C++": {
                "code": "class Solution { public: int add(int left, int right) { return left + right; } };",
                "execution_contract": {"kind": "class", "class_name": "Solution", "name": "add", "parameters": ["int", "int"], "returns": "int"},
            },
            "Python": {
                "code": "def add(left, right):\n    return left + right\n",
                "execution_contract": {"kind": "function", "name": "add", "parameters": ["int", "int"], "returns": "int"},
            },
            "Java": {
                "code": "public class Main { public static void main(String[] args) {} }",
            },
        },
    }

    record = _run(payload)["records"][0]
    by_language = {item["language"]: item for item in record["language_certifications"]}

    assert record["contract_kind"] == "language_matrix"
    assert record["status"] == "passed"
    assert record["missing_language_implementations"] == []
    assert by_language["c"]["contract"]["kind"] == "function"
    assert by_language["c"]["contract"]["entrypoint"]["receiver"] == "free"
    assert by_language["cpp"]["contract"]["kind"] == "class"
    assert by_language["cpp"]["contract"]["entrypoint"]["class_name"] == "Solution"
    assert by_language["python"]["contract"]["kind"] == "function"
    assert by_language["java"]["contract"]["kind"] == "stdin_stdout"
    assert all(item["cases_checked"] == 2 for item in by_language.values())
    assert all(item["cases_passed"] == 2 for item in by_language.values())
    assert "int add(int left, int right)" not in json.dumps(record, sort_keys=True)


def test_matrix_does_not_downgrade_a_conflicting_contract() -> None:
    payload = {
        "id": "conflicting-matrix-question",
        "type": "coding",
        "execution_contract": {"kind": "function", "name": "add", "parameters": ["int", "int"], "returns": "int"},
        **_cases(),
        "reference_solutions": {
            "python": {
                "code": "def add(left, right):\n    return left + right\n",
                "execution_contract": {"kind": "class", "class_name": "Solution", "name": "add", "parameters": ["int", "int"], "returns": "int"},
            }
        },
    }

    record = _run(payload)["records"][0]
    python_record = record["language_certifications"][0]

    assert record["status"] == "pending"
    assert "python" in record["implemented_languages"]
    assert "missing_language_implementations" in record["pending_reason_codes"]
    assert python_record["status"] == "pending"
    assert python_record["pending_reason_codes"] == ["language_implementation_contract_conflict"]
    assert python_record["contract"]["kind"] == "class"
