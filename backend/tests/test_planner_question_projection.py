"""Regression coverage for the planner-only question projection."""
from unittest.mock import patch

from app.services import question_store


def test_planner_projection_contains_only_scheduler_metadata():
    question = {
        "id": "q1", "version": "v1", "format": "single", "difficulty": "beginner",
        "skill_id": "python.loops", "estimated_minutes": 5, "language": "python",
        "question": "What is printed?", "title": "", "companies": ["TCS"],
        "options": ["1", "2"], "correct_index": 0, "hints": ["private"],
        "explanation": "private", "test_cases": ["private"],
    }
    result = question_store._planner_projection(question)
    assert result == {
        "id": "q1", "version": "v1", "format": "single", "difficulty": "beginner",
        "skill_id": "python.loops", "estimated_minutes": 5, "language": "python",
        "title": "What is printed?", "companies": ["TCS"],
    }
    result["companies"].append("Other")
    assert question["companies"] == ["TCS"]


def test_planner_catalog_excludes_reserved_and_unresolved_questions():
    ids = ["public", "reserved", "protocol", "check", "code", "revoked", "invalid_skill"]
    rows = [
        {"question_id": qid, "content_bank": "bank",
         "canonical_skill_id": "invalid" if qid == "invalid_skill" else "python.loops"}
        for qid in ids
    ]
    def resolve(raw, metadata):
        qid = metadata["question_id"]
        if qid == "revoked":
            return None
        question = {"id": qid, "format": "single", "question": "Example",
                    "skill_id": "python.loops", "version": "v1", "estimated_minutes": 5}
        if qid == "reserved":
            question["assessment_only"] = True
        if qid == "protocol":
            question["cognitive_protocol"] = {}
        if qid == "check":
            question["cognitive_check"] = {}
        if qid == "code":
            question["format"] = "code"
        return question
    with patch.object(question_store, "is_canonical", side_effect=lambda s: s == "python.loops"), \
         patch.object(question_store, "get_source_question", return_value={"source": True}), \
         patch.object(question_store, "resolve_release", side_effect=resolve) as resolver:
        result = question_store._resolve_planner_rows(rows)
    assert [q["id"] for q in result] == ["public"]
    assert resolver.call_count == len(ids) - 1
