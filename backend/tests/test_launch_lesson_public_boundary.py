"""Integration regressions for the current public lesson projection.

Adapted from review/lesson-runtime-content-boundary to the stricter current
contract: test_cases are private, not a public example field.
These tests do not establish route coverage or semantic safety of prose.
"""
from copy import deepcopy

from app.content.lesson_public import public_lesson_content


def test_projection_does_not_mutate_grading_source():
    lesson = {"id": "example", "steps": [
        {"step_type": "explain", "content": "Read this", "explanation": "Teaching"},
        {"step_type": "predict_output", "question": "Choose",
         "options": [{"id": "a", "text": "One", "correct": True},
                     {"id": "b", "text": "Two", "correct": False}],
         "correct_index": 0, "answer": "One", "explanation": "One is correct",
         "misconception_feedback": {"b": "Try again"},
         "repair_steps": [{"answer": "One"}]},
        {"step_type": "code_lab", "starter": "pass",
         "test_cases": [{"input": [1], "expected": 2}],
         "hidden_testcases": [{"input": [2], "expected": 3}],
         "solution": "return x + 1"},
    ]}
    original = deepcopy(lesson)
    public = public_lesson_content(lesson)
    assert public["steps"][0]["explanation"] == "Teaching"
    assert public["steps"][1] == {
        "step_type": "predict_output", "question": "Choose",
        "options": [{"id": "a", "text": "One"}, {"id": "b", "text": "Two"}],
    }
    assert public["steps"][2] == {"step_type": "code_lab", "starter": "pass"}
    public["steps"][1]["options"][0]["text"] = "changed"
    assert lesson == original


def test_versioned_activity_preserves_renderer_identity():
    lesson = {"lesson_id": "pkg", "skill_id": "coding.variables",
              "activities": [{"id": "a", "scored": True,
                              "assessment_ref": "opaque-ref",
                              "parameters": {"array": [1, 2], "answer_key": 2,
                                             "nested": [{"correct_answer": 2, "label": "x"}]}}]}
    public = public_lesson_content(lesson)
    assert public["activities"][0] == {
        "id": "a", "scored": True, "assessment_ref": "opaque-ref",
        "parameters": {"array": [1, 2], "nested": [{"label": "x"}]},
    }
    assert lesson["activities"][0]["parameters"]["answer_key"] == 2


def test_assessment_feedback_hidden_before_attempt():
    lesson = {"assessment": {"questions": [{
        "id": "q1", "question": "Select", "options": ["A", "B"],
        "correct_index": 0, "explanation": "secret", "hints": ["hint"],
        "feedback": "secret", "formula": "secret", "code": "secret",
        "rubric": "secret", "expected_output": "secret",
    }]}}
    assert public_lesson_content(lesson)["assessment"]["questions"] == [
        {"id": "q1", "question": "Select", "options": ["A", "B"]}
    ]
    assert lesson["assessment"]["questions"][0]["correct_index"] == 0


def test_falsey_answers_still_hide_post_attempt_feedback():
    lesson = {"steps": [{"answer": 0, "explanation": "secret", "repair_steps": ["secret"]}]}
    assert public_lesson_content(lesson) == {"steps": [{}]}


def test_empty_and_nested_private_fields():
    assert public_lesson_content({"steps": []}) == {"steps": []}
    assert public_lesson_content({"private_data": {"secret": 1}}) == {}
