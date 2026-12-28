"""Behavioral contracts for released coding submissions."""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.services import coding_submission as submission_module
from app.services.coding_submission import CodingSubmissionService
from app.services.compiler_contracts import (
    CompilerContractError,
    normalize_contract,
    normalize_test_cases,
    prepare_execution,
    safe_execution_result,
)


def _question(**overrides):
    question = {
        "id": "compiler-contract-1",
        "format": "code",
        "version": "contract-v1",
        "skill_id": "python.functions",
        "language": "python",
        "visible_test_cases": [{"input": "", "expected": "1"}],
        "hidden_test_cases": [{"input": "2", "expected": "3"}],
    }
    question.update(overrides)
    return question


class FakeSession:
    def __init__(self):
        self.added = []
        self.commit_count = 0

    def add(self, row):
        self.added.append(row)

    async def flush(self):
        return None

    async def commit(self):
        self.commit_count += 1


class FakeAssessments:
    def __init__(self):
        self.submission = SimpleNamespace(
            id=uuid4(), status="pending", execution_result={}, score=None, code=""
        )
        self.updated = None

    async def create_coding_submission(self, **_kwargs):
        return self.submission, False

    async def update_submission_result(self, submission_id, status, result, score):
        self.updated = (submission_id, status, result, score)
        self.submission.status = status
        self.submission.execution_result = result
        self.submission.score = score
        return self.submission

    async def store_execution_results(self, _submission_id, results):
        self.execution_results = results
        return results


@pytest.mark.parametrize("language", ["c", "cpp", "python", "java"])
def test_supported_languages_have_explicit_normalized_stdio_contract(language):
    contract = normalize_contract({"language": language}, language)

    assert contract.as_dict() == {
        "version": "compiler-contract-v1",
        "language": language,
        "kind": "stdin_stdout",
        "entrypoint": None,
    }


@pytest.mark.parametrize(
    ("language", "raw"),
    [
        (
            "c",
            {"kind": "function", "name": "add", "parameters": ["int", "int"], "returns": "int"},
        ),
        (
            "cpp",
            {"kind": "function", "name": "add", "parameters": ["int", "int"], "returns": "int"},
        ),
        (
            "python",
            {"kind": "function", "name": "add", "parameters": ["int", "int"], "returns": "int"},
        ),
        (
            "java",
            {
                "kind": "class",
                "class_name": "Solution",
                "name": "add",
                "parameters": ["int", "int"],
                "returns": "int",
            },
        ),
    ],
)
def test_function_and_class_contracts_are_not_normalized_as_stdio(language, raw):
    contract = normalize_contract(raw, language)

    assert contract.kind in {"function", "class"}
    assert contract.entrypoint is not None
    assert contract.entrypoint.name == "add"
    assert contract.as_dict()["entrypoint"]["parameters"] == ["int", "int"]


def test_python_function_adapter_executes_and_returns_normalized_output():
    question = _question(
        language="python",
        execution_contract={
            "kind": "function",
            "name": "add",
            "parameters": ["int", "int"],
            "returns": "int",
        },
        visible_test_cases=[{"input": "[2, 3]", "expected": "5"}],
        hidden_test_cases=[{"input": "[10, -4]", "expected": "6"}],
    )
    contract = normalize_contract(question, "python")
    cases = normalize_test_cases(question, contract)
    prepared = prepare_execution(
        "def add(a, b):\n    return a + b\n", contract, cases
    )

    completed = subprocess.run(
        [sys.executable, "-c", prepared.source_code],
        input=prepared.test_cases[0].input,
        text=True,
        capture_output=True,
        timeout=5,
        check=False,
    )

    assert completed.returncode == 0
    assert completed.stdout.strip() == "5"
    assert prepared.test_cases[0].input == "[2,3]"
    assert prepared.test_cases[1].input == "[10,-4]"


def test_safe_result_preserves_normalized_visible_output_and_redacts_hidden_output():
    question = _question(
        execution_contract={
            "kind": "function",
            "name": "add",
            "parameters": ["int", "int"],
            "returns": "int",
        },
        visible_test_cases=[{"input": "[2, 3]", "expected": "5"}],
        hidden_test_cases=[{"input": "[10, -4]", "expected": "6"}],
    )
    contract = normalize_contract(question, "python")
    cases = normalize_test_cases(question, contract)
    result = safe_execution_result(
        {
            "success": True,
            "all_passed": True,
            "passed_count": 2,
            "total_count": 2,
            "score": 100,
            "results": [
                {"test_case_index": 1, "passed": True, "actual": "5", "execution_time": 1},
                {"test_case_index": 2, "passed": True, "actual": "6", "execution_time": 1},
            ],
        },
        contract,
        cases,
    )

    assert result["execution_state"] == "completed"
    assert result["all_passed"] is True
    assert result["contract"]["kind"] == "function"
    assert result["results"] == [
        {
            "test_case_index": 1,
            "passed": True,
            "input": "[2,3]",
            "expected": "5",
            "actual": "5",
            "error": None,
            "execution_time": 1,
        }
    ]
    assert "6" not in json.dumps(result["results"])


