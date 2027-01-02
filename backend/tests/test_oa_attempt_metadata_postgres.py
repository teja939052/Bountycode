"""OA persisted scorecard and metadata migration PostgreSQL coverage."""
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import select, text

from app.models.assessments import AssessmentAttempt
from app.models.content import AssessmentDefinition
from app.routes import oa
from tests.pg_release_fixture import isolated_pg_engine, release_pg


@pytest.mark.asyncio
async def test_completed_oa_retry_reads_persisted_scorecard_from_postgres(release_pg):
    factory, user_id = release_pg
    stored_result = {"session_id": "fixture", "overall_readiness": 74, "scorecard": []}
    async with factory.begin() as session:
        definition = AssessmentDefinition(
            name=f"oa-metadata-{uuid4().hex}", assessment_type="coding", difficulty="medium",
            time_limit_minutes=30, question_count=1,
        )
        session.add(definition)
        await session.flush()
        attempt = AssessmentAttempt(
            user_id=user_id, assessment_id=definition.id, status="completed", score=74,
            attempt_metadata={},
        )
        session.add(attempt)
        await session.flush()
        attempt_id = attempt.id
        stored_result = {"session_id": str(attempt_id), "overall_readiness": 74, "scorecard": []}
        attempt.attempt_metadata = {"result": stored_result}

    async with factory() as session:
        result = await oa.complete_oa(
            str(attempt_id), body=None, user={"id": str(user_id)}, session=session
        )

    assert result == stored_result


@pytest.mark.asyncio
async def test_assessment_attempt_metadata_migration_is_idempotent(isolated_pg_engine):
    schema = "oa_metadata_migration_" + uuid4().hex
    migration = (
        Path(__file__).resolve().parents[1]
        / "supabase/migrations/20270102140000_assessment_attempt_metadata.sql"
    ).read_text()
    async with isolated_pg_engine.connect() as connection:
        transaction = await connection.begin()
        try:
            await connection.execute(text(f"CREATE SCHEMA {schema}"))
            await connection.execute(text(f"SET LOCAL search_path TO {schema}"))
            await connection.execute(text("CREATE TABLE assessment_attempts (id uuid PRIMARY KEY)"))
            statements = [part.strip() for part in migration.split(";") if part.strip()]
            for statement in statements:
                await connection.execute(text(statement))
            for statement in statements:
                await connection.execute(text(statement))
            data_type = await connection.scalar(text(
                "SELECT data_type FROM information_schema.columns "
                "WHERE table_schema = :schema AND table_name = 'assessment_attempts' "
                "AND column_name = 'attempt_metadata'"
            ).bindparams(schema=schema))
            assert data_type == "jsonb"
        finally:
            await transaction.rollback()


@pytest.mark.asyncio
async def test_oa_answer_route_persists_only_session_questions(release_pg):
    from datetime import datetime, timedelta, timezone

    factory, user_id = release_pg
    definition_id = oa.OA_ASSESSMENT_DEFINITION_ID
    async with factory.begin() as session:
        session.add(AssessmentDefinition(
            id=definition_id, name="OA session fixture", assessment_type="mock_oa",
            difficulty="mixed", time_limit_minutes=90, question_count=20,
        ))
        await session.flush()
        attempt = AssessmentAttempt(
            user_id=user_id, assessment_id=definition_id, status="in_progress",
            attempt_metadata={
                "company": "general",
                "ends_at": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
                "questions": [{
                    "question_uid": "aptitude-0", "section": "aptitude", "kind": "mcq",
                    "difficulty": "easy", "topic": "percentages", "_correct_index": 1,
                }],
                "answers": {},
            },
        )
        session.add(attempt)
        await session.flush()
        attempt_id = attempt.id

    async with factory.begin() as session:
        response = await oa.submit_oa_answer(
            oa.SubmitOABatch(session_id=str(attempt_id), items=[
                oa.SubmitOAItem(question_uid="aptitude-0", answer="B", time_taken=12),
                oa.SubmitOAItem(question_uid="not-in-session", answer="A"),
            ]),
            user={"id": str(user_id)}, session=session,
        )
        assert response == {"received": 1, "session_id": str(attempt_id)}

    async with factory() as session:
        stored = await session.get(AssessmentAttempt, attempt_id)
        assert stored.attempt_metadata["answers"] == {
            "aptitude-0": {
                "answer": "B", "language": None, "time_taken": 12, "test_cases": None,
                "section": "aptitude", "kind": "mcq", "difficulty": "easy", "topic": "percentages",
            }
        }
        assert stored.attempt_metadata["questions"][0]["_correct_index"] == 1


