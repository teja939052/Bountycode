"""Session 2 behavioral evaluation harness.

Tests actual service behavior with independently specified expected outcomes.
Every check asserts a concrete property — no unconditional "always pass" cases.

Categories:
- Misconception detection: evidence derives from actual input signals
- Daily planner: stage-based balance templates
- Captain Byte: assistance restricted for assessments
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List

from app.services.misconception_intelligence import (
    MISCONCEPTIONS, diagnose_misconceptions,
)
from app.services.daily_planner import DAILY_BALANCE
from app.services.captain_byte import CaptainByte, ActivityContext


@dataclass
class EvalCase:
    """A single evaluation case with independent expected outcome."""
    id: str
    category: str
    name: str
    input: Dict[str, Any]
    expected: Dict[str, Any]
    check: Callable[[Dict[str, Any], Dict[str, Any]], bool]


class EvaluationResult:
    """Results of running the evaluation suite."""
    def __init__(self):
        self.passed: int = 0
        self.failed: int = 0
        self.errors: List[str] = []
        self.details: List[Dict[str, Any]] = []

    def record(self, case_id: str, passed: bool, detail: str = ""):
        if passed:
            self.passed += 1
        else:
            self.failed += 1
            if detail:
                self.errors.append(f"{case_id}: {detail}")
        self.details.append({
            "case_id": case_id,
            "passed": passed,
            "detail": detail,
        })

    def summary(self) -> Dict[str, Any]:
        total = self.passed + self.failed
        return {
            "total": total,
            "passed": self.passed,
            "failed": self.failed,
            "pass_rate": round(self.passed / total * 100, 1) if total else 0,
        }


def build_misconception_cases() -> List[EvalCase]:
    """Misconception detection scenarios — every check asserts real behavior."""
    cases: List[EvalCase] = []

    # Off-by-one detection: 3 codes (0.6) + index error context (0.3) = 0.9 >= 0.7
    cases.append(EvalCase(
        id="miscon-001",
        category="misconception",
        name="Off-by-one detection from index out of bounds",
        input={
            "diagnosis_codes": ["IMPLEMENTATION_ERROR", "EDGE_CASE_FAILURE", "CARELESS_ERROR"],
            "activity_context": {"error_message": "list index out of range"},
            "subject": "programming",
        },
        expected={"evidence_count_ge": 1},
        check=lambda r, e: len(r.get("matches", [])) >= 1
        and any("off_by_one" in m["misconception_id"] for m in r.get("matches", [])),
    ))

    # Null reference detection: 3 codes (0.6) + None error context (0.3) = 0.9 >= 0.7
    cases.append(EvalCase(
        id="miscon-002",
        category="misconception",
        name="Null reference detection",
        input={
            "diagnosis_codes": ["IMPLEMENTATION_ERROR", "EDGE_CASE_FAILURE", "CARELESS_ERROR"],
            "activity_context": {"error_message": "NoneType has no attribute 'split'"},
            "subject": "programming",
        },
        expected={"evidence_count_ge": 1},
        check=lambda r, e: len(r.get("matches", [])) >= 1
        and any("null_reference" in m["misconception_id"] for m in r.get("matches", [])),
    ))

    # Correct independent answer with no errors produces no matches
    cases.append(EvalCase(
        id="miscon-003",
        category="misconception",
        name="Correct answer produces no misconception matches",
        input={
            "diagnosis_codes": [],
            "activity_context": {"error_message": "", "passed": True},
            "subject": "programming",
        },
        expected={"no_matches": True},
        check=lambda r, e: len(r.get("matches", [])) == 0,
    ))

    # Catalog covers required domains (5 subjects on plus-work)
    cases.append(EvalCase(
        id="miscon-004",
        category="misconception",
        name="Catalog covers required domains",
        input={},
        expected={"domains_ge": 3},
        check=lambda r, e: len(set(m.subject for m in MISCONCEPTIONS.values())) >= 3,
    ))

    # Specific models exist (correct IDs on plus-work)
    cases.append(EvalCase(
        id="miscon-005",
        category="misconception",
        name="Off-by-one misconception model exists",
        input={},
        expected={"model_exists": True},
        check=lambda r, e: any(m.id == "prog.off_by_one" for m in MISCONCEPTIONS.values()),
    ))

    cases.append(EvalCase(
        id="miscon-006",
        category="misconception",
        name="SQL JOIN confusion model exists",
        input={},
        expected={"model_exists": True},
        check=lambda r, e: any(m.id == "sql.join_confusion" for m in MISCONCEPTIONS.values()),
    ))

    cases.append(EvalCase(
        id="miscon-007",
        category="misconception",
        name="Recursion base case model exists",
        input={},
        expected={"model_exists": True},
        check=lambda r, e: any(m.id == "dsa.recursion_base_case" for m in MISCONCEPTIONS.values()),
    ))

    return cases


def build_personalization_cases() -> List[EvalCase]:
    """Personalization and planning scenarios."""
    cases: List[EvalCase] = []

    cases.append(EvalCase(
        id="pers-001",
        category="personalization",
        name="Daily planner has stage-based balance templates",
        input={},
        expected={"stages_ge": 3},
        check=lambda r, e: len(DAILY_BALANCE) >= 3,
    ))

    return cases


def build_captain_byte_cases() -> List[EvalCase]:
    """Captain Byte scenarios — asserts assistance restrictions."""
    cases: List[EvalCase] = []

    # Independent assessment restricts assistance
    cases.append(EvalCase(
        id="cb-001",
        category="captain_byte",
        name="Independent assessment restricts assistance",
        input={
            "user_id": "test_user",
            "context": ActivityContext(
                activity_type="assessment",
                skill_id="coding.loops",
                code="for i in range(len(arr) + 1): print(arr[i])",
                error_message="list index out of range",
            ),
        },
        expected={"assistance_restricted": True},
        check=lambda r, e: r.get("assistance_restricted") is True,
    ))

    # Practice activity provides debugging guidance
    cases.append(EvalCase(
        id="cb-002",
        category="captain_byte",
        name="Practice activity provides debugging guidance",
        input={
            "user_id": "test_user",
            "context": ActivityContext(
                activity_type="practice",
                skill_id="coding.loops",
                code="for i in range(len(arr) + 1): print(arr[i])",
                error_message="list index out of range",
            ),
        },
        expected={"has_message": True},
        check=lambda r, e: len(r.get("message", "")) > 0,
    ))

    return cases


def run_case(case: EvalCase, result: EvaluationResult) -> None:
    """Run a single evaluation case."""
    try:
        actual: Dict[str, Any] = {}

        if case.category == "misconception":
            matches = diagnose_misconceptions(
                case.input.get("diagnosis_codes", []),
                case.input.get("activity_context", {}),
                case.input.get("subject", "programming"),
            )
            actual = {"matches": matches}

        elif case.category == "captain_byte":
            import asyncio
            cb = CaptainByte()
            ctx = case.input.get("context")
            msg = case.input.get("student_message")
            response = asyncio.run(cb.respond(
                case.input.get("user_id", "test_user"), ctx, msg
            ))
            actual = {
                "message": response.message,
                "assistance_restricted": response.assistance_restricted,
                "hint_level": response.hint_level,
            }

        passed = case.check(actual, case.expected)
        result.record(case.id, passed, "" if passed else f"check failed: actual={actual}, expected={case.expected}")

    except Exception as exc:
        result.record(case.id, False, f"exception: {exc}")


def run_all() -> EvaluationResult:
    """Run all evaluation cases."""
    result = EvaluationResult()

    all_cases: List[EvalCase] = []
    all_cases.extend(build_misconception_cases())
    all_cases.extend(build_personalization_cases())
    all_cases.extend(build_captain_byte_cases())

    for case in all_cases:
        run_case(case, result)

    return result


if __name__ == "__main__":
    result = run_all()
    summary = result.summary()
    print(f"\n=== Session 2 Behavioral Evaluation ===")
    print(f"Total: {summary['total']}")
    print(f"Passed: {summary['passed']}")
    print(f"Failed: {summary['failed']}")
    print(f"Pass rate: {summary['pass_rate']}%")
    if result.errors:
        print("\nErrors:")
        for err in result.errors:
            print(f"  - {err}")
    exit(0 if result.failed == 0 else 1)