def test_safe_result_rejects_completed_zero_of_zero_and_missing_case_evidence():
    question = _question()
    contract = normalize_contract(question, "python")
    cases = normalize_test_cases(question, contract)

    result = safe_execution_result(
        {
            "success": True,
            "all_passed": True,
            "passed_count": 0,
            "total_count": 0,
            "score": 0,
            "results": [],
        },
        contract,
        cases,
    )

    assert result["grading_valid"] is False
    assert result["execution_state"] == "failed"
    assert result["all_passed"] is False
    assert result["total_count"] == len(cases)
    assert "Invalid grading evidence" in result["summary"]


def test_safe_result_derives_count_and_score_from_strict_case_outcomes():
    question = _question()
    contract = normalize_contract(question, "python")
    cases = normalize_test_cases(question, contract)

    result = safe_execution_result(
        {
            "success": True,
            "passed_count": 1,
            "total_count": 2,
            "score": 50,
            "results": [
                {"test_case_index": 1, "passed": True, "actual": "1"},
                {"test_case_index": 2, "passed": False, "actual": "2"},
            ],
        },
        contract,
        cases,
    )

    assert result["grading_valid"] is True
    assert result["passed_count"] == 1
    assert result["score"] == 50.0
    assert result["all_passed"] is False


def test_safe_result_rejects_executor_passed_count_mismatch():
    question = _question()
    contract = normalize_contract(question, "python")
    cases = normalize_test_cases(question, contract)

    result = safe_execution_result(
        {
            "success": True,
            "passed_count": 1,
            "total_count": 2,
            "score": 100,
            "results": [
                {"test_case_index": 1, "passed": True, "actual": "1"},
                {"test_case_index": 2, "passed": True, "actual": "3"},
            ],
        },
        contract,
        cases,
    )

    assert result["grading_valid"] is False
    assert result["execution_state"] == "failed"
    assert result["passed_count"] == 0
    assert result["score"] == 0.0
    assert result["all_passed"] is False


def test_safe_result_rejects_executor_score_mismatch():
    question = _question()
    contract = normalize_contract(question, "python")
    cases = normalize_test_cases(question, contract)

    result = safe_execution_result(
        {
            "success": True,
            "passed_count": 1,
            "total_count": 2,
            "score": 100,
            "results": [
                {"test_case_index": 1, "passed": True, "actual": "1"},
                {"test_case_index": 2, "passed": False, "actual": "2"},
            ],
        },
        contract,
        cases,
    )

    assert result["grading_valid"] is False
    assert result["execution_state"] == "failed"
    assert result["passed_count"] == 0
    assert result["score"] == 0.0
    assert result["all_passed"] is False


def test_assessment_draft_contract_is_read_without_being_downgraded():
    question = _question(
        assessment_draft={
            "execution_contract": {
                "kind": "class",
                "class_name": "Solution",
                "name": "solve",
                "parameters": ["int"],
                "returns": "int",
            }
        }
    )

    contract = normalize_contract(question, "python")

    assert contract.kind == "class"
    assert contract.entrypoint.class_name == "Solution"
    assert contract.entrypoint.name == "solve"


def test_rejects_function_signal_without_complete_contract_instead_of_using_stdio():
    with pytest.raises(CompilerContractError, match="parameters"):
        normalize_contract({"language": "python", "function_name": "solve"}, "python")


@pytest.mark.parametrize(
    "bad_hidden",
    [
        [{"input": "2"}],
        [{"input": "2", "expected": "3", "is_hidden": False}],
        "not-a-list",
    ],
)
def test_rejects_invalid_hidden_case_shape_before_execution(bad_hidden):
    question = _question(hidden_test_cases=bad_hidden)
    contract = normalize_contract(question, "python")

    with pytest.raises(CompilerContractError):
        normalize_test_cases(question, contract)


@pytest.mark.asyncio
async def test_submission_persists_timeout_state_and_draft_before_learning(monkeypatch):
    question = _question()
    session = FakeSession()
    assessments = FakeAssessments()
    service = CodingSubmissionService(session)
    service.assessments = assessments
    service.engine = SimpleNamespace(
        execute_against_test_cases=AsyncMock(
            return_value={
                "success": False,
                "error": "Code execution timed out (possible infinite loop)",
            }
        )
    )
    writer = AsyncMock(return_value={"xp_awarded": 0, "event_id": "timeout-event"})
    monkeypatch.setattr(submission_module, "get_grading_question", AsyncMock(return_value=question))
    monkeypatch.setattr(
        submission_module,
        "PostgresLearningService",
        lambda _session: SimpleNamespace(record_activity=writer),
    )

    result = await service.submit(
        user_id=str(uuid4()),
        question_id=question["id"],
        code="while True: pass",
        language="python",
    )

    assert assessments.submission.code == "while True: pass"
    assert assessments.updated[1] == "timeout"
    assert assessments.updated[2]["execution_state"] == "timeout"
    assert result["status"] == "timeout"
    assert result["learning"]["event_id"] == "timeout-event"


