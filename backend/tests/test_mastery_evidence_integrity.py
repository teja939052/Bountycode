"""Canonical evidence gates, independent of obsolete document-store counters."""
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import async_sessionmaker

from app import database
from app.models.identity import User
from app.models.learning import Skill
from app.routes import adaptive_learning as adaptive_routes
from app.services import adaptive_learning as adaptive_service
from app.services.evidence_aggregate import independent_summary
from app.services.postgres_learning import PostgresLearningService
from tests.pg_release_fixture import isolated_pg_engine
from tests.test_postgres_learning import owned_check


def attempt(q, passed=True, evidence_type="independent", **meta):
    return SimpleNamespace(
        question_id=q, passed=passed, evidence_type=evidence_type,
        encounter_id=uuid4(), assessment_session_id=uuid4(), attempt_number=1,
        attempt_metadata={"server_graded": True, "trust_status": "TRUSTED",
                          "difficulty": "medium", **meta},
    )


def test_only_server_graded_assessments_count_toward_mastery():
    result = independent_summary([attempt("a"), attempt("b", False),
        attempt("c", server_graded=False), attempt("d", trust_status="DRAFT")])
    assert result["distinct_questions"] == 2
    assert result["correct"] == 1


@pytest.mark.parametrize("kind", ["lesson_step", "lesson_complete", "self_reported", "assisted"])
def test_engagement_and_client_telemetry_never_certify_mastery(kind):
    assert independent_summary([attempt("q", evidence_type=kind)])["level"] == 0


def test_mastery_requires_repeated_question_level_evidence():
    assert independent_summary([attempt("same") for _ in range(20)])["level"] == 1
    assert independent_summary([attempt(str(i)) for i in range(6)])["level"] == 3
    assert independent_summary([attempt(str(i)) for i in range(20)])["level"] == 4


def test_malformed_evidence_is_not_clamped_into_a_valid_attempt():
    no_session, no_encounter, retry = [attempt(q) for q in ("a", "b", "c")]
    no_session.assessment_session_id = None
    no_encounter.encounter_id = None
    retry.attempt_number = 2
    result = independent_summary([no_session, no_encounter, retry, attempt("d", 1)])
    assert result["distinct_questions"] == result["score"] == 0


async def test_public_activity_endpoint_discards_client_claimed_correctness():
    result = await adaptive_routes.record_activity(
        {"domain_id": "sql", "success": True, "score": 10, "server_graded": True},
        {"id": "learner-1"})
    assert result == {"user_id": "learner-1", "recorded": False,
                      "mastery_updated": False, "evidence_id": None, "status": "formative_only"}


def test_assessment_summary_separates_accuracy_from_evidence_volume():
    result = independent_summary([attempt("a")])
    assert result["score"] == 10 and result["level"] == 1
    assert result["distinct_questions"] == 1


def test_assessment_summary_handles_new_learner_without_evidence():
    result = independent_summary([])
    assert result["distinct_questions"] == result["score"] == result["level"] == 0
    assert result["observations"] == []


@pytest.fixture
async def learner(isolated_pg_engine, monkeypatch):
    factory = async_sessionmaker(isolated_pg_engine, expire_on_commit=False)
    monkeypatch.setattr(database, "_session_factory", factory)
    async with factory.begin() as session:
        user = User(email="evidence@test.dev", password_hash="fixture", name="Evidence")
        skill = Skill(name="coding.variables", topic="variables", difficulty="easy", is_active=True)
        session.add_all([user, skill])
        await session.flush()
    return factory, user, skill


async def test_activity_writer_rejects_untrusted_domain_paths(learner):
    factory, user, skill = learner
    with pytest.raises(HTTPException) as error:
        await adaptive_service.record_learning_activity(str(uuid4()), {"question_id": "q"})
    assert error.value.status_code == 404
    with pytest.raises(HTTPException) as error:
        await adaptive_service.record_learning_activity(str(user.id),
            {"domain_id": "skills.$set.score", "type": "quiz_answer", "success": True})
    assert error.value.status_code == 422
    assert (await adaptive_service.assess_user_skills(str(user.id)))["skills"] == []


async def test_assess_user_skills_ignores_lesson_completion_and_step_engagement(learner):
    factory, user, skill = learner
    async with factory.begin() as session:
        for kind in ["lesson_step", "lesson_complete", "self_reported"]:
            await PostgresLearningService(session).record_activity(user.id, "practice", 10,
                {"skill_id": str(skill.id), "question_id": kind, "source": kind,
                 "server_graded": True}, award_reward=False)
    assert (await adaptive_service.assess_user_skills(str(user.id)))["skills"] == []


async def test_assess_user_skills_counts_server_graded_assessment_questions(learner, monkeypatch):
    factory, user, skill = learner
    async with factory.begin() as session:
        await owned_check(session, user, skill, monkeypatch, ["0", "1", "0"])
    result = await adaptive_service.assess_user_skills(str(user.id))
    assert len(result["skills"]) == 1
    state = result["skills"][0]
    assert state["total_attempts"] == state["distinct_questions"] == 3
    assert state["id"] == str(skill.id)
