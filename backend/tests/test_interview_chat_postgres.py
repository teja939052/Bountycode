"""Interview chat persistence contract against an isolated PostgreSQL schema."""
from uuid import UUID

import pytest
from sqlalchemy import select

from app.models.assessments import InterviewSession
from app.routes import interview_chat
from tests.pg_release_fixture import release_pg


@pytest.mark.asyncio
async def test_interview_chat_start_and_reload_persist_role_and_transcript(release_pg, monkeypatch):
    factory, user_id = release_pg

    async def chat_completion(*args, **kwargs):
        return "Welcome. Tell me how you would approach this problem."

    monkeypatch.setattr(interview_chat, "chat_completion", chat_completion)
    async with factory.begin() as session:
        created = await interview_chat.start_chat_interview(
            interview_chat.StartChatInterview(
                job_role="Backend Engineer", company_target="general", round_type="service"
            ),
            user={"id": str(user_id)},
            session=session,
        )

    async with factory() as session:
        result = await interview_chat.get_session(
            created["session_id"], user={"id": str(user_id)}, session=session
        )
        stored = await session.scalar(
            select(InterviewSession).where(
                InterviewSession.id == UUID(created["session_id"])
            )
        )

    assert result["session"]["job_role"] == "Backend Engineer"
    assert result["session"]["turn_count"] == 0
    assert result["session"]["messages"][0]["content"] == created["opener"]
    assert stored is not None and stored.role == "Backend Engineer"
    assert stored.attempt_metadata["messages"][0]["content"] == created["opener"]