@pytest.mark.asyncio
async def test_submission_persists_cancelled_state_without_learning(monkeypatch):
    question = _question()
    session = FakeSession()
    assessments = FakeAssessments()
    service = CodingSubmissionService(session)
    service.assessments = assessments
    service.engine = SimpleNamespace(
        execute_against_test_cases=AsyncMock(side_effect=asyncio.CancelledError())
    )
    writer = AsyncMock()
    monkeypatch.setattr(submission_module, "get_grading_question", AsyncMock(return_value=question))
    monkeypatch.setattr(
        submission_module,
        "PostgresLearningService",
        lambda _session: SimpleNamespace(record_activity=writer),
    )

    result = await service.submit(
        user_id=str(uuid4()),
        question_id=question["id"],
        code="print(1)",
        language="python",
    )

    assert assessments.submission.code == "print(1)"
    assert assessments.updated[1] == "cancelled"
    assert result["status"] == "cancelled"
    writer.assert_not_awaited()


@pytest.mark.asyncio
async def test_invalid_executor_evidence_is_committed_before_503(monkeypatch):
    question = _question()
    session = FakeSession()
    assessments = FakeAssessments()
    service = CodingSubmissionService(session)
    service.assessments = assessments
    service.engine = SimpleNamespace(
        execute_against_test_cases=AsyncMock(
            return_value={
                "success": True,
                "all_passed": True,
                "passed_count": 0,
                "total_count": 0,
                "results": [],
            }
        )
    )
    monkeypatch.setattr(submission_module, "get_grading_question", AsyncMock(return_value=question))

    with pytest.raises(HTTPException) as caught:
        await service.submit(
            user_id=str(uuid4()),
            question_id=question["id"],
            code="print(1)",
            language="python",
        )

    assert caught.value.status_code == 503
    assert assessments.updated[1] == "error"
    assert assessments.updated[2]["grading_valid"] is False
    assert session.commit_count == 1


@pytest.mark.parametrize("patch", [
    {"hidden_testcases": [{"input": "different", "expected": "3"}]},
    {"visible_testcases": [{"input": "different", "expected": "1"}]},
    {"hidden_test_cases": [{"input": "2", "expected": "3", "hidden": False}]},
    {"hidden_test_cases": [{"input": "2", "expected": "3", "output": "4"}]},
    {"visible_test_cases": [{"input": "2", "expected": "3"}]},
])
def test_conflicting_grading_metadata_and_overlapping_cases_fail_closed(patch):
    question = _question(**patch)
    with pytest.raises(CompilerContractError):
        normalize_test_cases(question, normalize_contract(question, "python"))


def test_contradictory_result_cannot_expose_case_details_or_award_credit():
    question = _question()
    contract = normalize_contract(question, "python")
    cases = normalize_test_cases(question, contract)
    result = {
        "success": True, "passed_count": 2, "total_count": 2, "score": 100,
        "all_passed": True, "results": [
            {"test_case_index": 1, "passed": True, "is_hidden": True, "actual": "hidden detail"},
            {"test_case_index": 2, "passed": True, "is_hidden": True},
        ],
    }
    safe = safe_execution_result(result, contract, cases)
    assert safe["grading_valid"] is False
    assert safe["results"] == []
    result["results"][0]["is_hidden"] = False
    result["all_passed"] = False
    assert safe_execution_result(result, contract, cases)["grading_valid"] is False


@pytest.mark.asyncio
async def test_raw_executor_refuses_function_contract_without_preparation(monkeypatch):
    from app.services.code_executor import CodeExecutionEngine

    engine = CodeExecutionEngine()
    run = AsyncMock()
    monkeypatch.setattr(engine, "execute_code", run)
    result = await engine.execute_against_test_cases(
        "print(1)", "python", [{"input": "", "expected": "1"}], "solve"
    )
    assert result["success"] is False
    run.assert_not_awaited()


@pytest.mark.asyncio
async def test_formative_route_rejects_conflicting_cases_before_compiler(monkeypatch):
    from app.routes import questions_solve
    from fastapi import HTTPException

    question = _question(hidden_testcases=[{"input": "different", "expected": "3"}])
    monkeypatch.setattr(questions_solve, "get_grading_question", AsyncMock(return_value=question))
    engine = AsyncMock()
    monkeypatch.setattr(questions_solve, "CodeExecutionEngine", engine)
    with pytest.raises(HTTPException) as error:
        await questions_solve.submit_answer(
            questions_solve.SubmitAnswer(question_id=question["id"], answer="print(1)", language="python"),
            user={},
        )
    assert error.value.status_code == 422
    engine.assert_not_called()
