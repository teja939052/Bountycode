"""Safe, server-backed resume projection for Mock OA sessions."""

from types import SimpleNamespace
from uuid import uuid4

from app.routes.oa import _resume_oa_payload


def test_resume_projection_keeps_answer_keys_private_and_restores_owned_answers():
    session_id = uuid4()
    attempt = SimpleNamespace(
        id=session_id,
        company="tcs",
        role="swe",
        mode="calm",
        integrity_enabled=False,
        status="in_progress",
        duration_minutes=30,
        ends_at=None,
        blueprint={
            "aptitude": 1.0,
            "__runtime": {
                "track": "foundation",
                "engine_version": "test",
                "blueprint_version": "tcs:test",
                "duration_minutes": 30,
                "ends_at": "2026-12-27T05:00:00+00:00",
                "answers": {
                    "aptitude-0": {
                        "answer": 2,
                        "time_taken": 11,
                        "_correct_index": 1,
                    },
                    "not-in-session": {"answer": "ignored"},
                },
            },
        },
        questions=[
            {
                "question_uid": "aptitude-0",
                "question": "What is 1 + 1?",
                "options": ["1", "2"],
                "_correct_index": 1,
                "_explanation": "Private grading explanation",
            }
        ],
    )

    payload = _resume_oa_payload(attempt)

    assert payload["session_id"] == str(session_id)
    assert payload["status"] == "in_progress"
    assert payload["answered_question_ids"] == ["aptitude-0"]
    assert payload["answers"] == {"aptitude-0": {"answer": 2, "time_taken": 11}}
    assert payload["questions"] == [{
        "question_uid": "aptitude-0",
        "question": "What is 1 + 1?",
        "options": ["1", "2"],
    }]
    assert "__runtime" not in payload["blueprint"]
