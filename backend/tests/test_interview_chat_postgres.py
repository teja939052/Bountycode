"""Interview chat persistence contract against an isolated PostgreSQL schema."""
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.models.assessments import InterviewSession
from app.routes import interview_chat
from tests.pg_release_fixture import isolated_pg_engine, release_pg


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


@pytest.mark.asyncio
async def test_interview_chat_migration_adds_jsonb_metadata_and_role_idempotently(isolated_pg_engine):
    from pathlib import Path

    from sqlalchemy import text

    schema = "interview_chat_migration_" + uuid4().hex
    migration = (
        Path(__file__).resolve().parents[1]
        / "supabase/migrations/20270102134500_interview_chat_session_metadata.sql"
    ).read_text()
    async with isolated_pg_engine.connect() as connection:
        transaction = await connection.begin()
        try:
            await connection.execute(text(f"CREATE SCHEMA {schema}"))
            await connection.execute(text(f"SET LOCAL search_path TO {schema}"))
            await connection.execute(text("CREATE TABLE interview_sessions (id uuid PRIMARY KEY)"))
            statements = [part.strip() for part in migration.split(";") if part.strip()]
            for statement in statements:
                await connection.execute(text(statement))
            for statement in statements:
                await connection.execute(text(statement))
            columns = dict((await connection.execute(text(
                "SELECT column_name, data_type FROM information_schema.columns "
                "WHERE table_schema = :schema AND table_name = 'interview_sessions'"
            ), {"schema": schema})).all())
            assert columns["role"] == "character varying"
            assert columns["attempt_metadata"] == "jsonb"
        finally:
            await transaction.rollback()


@pytest.mark.asyncio
async def test_interview_chat_completion_retry_returns_saved_report_and_one_reward(
    release_pg, monkeypatch
):
    from uuid import UUID

    from sqlalchemy import func, select, update
    from app.models.gamification import XPEventLedger

    factory, user_id = release_pg

    async def start_reply(*args, **kwargs):
        return "Welcome. Tell me about your approach."

    monkeypatch.setattr(interview_chat, "chat_completion", start_reply)
    async with factory.begin() as session:
        created = await interview_chat.start_chat_interview(
            interview_chat.StartChatInterview(job_role="Backend Engineer"),
            user={"id": str(user_id)}, session=session,
        )
        row_id = UUID(created["session_id"])
        row = await session.scalar(select(InterviewSession).where(InterviewSession.id == row_id))
        metadata = dict(row.attempt_metadata)
        metadata["messages"] += [
            {"role": "user", "content": "I would measure and test."},
            {"role": "assistant", "content": "What trade-offs?"},
        ]
        await session.execute(
            update(InterviewSession)
            .where(InterviewSession.id == row_id)
            .values(attempt_metadata=metadata)
        )

    async def evaluate_reply(*args, **kwargs):
        return "evaluation"

    monkeypatch.setattr(interview_chat, "chat_completion", evaluate_reply)
    monkeypatch.setattr(interview_chat, "parse_json", lambda _raw: {
        "overall_score": 80,
        "breakdown": {"communication": 80, "technical_depth": 80,
                      "problem_solving": 80, "pace_and_precision": 80},
        "strengths": ["clear"], "improvements": [], "verdict": "Good reasoning.",
    })
    async with factory.begin() as session:
        first = await interview_chat.end_session(
            created["session_id"], user={"id": str(user_id), "role": "sde"}, session=session
        )
    async with factory.begin() as session:
        retry = await interview_chat.end_session(
            created["session_id"], user={"id": str(user_id), "role": "sde"}, session=session
        )
        ledger_count = await session.scalar(select(func.count()).select_from(XPEventLedger).where(
            XPEventLedger.user_id == user_id,
            XPEventLedger.idempotency_key == f"interview-chat:{row_id}",
        ))

    assert first["final_score"] == retry["final_score"] == 80
    assert first["report"] == retry["report"]
    assert first["xp_gained"] > 0
    assert retry["xp_gained"] == 0
    assert ledger_count == 1
