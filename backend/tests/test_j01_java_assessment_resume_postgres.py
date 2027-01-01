"""J01: exercise the existing assessment transaction across fresh DB sessions.

This is a synthetic Java MCQ fixture, not an approved release or coding judge.
The shared release_pg fixture refuses non-local databases and rolls back all
data. Every HTTP request uses a newly opened SQLAlchemy session.
"""
from uuid import uuid4

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from app.database import get_session
from app.middleware.auth import get_current_user
from app.models.content import QuestionMetadata
from app.models.identity import User
from app.models.learning import (
    BKTObservation, LearnerSkillState, LearningAttempt, LearningEvidence, RepairMission, Skill,
)
from app.routes import questions, repair
from app.services import question_store
from app.services.question_release import digest
from tests.pg_release_fixture import release_pg


@pytest.mark.asyncio
@pytest.mark.parametrize("correct", [True, False])
async def test_java_check_resume_replay_and_ownership(monkeypatch, release_pg, correct):
    factory, uid = release_pg
    skill_name = "coding.loops"
    source = {
        "id": "j01-test-java-loop", "type": "mcq", "topic": "loops",
        "difficulty": "medium", "language": "java",
        "question": "Synthetic fixture: choose the number of iterations of a loop from 0 to 2 inclusive.",
        "options": ["3", "2"], "correct_index": 0, "assessment_only": True,
        "explanation": "The three values are 0, 1 and 2.",
    }
    async with factory.begin() as db:
        user = await db.get(User, uid)
        user.onboarding = {"preparation_preferences_v1": {
            "language": "java", "preparation_goal": "placements",
        }}
        other = User(email=uuid4().hex + "@example.invalid", name="Other fixture learner",
                     password_hash="fixture")
        skill = Skill(name=skill_name, topic="coding", difficulty="medium", is_active=True)
        db.add_all([other, skill])
        await db.flush()
        other_id = other.id
        db.add(QuestionMetadata(
            question_id=source["id"], topic=source["topic"], difficulty=source["difficulty"],
            trust_status="TRUSTED", serving_status="PUBLISHED", is_active=True,
            content_bank="j01_fixture", content_version="v1", content_hash=digest(source),
            canonical_skill_id=skill_name, estimated_minutes=2,
        ))
    monkeypatch.setattr(question_store, "get_source_question",
                        lambda bank, qid: source if (bank, qid) == ("j01_fixture", source["id"]) else None)

    app = FastAPI()
    app.include_router(questions.router)
    app.include_router(repair.router)

    async def isolated_session():
        async with factory() as db:
            yield db

    app.dependency_overrides[get_session] = isolated_session

    async def request(owner, method, path, **kwargs):
        async def owned():
            return {"id": str(owner)}
        app.dependency_overrides[get_current_user] = owned
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            return await client.request(method, path, **kwargs)

    base = "/api/v1/questions/assessment"
    started = await request(uid, "POST", base + "/start", json={"skill_id": skill_name})
    assert started.status_code == 200, started.text
    view = started.json()
    assert view["completed"] is False
    assert set(view["question"]) == {"id", "version", "encounter_id", "prompt", "format", "options"}
    path = base + "/" + view["session_id"]
    # Fresh transport, identity map and session: resume the same encounter.
    resumed = await request(uid, "GET", path)
    assert resumed.status_code == 200 and resumed.json() == view
    repeated = await request(uid, "POST", base + "/start", json={"skill_id": skill_name})
    assert repeated.status_code == 200 and repeated.json() == view
    assert (await request(other_id, "GET", path)).status_code == 404

    payload = {"version": "v1", "operation_id": str(uuid4()), "option_id": "0" if correct else "1"}
    assert (await request(other_id, "POST", path + "/answer", json=payload)).status_code == 404
    assert (await request(uid, "POST", path + "/answer",
                          json={**payload, "version": "stale"})).status_code == 409
    async with factory() as db:
        assert (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one() == 0

    # Synthetic stale deployment: same public version but another source hash.
    # Even trusted metadata for the changed item must not rewrite the active
    # reservation or award evidence. Restore the original fixture afterwards.
    original_prompt = source["question"]
    original_hash = digest(source)
    source["question"] += " Changed fixture."
    async with factory.begin() as db:
        meta = (await db.execute(select(QuestionMetadata).where(
            QuestionMetadata.question_id == source["id"]))).scalar_one()
        meta.content_hash = digest(source)
    assert (await request(uid, "GET", path)).status_code == 409
    assert (await request(uid, "POST", path + "/answer", json=payload)).status_code == 409
    async with factory.begin() as db:
        assert (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one() == 0
        meta = (await db.execute(select(QuestionMetadata).where(
            QuestionMetadata.question_id == source["id"]))).scalar_one()
        meta.content_hash = original_hash
    source["question"] = original_prompt

    graded = await request(uid, "POST", path + "/answer", json=payload)
    assert graded.status_code == 200, graded.text
    outcome = graded.json()
    assert outcome["completed"] and outcome["result"]["correct"] is correct
    replay = await request(uid, "POST", path + "/answer", json=payload)
    assert replay.status_code == 200 and replay.json() == outcome
    conflict = await request(uid, "POST", path + "/answer", json={**payload, "option_id": "1" if correct else "0"})
    assert conflict.status_code == 409
    final = await request(uid, "GET", path)
    assert final.status_code == 200 and final.json()["result"] == outcome["result"]
    assert (await request(other_id, "GET", path)).status_code == 404

    # No reviewed repair families exist for this synthetic assessment. The
    # failed attempt must persist once, but it cannot manufacture a diagnosis,
    # offer an unreviewed intervention or silently close the obligation.
    mission_id = outcome["result"].get("new_repair_mission_id")
    if not correct:
        assert mission_id
        mission_path = "/api/v1/repair/missions/" + mission_id
        unavailable = await request(uid, "POST", mission_path + "/cognitive/advance")
        assert unavailable.status_code == 200, unavailable.text
        assert unavailable.json()["stage"] == "unavailable"
        assert not unavailable.json()["verified"]
        assert "question" not in unavailable.json()
        assert (await request(other_id, "POST", mission_path + "/cognitive/advance")).status_code == 404
        assert (await request(uid, "POST", mission_path + "/complete")).status_code == 409
    else:
        assert not mission_id

    async with factory() as db:
        missions = (await db.execute(select(RepairMission))).scalars().all()
        assert len(missions) == (0 if correct else 1)
        if missions:
            assert missions[0].status in {"open", "in_progress"}
        for model in (LearningAttempt, LearningEvidence, BKTObservation):
            assert (await db.execute(select(func.count()).select_from(model))).scalar_one() == 1
        attempt = (await db.execute(select(LearningAttempt))).scalar_one()
        binding = attempt.attempt_metadata["assessment_release_binding"]
        assert binding["source_sha256"] == original_hash
        assert binding["source_bank"] == "j01_fixture" and binding["grading_version"] == "reserved-mcq-v1"
        assert attempt.attempt_metadata["reviewed_family_bound"] is False
        state = (await db.execute(select(LearnerSkillState))).scalar_one()
        assert state.user_id == uid and state.total_attempts == 1
        assert state.mastery_level == outcome["result"]["mastery_level"]
