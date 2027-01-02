"""Concurrent booking completion persists feedback and one canonical reward."""
import asyncio
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import select, func, text
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.models.assessments import InterviewBooking
from app.models.gamification import XPEventLedger
from app.models.identity import User
from app.routes import interview_booking
from tests.pg_release_fixture import isolated_pg_engine


@pytest.mark.asyncio
async def test_concurrent_booking_submit_persists_one_completion_and_reward(isolated_pg_engine, monkeypatch):
    factory = async_sessionmaker(isolated_pg_engine, expire_on_commit=False)
    user_id, booking_id = uuid4(), uuid4()
    async with factory.begin() as session:
        session.add(User(id=user_id, email="booking-race@example.invalid", name="Booking race",
                         password_hash="fixture"))
        session.add(InterviewBooking(
            id=booking_id, user_id=user_id, company="general", role="SDE",
            interview_type="technical", status="in_progress", scheduled_at=datetime.now(timezone.utc),
            duration_minutes=30, notes='[{"id":"q1","question":"Explain"}]',
        ))

    async def evaluate_answer(*args, **kwargs):
        return {"score": 7, "strengths": ["clear"], "improvements": ["add trade-offs"]}

    monkeypatch.setattr(interview_booking, "evaluate_answer", evaluate_answer)
    request = interview_booking.SubmitAnswersRequest(answers=[
        {"question_id": "q1", "answer_text": "A considered answer", "time_taken_seconds": 30}
    ])

    async def submit_once():
        async with factory() as session:
            try:
                result = await interview_booking.submit_booking_answers(
                    str(booking_id), request, user={"id": str(user_id), "role": "sde"}, session=session,
                )
                await session.commit()
                return result
            except HTTPException as error:
                await session.rollback()
                return error

    results = await asyncio.gather(submit_once(), submit_once())
    successes = [value for value in results if isinstance(value, dict)]
    conflicts = [value for value in results if isinstance(value, HTTPException)]
    assert len(successes) == len(conflicts) == 1
    assert conflicts[0].status_code == 400

    async with factory() as session:
        booking = await session.get(InterviewBooking, booking_id)
        ledger_count = await session.scalar(select(func.count()).select_from(XPEventLedger).where(
            XPEventLedger.user_id == user_id,
            XPEventLedger.idempotency_key == f"interview-booking:{booking_id}"))
        detail = await interview_booking.get_booking_detail(
            str(booking_id), user={"id": str(user_id)}, session=session,
        )
        history = await interview_booking.get_booking_history(
            page=1, limit=20, status="completed", user={"id": str(user_id)}, session=session,
        )
        stats = await interview_booking.get_booking_stats(user={"id": str(user_id)}, session=session)
        detail = await interview_booking.get_booking_detail(
            str(booking_id), user={"id": str(user_id)}, session=session,
        )
    assert booking.status == "completed"
    assert booking.score == 7
    assert booking.ai_feedback["overall_score"] == 7.0
    assert detail["ai_feedback"]["overall_score"] == 7.0
    assert ledger_count == 1


@pytest.mark.asyncio
async def test_interview_feedback_migration_adds_jsonb_column_idempotently(isolated_pg_engine):
    schema = "interview_migration_" + uuid4().hex
    migration = (Path(__file__).resolve().parents[1] / "supabase/migrations/20270102123000_interview_booking_feedback.sql").read_text()
    async with isolated_pg_engine.connect() as connection:
        transaction = await connection.begin()
        try:
            await connection.execute(text(f"CREATE SCHEMA {schema}"))
            await connection.execute(text(f"SET LOCAL search_path TO {schema}"))
            await connection.execute(text(
                "CREATE TABLE interview_bookings (id uuid PRIMARY KEY, score integer, notes text)"
            ))
            statements = [item.strip() for item in migration.split(";") if item.strip()]
            for statement in statements:
                await connection.execute(text(statement))
            for statement in statements:
                await connection.execute(text(statement))
            data_type = await connection.scalar(text(
                "SELECT data_type FROM information_schema.columns "
                "WHERE table_schema = :schema AND table_name = 'interview_bookings' "
                "AND column_name = 'ai_feedback'"
            ), {"schema": schema})
            assert data_type == "jsonb"
        finally:
            await transaction.rollback()
