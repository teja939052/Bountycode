from __future__ import annotations

import asyncio

from app.scripts.certify_question_bank import certify_candidates, select_compiler_candidates


def _candidate(question_type: str = "coding", language: str = "python") -> dict:
    return {
        "candidate_id": f"cert-{question_type}",
        "domain": "coding" if question_type == "coding" else "aptitude",
        "payload": {
            "id": f"{question_type}-1",
            "type": question_type,
            "language": language,
            "solution": {"language": language, "code": "def solve(x): return x + 1"},
            "execution_contract": {
                "kind": "function", "name": "solve", "parameters": ["int"],
                "returns": "int", "receiver": "free",
            },
            "hidden_test_cases": [{"input": "[1]", "expected": "2"}],
        },
    }


def test_selection_is_limited_to_compiler_applicable_records():
    selected = select_compiler_candidates([_candidate(), _candidate("aptitude")])
    assert [row["candidate_id"] for row in selected] == ["cert-coding"]


def test_certification_keeps_release_closed_and_records_python_evidence():
    result = asyncio.run(certify_candidates([_candidate()]))
    assert result["processed"] == 1
    assert result["release_eligible"] == 0
    assert result["records"][0]["release_eligible"] is False
    assert result["records"][0]["cases_checked"] == 1
