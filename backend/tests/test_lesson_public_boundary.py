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
