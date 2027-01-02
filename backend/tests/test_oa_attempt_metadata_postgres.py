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
