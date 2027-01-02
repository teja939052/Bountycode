"""OA MCQ scoring fails closed when its stored answer key is ambiguous."""

import pytest
from fastapi import HTTPException

from app.routes.oa import SubmitOAItem, _correct_position, _score_mcq


def test_oa_resolves_only_valid_integer_and_letter_keys():
    assert _correct_position({"options": ["first", "second"], "correct_index": 1}) == 1
    assert _correct_position({"options": ["first", "second"], "correct_index": "1"}) == 1
    assert _correct_position({"options": {"A": "first", "B": "second"}, "correct_index": "B"}) == 1
    assert _correct_position({"options": ["first", "second"], "correct_answer": "second"}) == 1
    assert _correct_position({"options": {"A": "first", "B": "second"}, "correct_answer": "B"}) == 1


def test_oa_does_not_invent_option_zero_for_missing_or_invalid_keys():
    invalid = [
        {"options": ["first", "second"]},
        {"options": ["first", "second"], "correct_index": True},
        {"options": ["first", "second"], "correct_index": -1},
        {"options": ["first", "second"], "correct_index": 2},
        {"options": ["same", "same"], "correct_answer": "same"},
        {"options": "first,second", "correct_index": 0},
    ]
    assert all(_correct_position(q) is None for q in invalid)


def test_oa_scoring_rejects_question_without_deterministic_key():
    with pytest.raises(HTTPException) as error:
        _score_mcq(SubmitOAItem(question_uid="q1", answer=0), {"options": ["first", "second"]})
    assert error.value.status_code == 409


def test_oa_valid_mcq_score_still_uses_resolved_key():
    item = SubmitOAItem(question_uid="q1", answer="B")
    question = {"options": {"A": "first", "B": "second"}, "correct_index": "B"}
    assert _score_mcq(item, question) > 0
