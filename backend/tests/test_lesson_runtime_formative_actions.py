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


def test_cpp_dispatch_resolves_declaring_class_and_preserves_prior_frame():
    from app.services.simulation_engines import CppPolymorphismEngine
    engine = CppPolymorphismEngine()
    initial = engine.initialize({
        "classes": [
            {"name": "Base", "virtual_methods": [{"name": "speak"}],
             "non_virtual_methods": [{"name": "label"}]},
            {"name": "Derived", "base": "Base", "virtual_methods": [{"name": "speak"}],
             "non_virtual_methods": [{"name": "label"}]},
            {"name": "Leaf", "base": "Derived"},
        ],
        "objects": [{"id": "p", "static_type": "Base", "dynamic_type": "Leaf"},
                    {"id": "leaf", "static_type": "Leaf", "dynamic_type": "Leaf"}],
    }, seed=1)
    virtual = engine.transition(initial, "call_virtual", {"object_id": "p", "method_name": "speak"})
    static = engine.transition(virtual, "call_non_virtual", {"object_id": "p", "method_name": "label"})
    inherited = engine.transition(static, "call_non_virtual", {"object_id": "leaf", "method_name": "label"})
    assert initial["last_call"] is None
    assert engine.public_view(virtual)["last_call"]["resolved_in"] == "Derived"
    assert engine.public_view(static)["last_call"]["resolved_in"] == "Base"
    assert engine.public_view(inherited)["last_call"]["resolved_in"] == "Derived"
    missing = engine.transition(virtual, "call_virtual", {"object_id": "p", "method_name": "missing"})
    assert engine.public_view(missing)["last_call"]["resolved_in"] is None


def test_cpp_dispatch_malformed_cycle_terminates():
    from app.services.simulation_engines import CppPolymorphismEngine
    engine = CppPolymorphismEngine()
    initial = engine.initialize({
        "classes": [{"name": "A", "base": "B"}, {"name": "B", "base": "A"}],
        "objects": [{"id": "p", "static_type": "A", "dynamic_type": "B"}],
    }, seed=1)
    result = engine.transition(initial, "call_virtual", {"object_id": "p", "method_name": "unknown"})
    assert result["last_call"]["resolved_in"] is None
