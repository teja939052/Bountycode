"""CT diagnostic MCQ grading rejects coercion and malformed server keys."""

from app.services.ct_diagnostic import _grade_answer


def mcq(**fields):
    question = {"type": "mcq", "options": ["first", "second"], "correct_index": 1}
    question.update(fields)
    return question


def test_ct_mcq_accepts_only_exact_integer_indexes_or_integer_strings():
    assert _grade_answer(mcq(), 1) is True
    assert _grade_answer(mcq(), "1") is True
    for answer in (True, False, 1.0, 1.5, "1.0", [1], None):
        assert _grade_answer(mcq(), answer) is False


def test_ct_mcq_rejects_invalid_server_keys_and_option_contracts():
    for key in (True, "1", -1, 2, None):
        assert _grade_answer(mcq(correct_index=key), "1") is False
    for options in (None, [], ["only"], "first,second"):
        assert _grade_answer(mcq(options=options), "1") is False
