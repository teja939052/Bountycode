from uuid import uuid4
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.routes import interview_chat


@pytest.mark.asyncio
async def test_invalid_interview_report_does_not_complete_session_or_award_xp(monkeypatch):
    session_id, user_id = uuid4(), uuid4()
    chat_session = SimpleNamespace(
        id=session_id, interview_type="technical", company="general", difficulty="medium",
        status="in_progress", role="Software Engineer",
    )
    metadata = {"messages": [
        {"role": "user", "content": "I would test edge cases."},
        {"role": "assistant", "content": "What about scale?"},
    ]}
    calls = {"execute": 0, "reward": 0}

    class InterviewRepo:
        async def create(self, payload):
            raise AssertionError("invalid evaluation must not create evidence")

    class AssessmentService:
        def __init__(self, session):
            self.interview_repo = InterviewRepo()

    class Session:
        async def execute(self, statement):
            calls["execute"] += 1

    async def load_own_session(*args, **kwargs):
        return chat_session, metadata

    async def chat_completion(*args, **kwargs):
        return "unparseable"

    async def award(*args, **kwargs):
        calls["reward"] += 1

    monkeypatch.setattr(interview_chat, "PostgresAssessmentService", AssessmentService)
    monkeypatch.setattr(interview_chat, "_load_own_session", load_own_session)
    monkeypatch.setattr(interview_chat, "chat_completion", chat_completion)
    monkeypatch.setattr(interview_chat, "parse_json", lambda raw: (_ for _ in ()).throw(ValueError("bad json")))
    monkeypatch.setattr(interview_chat, "pg_record_practice", award)

    with pytest.raises(HTTPException) as error:
        await interview_chat.end_session(
            str(session_id), user={"id": str(user_id), "role": "sde"}, session=Session(),
        )
    assert error.value.status_code == 502
    assert calls == {"execute": 0, "reward": 0}
