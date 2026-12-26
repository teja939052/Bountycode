"""Contracts for Mock OA's release-gated question assembly."""

import pytest

from app.routes import oa
from app.services import question_store


@pytest.mark.asyncio
async def test_verified_oa_rehydrates_private_answer_key(monkeypatch):
    async def find(query, *, session=None):
        return [{"id": "aptitude-fixture"}]

    async def get_grading_question(question_id, *, session=None):
        return {
            "id": question_id,
            "type": "aptitude",
            "question": "What is two plus two?",
            "options": ["3", "4"],
            "correct_index": 1,
            "difficulty": "easy",
            "topic": "numbers",
            "trust_status": "TRUSTED",
        }

    monkeypatch.setattr(question_store, "find", find)
    monkeypatch.setattr(question_store, "get_grading_question", get_grading_question)

    built = await oa._build_questions({"aptitude": 1}, verified_only=True)

    assert len(built) == 1
    assert built[0]["question"] == "What is two plus two?"
    assert built[0]["_correct_index"] == 1


@pytest.mark.asyncio
async def test_nonverified_mode_has_no_hardcoded_fallback_question(monkeypatch):
    async def find(query, *, session=None):
        return [{"id": "coding-fixture"}]

    async def get_grading_question(question_id, *, session=None):
        return {
            "id": question_id,
            "type": "coding",
            "question": "Print the input.",
            "testcases": [{"input": "7", "expected": "7"}],
            "hidden_testcases": [],
            "solution": {"code": "def solve(x):\n    return x"},
            "difficulty": "easy",
            "topic": "io",
            "trust_status": "TRUSTED",
        }

    monkeypatch.setattr(question_store, "find", find)
    monkeypatch.setattr(question_store, "get_grading_question", get_grading_question)

    built = await oa._build_questions({"coding": 2}, verified_only=False)

    assert len(built) == 1
    assert built[0]["question"] == "Print the input."
    assert all("Two Sum" not in item.get("question", "") for item in built)
