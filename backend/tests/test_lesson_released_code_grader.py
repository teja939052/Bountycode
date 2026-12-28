"""Synthetic tests of the teaching grader, not reviewed content or publication evidence."""
from types import SimpleNamespace

import pytest

from app.services import question_store
from app.services.code_executor import CodeExecutionEngine
from app.services.lesson_runtime import LESSON_RUNTIME, LessonState


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["pass", "wrong", "unavailable", "wrong_skill", "malformed", "unpinned"])
async def test_teaching_code_grader_requires_a_pinned_release(monkeypatch, mode):
    lesson = {"skill_id": "coding.variables"}
    step = {"widget_id": "code_sandbox", "language": "python",
            "assessment_ref": "fixture-only",
            "simulation_parameters": {"assessment_version": "fixture-v1"}}
    if mode == "unpinned":
        step["simulation_parameters"] = {}
    row = SimpleNamespace(simulation_states={})
    transaction = object()
    calls = []

    async def released(ref, **kwargs):
        assert ref == "fixture-only"
        assert kwargs == {"session": transaction, "version": "fixture-v1", "lock": True}
        if mode == "unavailable":
            return None
        return {"id": "fixture-only", "format": "code", "language": "python", "version": "fixture-v1",
                "skill_id": "dsa.arrays" if mode == "wrong_skill" else "coding.variables",
                "visible_test_cases": [{"input": "2", "expected": "2"}],
                "hidden_test_cases": [{"input": "5", "expected": "5"}]}

    async def execute(self, code, language, cases):
        calls.append((code, language, cases))
        passed = mode != "wrong"
        if mode == "malformed":
            return {"success": True, "passed_count": 2, "total_count": 2, "score": 100}
        return {"success": True, "passed_count": 2 if passed else 0,
                "total_count": 2, "score": 100 if passed else 0,
                "results": [
                    {"test_case_index": 1, "passed": passed, "is_hidden": False},
                    {"test_case_index": 2, "passed": passed, "is_hidden": True},
                ]}

    monkeypatch.setattr(question_store, "get_grading_question", released)
    monkeypatch.setattr(CodeExecutionEngine, "execute_against_test_cases", execute)
    result = await LESSON_RUNTIME._evaluate_released_code_step(
        transaction, lesson, step, "run_tests", {"code": "print(input())"}, row
    )
    if mode in {"unavailable", "wrong_skill", "malformed", "unpinned"}:
        assert result is None
        assert row.simulation_states == {}
        assert bool(calls) == (mode == "malformed")
        return
    assert len(calls) == 1
    assert result.correct is (mode == "pass")
    assert result.next_state == (LessonState.TRANSITIONING if mode == "pass" else LessonState.FEEDBACK)
    assert result.private_data == {}
    assert "independent proof is separate" in result.feedback
