"""The student MCQ workspace must persist evidence through the canonical writer."""

from uuid import uuid4

import pytest

from app.routes import questions


class _Session:
    def __init__(self):
        self.events = []

    async def commit(self):
        self.events.append("commit")


@pytest.mark.asyncio
async def test_workspace_answer_records_server_graded_learning_before_commit(monkeypatch):
    user_id = uuid4()
    session_id = uuid4()
    session = _Session()
    writer_calls = []

    async def start(_session, _user_id, _question_id):
        return {
            "session_id": str(session_id),
            "question": {
                "id": "mcq-1",
                "version": "v2",
                "format": "single",
                "options": [{"id": "0", "text": "No"}, {"id": "1", "text": "Yes"}],
            },
        }

    async def answer(*_args):
        return {
            "review": {"correct": True},
            "result": {"feedback": "Correct."},
            "hints": [],
        }

    async def get_grading_question(*_args, **_kwargs):
        return {"id": "mcq-1", "version": "v2", "skill_id": "aptitude.quantitative", "source": "reviewed-bank"}

    class _Learning:
        async def record_activity(self, **kwargs):
            writer_calls.append(kwargs)
            return {
                "event_id": "attempt-1",
                "repair_id": None,
                "mastery_after": "level_2",
                "deduplicated": False,
                "bkt_updated": True,
            }

    monkeypatch.setattr(questions.released_practice, "start", start)
    monkeypatch.setattr(questions.released_practice, "answer", answer)
    monkeypatch.setattr(questions.question_store, "get_grading_question", get_grading_question)
    monkeypatch.setattr(questions, "PostgresLearningService", lambda _session: _Learning())

    result = await questions.answer_question_workspace(
        "mcq-1",
        questions.WorkspaceAnswer(answer="1", time_taken=12),
        user={"id": str(user_id)},
        session=session,
    )

    assert result["attempt_id"] == "attempt-1"
    assert result["learning"]["evidence_type"] == "independent"
    assert writer_calls[0]["user_id"] == user_id
    assert writer_calls[0]["activity_data"]["_bound_encounter"] is True
    assert writer_calls[0]["activity_data"]["server_graded"] is True
    assert writer_calls[0]["activity_data"]["time_spent_seconds"] == 12
    assert writer_calls[0]["assessment_session_id"] == session_id
    assert session.events == ["commit"]
