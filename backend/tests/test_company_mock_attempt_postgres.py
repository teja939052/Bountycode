"""Company mock persistence must use the canonical assessment attempt FK."""
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text

from app.models.assessments import AssessmentAttempt
from app.models.content import AssessmentDefinition
from app.routes import company_mocks
from app.services import question_store
from tests.pg_release_fixture import isolated_pg_engine, release_pg


@pytest.mark.asyncio
async def test_company_mock_start_persists_session_on_uuid_attempt(release_pg, monkeypatch):
    factory, user_id = release_pg
    qids = ("company-mock-fixture-1", "company-mock-fixture-2")

    async def company_bank(_company):
        return {"items": []}

    async def find_questions(_query, *, session=None):
        return [{"id": qid, "version": "v1"} for qid in qids]

    async def grading_question(qid, *, session=None, version=None, lock=False):
        return {
            "id": qid,
            "version": version,
            "format": "code",
            "language": "python",
            "question": "Implement the specified function.",
            "visible_test_cases": [{"input": "1", "expected": "1"}],
            "hidden_test_cases": [{"input": "2", "expected": "2"}, {"input": "3", "expected": "3"}],
        }

    monkeypatch.setattr(question_store, "company_verified_bank", company_bank)
    monkeypatch.setattr(question_store, "find", find_questions)
    monkeypatch.setattr(question_store, "get_grading_question", grading_question)

    async with factory.begin() as session:
        session.add(AssessmentDefinition(
            id=company_mocks.COMPANY_MOCK_ASSESSMENT_DEFINITION_ID,
            name="Company mock fixture", assessment_type="company_mock",
            difficulty="mixed", time_limit_minutes=180, question_count=3,
        ))
        await session.flush()
        result = await company_mocks.start_company_mock(
            "google", round_name="Online Assessment",
            user={"id": str(user_id)}, session=session,
        )
        attempt = await session.get(AssessmentAttempt, UUID(result["session_id"]))

    assert attempt.assessment_id == company_mocks.COMPANY_MOCK_ASSESSMENT_DEFINITION_ID
    assert len(result["questions"]) == 2
    assert all("hidden_test_cases" not in item for item in result["questions"])
    assert len(attempt.attempt_metadata["questions"][0]["hidden_test_cases"]) == 2


@pytest.mark.asyncio
async def test_company_mock_definition_migration_is_idempotent(isolated_pg_engine):
    schema = "company_mock_definition_" + uuid4().hex
    migration = (
        Path(__file__).resolve().parents[1]
        / "supabase/migrations/20270102144500_company_mock_assessment_definition.sql"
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
                "SELECT assessment_type, is_active FROM assessment_definitions WHERE id = :id"
            ).bindparams(id=company_mocks.COMPANY_MOCK_ASSESSMENT_DEFINITION_ID))).one()
            assert row == ("company_mock", True)
        finally:
            await transaction.rollback()
