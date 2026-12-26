"""Aptitude routes must use the checked-in file-backed question bank."""

from app.routes.aptitude_tests import _available_questions, _canonical_category


def test_fine_grained_picker_categories_resolve_to_a_canonical_pool():
    assert _canonical_category("quant-shortcuts") == "quantitative"
    assert _canonical_category("sentence-correction") == "verbal"
    assert _available_questions("blood-relations")


def test_mixed_and_difficulty_filters_have_real_questions():
    mixed = _available_questions("mixed")
    easy_quant = _available_questions("quantitative", "easy")

    assert len(mixed) >= 40
    assert easy_quant
    assert all(q["difficulty"] == "easy" for q in easy_quant)
    assert all(q["id"] and q["options"] and "correct_index" in q for q in mixed)
