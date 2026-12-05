"""Regression pins for the runtime's formative step evaluator."""
from app.services.lesson_runtime import LessonRuntime, LessonState

def evaluate(step,action,payload):
    # Pure evaluation must not require a live DB connection.
    runtime=object.__new__(LessonRuntime)
    return runtime._evaluate_default_step(step,action,payload)

def test_dictionary_choice_does_not_auto_advance():
    step={"step_type":"practice","options":["2","3"],"correct_index":0}
    result=evaluate(step,"continue",{})
    assert result.correct is None and result.next_state!=LessonState.TRANSITIONING
    wrong=evaluate(step,"submit_answer",{"selected_index":1})
    assert wrong.correct is False and wrong.next_state==LessonState.FEEDBACK
    right=evaluate(step,"submit_answer",{"selected_index":0})
    assert right.correct is True and right.next_state==LessonState.TRANSITIONING

def test_missing_order_key_never_passes():
    result=evaluate({"step_type":"order_steps"},"submit_answer",{"order":[]})
    assert result.correct is None and result.next_state!=LessonState.TRANSITIONING

def test_ordering_exact_key():
    step={"step_type":"order_steps","correct_order":[1,0,2]}
    assert evaluate(step,"submit_answer",{"order":[1,0,2]}).correct is True
    assert evaluate(step,"submit_answer",{"order":[0,1,2]}).correct is False

def test_unknown_and_ungraded_code_cannot_advance():
    for kind in ("mystery","code_lab","sql_lab","build"):
        result=evaluate({"step_type":kind},"continue",{})
        assert result.correct is None and result.next_state!=LessonState.TRANSITIONING

def test_teaching_acknowledgement_is_not_scored():
    result=evaluate({"step_type":"explain"},"continue",{})
    assert result.correct is None and result.max_score==0
    assert result.next_state==LessonState.TRANSITIONING
