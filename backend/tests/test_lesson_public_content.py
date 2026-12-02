"""Regression tests for pre-attempt lesson content exposure."""
from copy import deepcopy

from app.content.lesson_public import public_lesson_content


def test_legacy_projection_preserves_authoritative_grading_material():
    lesson = {"id": "example", "steps": [
        {"step_type": "explain", "content": "Read this", "explanation": "Teaching"},
        {"step_type": "predict_output", "question": "Choose",
         "options": [{"id": "a", "text": "One", "correct": True},
                     {"id": "b", "text": "Two", "correct": False}],
         "correct_index": 0, "answer": "One",
         "explanation": "One is correct",
         "misconception_feedback": {"b": "Try again"},
         "repair_steps": [{"answer": "One"}]},
        {"step_type": "code_lab", "starter": "pass",
         "test_cases": [{"input": [1], "expected": 2}],
         "hidden_testcases": [{"input": [2], "expected": 3}],
         "solution": "return x + 1"},
    ]}
    original = deepcopy(lesson)
    public = public_lesson_content(lesson)
    assert lesson == original
    assert public["steps"][0]["explanation"] == "Teaching"
    assert public["steps"][1] == {
        "step_type": "predict_output", "question": "Choose",
        "options": [{"id": "a", "text": "One"}, {"id": "b", "text": "Two"}],
    }
    assert public["steps"][2] == {
        "step_type": "code_lab", "starter": "pass",
        "test_cases": [{"input": [1], "expected": 2}],
    }
    public["steps"][1]["options"][0]["text"] = "changed"
    assert lesson == original


def test_versioned_package_keeps_renderer_contract():
    lesson = {"lesson_id": "pkg", "skill_id": "coding.variables",
              "activities": [{
                  "id": "a", "scored": True, "assessment_ref": "opaque-ref",
                  "parameters": {"array": [1, 2], "answer_key": 2,
                                 "nested": [{"correct_answer": 2, "label": "x"}]},
              }]}
    public = public_lesson_content(lesson)
    assert public["activities"][0] == {
        "id": "a", "scored": True, "assessment_ref": "opaque-ref",
        "parameters": {"array": [1, 2], "nested": [{"label": "x"}]},
    }
    assert lesson["activities"][0]["parameters"]["answer_key"] == 2


def test_empty_and_nested_content():
    assert public_lesson_content({"steps": []}) == {"steps": []}
    assert public_lesson_content({"private_data": {"secret": 1}}) == {}
