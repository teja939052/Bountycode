"""Interview chat percentage grades must respect canonical reward scale."""
from uuid import uuid4

import pytest

from app.models.assessments import InterviewSession
from app.routes import interview_chat


@pytest.mark.asyncio
@pytest.mark.parametrize("percent,expected", [(100, 10.0), (60, 6.0), (0, 0.0)])
async def test_interview_chat_normalizes_reward_and_uses_session_idempotency(
    monkeypatch, percent, expected,
):
    user_id, session_id = uuid4(), uuid4()
    chat_session = InterviewSession(
        id=session_id, user_id=user_id, interview_type="technical", company="general",
        difficulty="medium", status="in_progress",
    )
    metadata = {"messages": [
        {"role": "user", "content": "Candidate response"},
        {"role": "assistant", "content": "Next question"},
    ]}
    calls = {"reward": [], "interview": []}

    class InterviewRepo:
        async def create(self, payload):
            calls["interview"].append(payload)

    class AssessmentService:
        def __init__(self, session):
            self.interview_repo = InterviewRepo()

    class Session:
        async def execute(self, statement):
            calls["updated"] = statement

    async def load_own_session(service, wanted_id, wanted_user, *, lock=False):
        assert wanted_id == str(session_id)
        assert wanted_user == str(user_id)
        assert lock is True
        return chat_session, metadata

    async def chat_completion(*args, **kwargs):
        return "evaluation"

    async def record_practice(session, uid, activity, score, metadata=None, role="sde", idempotency_key=None):
        calls["reward"].append((uid, activity, score, role, idempotency_key))
        return {"xp_gained": 9}

    monkeypatch.setattr(interview_chat, "PostgresAssessmentService", AssessmentService)
    monkeypatch.setattr(interview_chat, "_load_own_session", load_own_session)
    monkeypatch.setattr(interview_chat, "chat_completion", chat_completion)
    monkeypatch.setattr(interview_chat, "parse_json", lambda _raw: {
        "overall_score": percent,
        "breakdown": {"communication": percent, "technical_depth": percent,
                      "problem_solving": percent, "pace_and_precision": percent},
        "strengths": ["clear"], "improvements": ["add detail"], "verdict": "Keep going.",
    })
    monkeypatch.setattr(interview_chat, "pg_record_practice", record_practice)

    result = await interview_chat.end_session(
        str(session_id), user={"id": str(user_id), "role": "sde"}, session=Session(),
    )
    assert result["final_score"] == percent
    assert calls["reward"] == [(
        str(user_id), "interview", expected, "sde", f"interview-chat:{session_id}",
    )]
