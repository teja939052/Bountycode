"""OA MCQ scoring fails closed when its stored answer key is ambiguous."""

import pytest
from fastapi import HTTPException

from app.routes.oa import SubmitOAItem, _correct_position, _score_mcq


def test_oa_resolves_only_valid_integer_and_letter_keys():
    assert _correct_position({"options": ["first", "second"], "correct_index": 1}) == 1
    assert _correct_position({"options": ["first", "second"], "correct_index": "1"}) == 1
    assert _correct_position({"options": {"A": "first", "B": "second"}, "correct_index": "B"}) == 1
    assert _correct_position({"options": ["first", "second"], "correct_answer": "second"}) == 1
    assert _correct_position({"options": {"A": "first", "B": "second"}, "correct_answer": "B"}) == 1


def test_oa_does_not_invent_option_zero_for_missing_or_invalid_keys():
    invalid = [
        {"options": ["first", "second"]},
        {"options": ["first", "second"], "correct_index": True},
        {"options": ["first", "second"], "correct_index": -1},
        {"options": ["first", "second"], "correct_index": 2},
        {"options": ["same", "same"], "correct_answer": "same"},
        {"options": "first,second", "correct_index": 0},
    ]
    assert all(_correct_position(q) is None for q in invalid)


def test_oa_scoring_rejects_question_without_deterministic_key():
    with pytest.raises(HTTPException) as error:
        _score_mcq(SubmitOAItem(question_uid="q1", answer=0), {"options": ["first", "second"]})
    assert error.value.status_code == 409


def test_oa_valid_mcq_score_still_uses_resolved_key():
    item = SubmitOAItem(question_uid="q1", answer="B")
    question = {"options": {"A": "first", "B": "second"}, "correct_index": "B"}
    assert _score_mcq(item, question) > 0


@pytest.mark.asyncio
async def test_completed_oa_retry_returns_persisted_result_after_locked_lookup(monkeypatch):
    from uuid import uuid4

    from app.routes import oa

    attempt_id = uuid4()
    user_id = uuid4()
    stored_result = {"session_id": str(attempt_id), "overall_readiness": 72}
    calls = []

    class Service:
        def __init__(self, session):
            pass

        async def get_assessment_attempt(self, requested_id, *, lock=False):
            calls.append((requested_id, lock))
            return type("Attempt", (), {
                "user_id": user_id,
                "status": "completed",
                "attempt_metadata": {"result": stored_result},
            })()

    monkeypatch.setattr(oa, "PostgresAssessmentService", Service)
    result = await oa.complete_oa(
        str(attempt_id), body=None, user={"id": str(user_id)}, session=object()
    )

    assert calls == [(attempt_id, True)]
    assert result is stored_result


@pytest.mark.asyncio
async def test_completed_oa_rejects_late_integrity_signal_after_locked_lookup(monkeypatch):
    from uuid import uuid4

    from app.routes import oa

    attempt_id, user_id = uuid4(), uuid4()
    calls = []

    class Service:
        def __init__(self, session):
            pass

        async def get_assessment_attempt(self, requested_id, *, lock=False):
            calls.append((requested_id, lock))
            return type("Attempt", (), {
                "user_id": user_id,
                "status": "completed",
                "attempt_metadata": {"integrity_enabled": True},
            })()

    class Session:
        async def execute(self, _statement):
            raise AssertionError("completed attempts must not be mutated")

    monkeypatch.setattr(oa, "PostgresAssessmentService", Service)
    result = await oa.record_integrity_signal(
        oa.IntegritySignal(session_id=str(attempt_id), event="blur", at=1.0),
        user={"id": str(user_id)}, session=Session(),
    )

    assert calls == [(attempt_id, True)]
    assert result["recorded"] is False


@pytest.mark.asyncio
async def test_oa_answer_updates_only_owned_session_questions_under_row_lock(monkeypatch):
    from datetime import datetime, timedelta, timezone
    from uuid import uuid4

    from app.routes import oa

    attempt_id, user_id = uuid4(), uuid4()
    attempt = type("Attempt", (), {
        "id": attempt_id,
        "user_id": user_id,
        "status": "in_progress",
        "attempt_metadata": {
            "ends_at": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
            "questions": [
                {"question_uid": "aptitude-0", "section": "aptitude", "kind": "mcq",
                 "difficulty": "easy", "topic": "percentages", "_correct_index": 1},
            ],
            "answers": {},
        },
    })()
    lookups = []

    class Service:
        def __init__(self, session):
            pass

        async def get_assessment_attempt(self, requested_id, *, lock=False):
            lookups.append((requested_id, lock))
            return attempt

    class Session:
        flushed = False

        async def flush(self):
            self.flushed = True

    session = Session()
    monkeypatch.setattr(oa, "PostgresAssessmentService", Service)
    result = await oa.submit_oa_answer(
        oa.SubmitOABatch(session_id=str(attempt_id), items=[
            oa.SubmitOAItem(question_uid="aptitude-0", answer="B", time_taken=12),
            oa.SubmitOAItem(question_uid="not-in-session", answer="A"),
        ]),
        user={"id": str(user_id)}, session=session,
    )

    assert lookups == [(attempt_id, True)]
    assert result == {"received": 1, "session_id": str(attempt_id)}
    assert attempt.attempt_metadata["answers"]["aptitude-0"] == {
        "answer": "B", "language": None, "time_taken": 12, "test_cases": None,
        "section": "aptitude", "kind": "mcq", "difficulty": "easy", "topic": "percentages",
    }
    assert "not-in-session" not in attempt.attempt_metadata["answers"]
    assert session.flushed is True
