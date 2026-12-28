from types import SimpleNamespace

from app.services.lesson_runtime import LessonRuntime, LessonState


def test_unscored_decision_card_records_choice_without_advancing_or_scoring():
    runtime = object.__new__(LessonRuntime)
    step = {
        "step_type": "interactive",
        "widget_id": "decision_card",
        "options": [{"id": "one", "text": "One"}, {"id": "two", "text": "Two"}],
    }

    assert runtime._is_formative_decision_card(step)
    result = runtime._evaluate_formative_decision_card(
        step,
        "select_option",
        {"selected_option_id": "two"},
        SimpleNamespace(submissions=[]),
        "lesson_step_0",
    )

    assert result.correct is None
    assert result.score == 0
    assert result.max_score == 0
    assert result.next_state == LessonState.ACTING


def test_formative_decision_card_requires_saved_choice_before_explicit_continue():
    runtime = object.__new__(LessonRuntime)
    step = {
        "step_type": "interactive",
        "widget_id": "decision_card",
        "options": [{"id": "one", "text": "One"}, {"id": "two", "text": "Two"}],
    }
    session = SimpleNamespace(submissions=[])

    blocked = runtime._evaluate_formative_decision_card(step, "continue", {}, session, "lesson_step_0")
    assert blocked.next_state == LessonState.ACTING
    assert blocked.max_score == 0

    session.submissions.append({
        "step_id": "lesson_step_0",
        "action": "select_option",
        "is_submission": False,
    })
    continued = runtime._evaluate_formative_decision_card(step, "continue", {}, session, "lesson_step_0")
    assert continued.next_state == LessonState.TRANSITIONING
    assert continued.correct is None
    assert continued.max_score == 0


def test_scored_decision_cards_do_not_use_formative_path():
    runtime = object.__new__(LessonRuntime)
    assert not runtime._is_formative_decision_card({
        "step_type": "interactive",
        "widget_id": "decision_card",
        "correct_index": 1,
        "options": [{"id": "one", "text": "One"}, {"id": "two", "text": "Two"}],
    })
    assert not runtime._is_formative_decision_card({
        "step_type": "interactive",
        "widget_id": "decision_card",
        "assessment_ref": "private.check.v1",
        "options": [{"id": "one", "text": "One"}, {"id": "two", "text": "Two"}],
    })
