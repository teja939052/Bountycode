from copy import deepcopy
from app.content.lesson_public import public_lesson_content


def test_nested_grading_data_removed_without_mutating_source():
    lesson = {
        "steps": [
            {"step_type": "explain", "content": "Teaching prose"},
            {"step_type": "practice", "options": [{"text": "A", "is_correct": True}],
             "correct_index": 0, "explanation": "Private explanation",
             "simulation": {"private_data": {"answer": 1}}},
        ],
        "assessment": {"mastery_threshold": 0.7, "questions": [
            {"question": "Choose", "options": ["A", "B"], "correct_index": 0,
             "explanation": "Private", "hints": ["Private"]}]},
    }
    original = deepcopy(lesson)
    result = public_lesson_content(lesson)
    assert lesson == original
    assert result["steps"][0]["content"] == "Teaching prose"
    assert result["steps"][1]["options"] == [{"text": "A"}]
    assert "explanation" not in result["steps"][1]
    assert result["steps"][1]["simulation"] == {}
    assert result["assessment"]["mastery_threshold"] == 0.7
    assert result["assessment"]["questions"] == [{"question": "Choose", "options": ["A", "B"]}]


def test_list_assessment_redaction():
    result = public_lesson_content({"assessment": [
        {"question": "Q", "answer": "A", "feedback": "private", "hint": "private"}
    ]})
    assert result["assessment"] == [{"question": "Q"}]


def test_hidden_test_payloads_never_cross_public_boundary():
    source = {"steps": [
        {"step_type": "code_lab", "hidden_tests": 3},
        {"step_type": "code_lab", "hidden_tests": [{"input": "secret", "expected": "secret"}],
         "nested": {"private_solution": "secret", "private_solutions": ["secret"]}},
        {"hidden_tests": {"case": "secret"}},
        {"hidden_tests": True},
    ]}
    original = deepcopy(source)
    public = public_lesson_content(source)
    assert source == original
    assert public["steps"][0]["hidden_tests"] == 3
    assert "hidden_tests" not in public["steps"][1]
    assert public["steps"][1]["nested"] == {}
    assert "hidden_tests" not in public["steps"][2]
    assert "hidden_tests" not in public["steps"][3]


def test_expected_is_private_within_scored_steps_and_assessment_only():
    source = {"steps": [
        {"step_type": "explain", "expected": "public teaching input"},
        {"step_type": "predict", "nested": [{"expected": "secret"}]},
        {"scored": True, "parameters": {"nested": {"expected": 42}}},
    ], "assessment": {"questions": [{"nested": {"expected": "private"}}]}}
    original = deepcopy(source)
    public = public_lesson_content(source)
    assert source == original
    assert public["steps"][0]["expected"] == "public teaching input"
    assert public["steps"][1]["nested"] == [{}]
    assert public["steps"][2]["parameters"]["nested"] == {}
    assert public["assessment"]["questions"][0]["nested"] == {}
