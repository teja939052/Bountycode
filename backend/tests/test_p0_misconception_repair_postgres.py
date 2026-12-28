"""P0 repair loop: trusted misconception signal to an independent retest.

This test uses the real PostgreSQL repositories and HTTP route handlers with a
test-owned, hash-bound release fixture.  The fixture is not product content;
it keeps the test independent of the current question-bank inventory while
still exercising release checks, mission persistence and server grading.
"""

from uuid import uuid4

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.database import get_session
from app.middleware.auth import get_current_user
from app.models.content import QuestionMetadata
from app.models.learning import QuestionEncounter, RepairMission, Skill
from app.routes import question_intelligence, questions, repair
from app.services import question_store
from app.services.postgres_learning import PostgresLearningService
from app.services.question_release import digest
from app.services.misconception_intelligence import diagnose_misconceptions
from tests.pg_release_fixture import canonical_release_pg


def test_trusted_authored_signal_selects_one_supported_misconception():
    matches = diagnose_misconceptions(
        ["CONCEPT_GAP"],
        {
            "question_release_trusted": True,
            "misconception_signals": ["ct.assignment_equality"],
        },
        "computational_thinking",
    )

    assert [item["misconception_id"] for item in matches] == [
        "ct.assignment_equality"
    ]
    assert "trusted question carries" in matches[0]["matched_evidence"][0]
    assert matches[0]["repair_activity"].startswith("Trace variable assignment")


@pytest.mark.integration
@pytest.mark.asyncio
async def test_trusted_misconception_opens_repair_and_resolves_on_fresh_assessment(
    canonical_release_pg, monkeypatch
):
    factory, user_id = canonical_release_pg

    async with factory.begin() as session:
        skill = Skill(
            name="computational_thinking.variables_state",
            topic="computational_thinking",
            sub_topic="variables",
            difficulty="easy",
            content_version="p0-fixture-v1",
            is_active=True,
        )
        session.add(skill)
        await session.flush()

        source_questions = {
            "p0.assignment.failure": {
                "id": "p0.assignment.failure",
                "type": "mcq",
                "topic": "variables",
                "difficulty": "easy",
                "question": "After a = 5; b = a; a = 9, what is b?",
                "options": ["5", "9"],
                "correct_index": 0,
                "explanation": "Assignment copies the value at the time of assignment.",
                "assessment_only": True,
                "trust_status": "TRUSTED",
                "serving_status": "PUBLISHED",
                "misconception_signals": ["ct.assignment_equality"],
            },
            "p0.assignment.transfer": {
                "id": "p0.assignment.transfer",
                "type": "mcq",
                "topic": "variables",
                "difficulty": "easy",
                "question": "After x = 3; y = x; x = 8; what is y?",
                "options": ["8", "3"],
                "correct_index": 1,
                "explanation": "y keeps the copied value 3.",
                "assessment_only": True,
                "trust_status": "TRUSTED",
                "serving_status": "PUBLISHED",
                "misconception_signals": ["ct.assignment_equality"],
            },
        }

        monkeypatch.setattr(
            question_store,
            "get_source_question",
            lambda _bank, question_id: source_questions.get(question_id),
        )
        for question in source_questions.values():
            session.add(
                QuestionMetadata(
                    question_id=question["id"],
                    topic="variables",
                    sub_topic="assignment",
                    difficulty="easy",
                    trust_status="TRUSTED",
                    serving_status="PUBLISHED",
                    is_active=True,
                    content_bank="app/data/verified_placement_questions.json",
                    content_version="p0-fixture-v1",
                    content_hash=digest(question),
                    canonical_skill_id=skill.name,
                    estimated_minutes=2,
                )
            )
        await session.flush()

        assessment_session_id = uuid4()
        encounter = QuestionEncounter(
            user_id=user_id,
            assessment_session_id=assessment_session_id,
            question_id="p0.assignment.failure",
        )
        session.add(encounter)
        await session.flush()

        failed = await PostgresLearningService(session).record_activity(
            user_id=user_id,
            activity_type="assessment",
            score=0,
            assessment_session_id=assessment_session_id,
            encounter_id=encounter.id,
            award_reward=False,
            activity_data={
                "skill_id": skill.name,
                "question_id": encounter.question_id,
                "content_version": "p0-fixture-v1",
                "grading_version": "p0-fixture-v1",
                "server_graded": True,
                "_bound_encounter": True,
                "submitted_answer": "1",
                "source": "released_assessment",
                "idempotency_key": "p0-misconception-failure-v1",
                "hints_used": 0,
                "attempt_number": 1,
            },
        )
        assert failed["passed"] is False
        assert failed["repair_id"]

        app = FastAPI()
        app.include_router(question_intelligence.router)
        app.include_router(repair.router)
        app.include_router(questions.router)

        async def owned_user():
            return {"id": str(user_id)}

        async def isolated_session():
            yield session

        app.dependency_overrides[get_current_user] = owned_user
        app.dependency_overrides[get_session] = isolated_session

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            diagnosis_response = await client.post(
                f"/api/v1/question-intelligence/attempts/{failed['event_id']}"
            )
            assert diagnosis_response.status_code == 200, diagnosis_response.text
            diagnosis = diagnosis_response.json()
            assert diagnosis["status"] == "repair_pending"
            assert diagnosis["diagnosis"]["misconceptions"][0]["misconception_id"] == (
                "ct.assignment_equality"
            )
            plan = diagnosis["repair"]["plan"]
            assert plan["misconception"]["repair_activity"].startswith("Trace variable assignment")
            assert any(
                step["kind"] == "select_repair"
                and step["description"] == plan["misconception"]["repair_activity"]
                for step in plan["steps"]
            )
            assert diagnosis["retest"]["status"] == "ready"
            assert diagnosis["retest"]["fresh_question"] is True
            mission_id = diagnosis["repair"]["mission_id"]

            follow_up_response = await client.post(
                f"/api/v1/repair/missions/{mission_id}/follow-up"
            )
            assert follow_up_response.status_code == 200, follow_up_response.text
            follow_up = follow_up_response.json()
            assert follow_up["repair_mission_id"] == mission_id
            assert follow_up["question"]["id"] == "p0.assignment.transfer"
            assert follow_up["question"]["id"] != encounter.question_id

            answer_response = await client.post(
                f"/api/v1/questions/assessment/{follow_up['session_id']}/answer",
                json={
                    "operation_id": str(uuid4()),
                    "option_id": "1",
                    "version": "p0-fixture-v1",
                },
            )
            assert answer_response.status_code == 200, answer_response.text
            answer = answer_response.json()
            assert answer["result"]["correct"] is True
            assert answer["result"]["repair_resolution_verified"] is True

        mission = (
            await session.execute(
                select(RepairMission).where(
                    RepairMission.id == failed["repair_id"],
                    RepairMission.user_id == user_id,
                )
            )
        ).scalar_one()
        assert mission.status == "completed"
        assert mission.completed_at is not None
