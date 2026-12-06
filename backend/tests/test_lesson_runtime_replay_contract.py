"""Process-local replay contract; not a PostgreSQL durability test."""
from types import SimpleNamespace

import pytest

from app.services import lesson_runtime as runtime


@pytest.fixture
def engine(monkeypatch):
    lesson = SimpleNamespace(id="test-replay", steps=[
        SimpleNamespace(step_type="explain", simulation_engine_id=None),
    ])
    monkeypatch.setattr(runtime, "get_lesson_by_id", lambda key: lesson if key == lesson.id else None)
    monkeypatch.setattr(runtime, "is_servable", lambda key: True)
    return runtime.LessonRuntime()


def test_final_step_replay_returns_original_without_new_submission(engine):
    session = engine.start_session("owner", "test-replay")
    payload = {"submission_id": "once"}
    first, error = engine.submit_interaction(session.session_id, "owner", "continue", payload)
    assert error is None and session.completed
    replay, error = engine.submit_interaction(session.session_id, "owner", "continue", payload)
    assert error is None and replay == first
    assert replay is not first and len(session.submissions) == 1
    replay.feedback = "changed"
    again, error = engine.submit_interaction(session.session_id, "owner", "continue", payload)
    assert error is None and again.feedback == first.feedback


def test_same_id_different_action_or_payload_conflicts(engine):
    session = engine.start_session("owner", "test-replay")
    payload = {"submission_id": "once", "value": 1}
    engine.submit_interaction(session.session_id, "owner", "continue", payload)
    for action, changed in [
        ("other", payload),
        ("continue", {"submission_id": "once", "value": 2}),
    ]:
        result, error = engine.submit_interaction(session.session_id, "owner", action, changed)
        assert result is None and error == "submission_conflict"
    assert len(session.submissions) == 1


def test_ownership_and_quarantine_checked_before_replay(engine, monkeypatch):
    session = engine.start_session("owner", "test-replay")
    payload = {"submission_id": "once"}
    engine.submit_interaction(session.session_id, "owner", "continue", payload)
    assert engine.submit_interaction(session.session_id, "other", "continue", payload)[1] == "session_ownership_mismatch"
    monkeypatch.setattr(runtime, "is_servable", lambda key: False)
    assert engine.submit_interaction(session.session_id, "owner", "continue", payload)[1] == "lesson_quarantined"
    with pytest.raises(ValueError):
        engine.start_session("owner", "test-replay")


def test_quarantine_blocks_resume_of_unfinished_session(engine, monkeypatch):
    engine.start_session("owner", "test-replay")
    monkeypatch.setattr(runtime, "is_servable", lambda key: False)
    with pytest.raises(ValueError):
        engine.start_session("owner", "test-replay")