@pytest.mark.asyncio
async def test_oa_assessment_definition_migration_is_idempotent(isolated_pg_engine):
    schema = "oa_definition_migration_" + uuid4().hex
    migration = (
        Path(__file__).resolve().parents[1]
        / "supabase/migrations/20270102143000_oa_assessment_definition.sql"
    ).read_text()
    async with isolated_pg_engine.connect() as connection:
        transaction = await connection.begin()
        try:
            await connection.execute(text(f"CREATE SCHEMA {schema}"))
            await connection.execute(text(f"SET LOCAL search_path TO {schema}"))
            await connection.execute(text(
                "CREATE TABLE assessment_definitions ("
                "id uuid PRIMARY KEY, name varchar(255) NOT NULL, "
                "assessment_type varchar(50) NOT NULL, company_tags jsonb NOT NULL, "
                "topic_tags jsonb NOT NULL, difficulty varchar(50) NOT NULL, "
                "time_limit_minutes integer NOT NULL, question_count integer NOT NULL, "
                "is_active boolean NOT NULL DEFAULT true, "
                "created_at timestamptz NOT NULL DEFAULT now())"
            ))
            statements = [part.strip() for part in migration.split(";") if part.strip()]
            for statement in statements:
                await connection.execute(text(statement))
            for statement in statements:
                await connection.execute(text(statement))
            row = (await connection.execute(text(
                "SELECT name, assessment_type, is_active FROM assessment_definitions WHERE id = :id"
            ).bindparams(id=oa.OA_ASSESSMENT_DEFINITION_ID))).one()
            assert row == ("Online Assessment Session", "mock_oa", True)
        finally:
            await transaction.rollback()


@pytest.mark.asyncio
async def test_oa_start_persists_private_questions_and_returns_safe_projection(release_pg, monkeypatch):
    factory, user_id = release_pg
    question = {
        "question_uid": "aptitude-0", "section": "aptitude", "section_label": "Numerical Ability",
        "kind": "mcq", "question": "Choose the correct value.", "options": ["one", "two"],
        "_correct_index": 1, "_explanation": "Private rationale.",
        "trust_status": "verified", "time_limit": 120,
    }
    monkeypatch.setattr(oa, "_resolve_blueprint", lambda *_: {"aptitude": 1})
    monkeypatch.setattr(oa, "_blueprint_exact_distribution", lambda *_: None)
    monkeypatch.setattr(oa, "_distribute", lambda *_: {"aptitude": 1})
    monkeypatch.setattr(oa, "_scope_distribution", lambda distribution, *_: distribution)
    async def build_questions(*_args, **_kwargs):
        return [dict(question)]
    monkeypatch.setattr(oa, "_build_questions", build_questions)

    async with factory.begin() as session:
        session.add(AssessmentDefinition(
            id=oa.OA_ASSESSMENT_DEFINITION_ID, name="OA session fixture", assessment_type="mock_oa",
            difficulty="mixed", time_limit_minutes=90, question_count=20,
        ))
        await session.flush()
        result = await oa.start_oa(
            "general", oa.StartOARequest(total_questions=5, duration_minutes=10),
            user={"id": str(user_id), "plan": "pro"}, session=session,
        )
        attempt = await session.get(AssessmentAttempt, oa.UUID(result["session_id"]))

    assert result["ends_at"]
    assert result["total_questions"] == 1
    assert "_correct_index" not in result["questions"][0]
    assert "_explanation" not in result["questions"][0]
    assert attempt.assessment_id == oa.OA_ASSESSMENT_DEFINITION_ID
    assert attempt.attempt_metadata["questions"][0]["_correct_index"] == 1
    assert attempt.attempt_metadata["questions"][0]["_explanation"] == "Private rationale."


@pytest.mark.asyncio
async def test_oa_history_excludes_non_oa_assessment_attempts(release_pg):
    factory, user_id = release_pg
    async with factory.begin() as session:
        oa_definition = AssessmentDefinition(
            id=oa.OA_ASSESSMENT_DEFINITION_ID, name="OA history fixture", assessment_type="mock_oa",
            difficulty="mixed", time_limit_minutes=90, question_count=20,
        )
        unrelated_definition = AssessmentDefinition(
            name="Unrelated company mock", assessment_type="company_mock",
            difficulty="mixed", time_limit_minutes=180, question_count=3,
        )
        session.add_all([oa_definition, unrelated_definition])
        await session.flush()
        session.add_all([
            AssessmentAttempt(
                user_id=user_id, assessment_id=oa_definition.id, status="completed", score=73,
                attempt_metadata={"company": "general", "status": "completed", "result": {"overall_readiness": 73}},
            ),
            AssessmentAttempt(
                user_id=user_id, assessment_id=unrelated_definition.id, status="completed", score=88,
                attempt_metadata={"company": "google", "status": "completed", "result": {"overall_readiness": 88}},
            ),
        ])
        await session.flush()
        result = await oa.get_oa_history(user={"id": str(user_id)}, session=session)

    assert len(result["sessions"]) == 1
    assert result["sessions"][0]["company"] == "general"
    assert result["sessions"][0]["overall_readiness"] == 73
