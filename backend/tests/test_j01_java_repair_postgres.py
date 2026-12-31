"""J01 additional golden repair transaction with real isolated PostgreSQL.

Synthetic, source-hash-bound MCQs only. No production promotion, no compiler
mock is represented as a real runtime. The fixture owns the test schema.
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
from app.models.learning import LearningAttempt, LearningEvidence, BKTObservation, RepairMission, Skill
from app.routes import questions, repair
from app.services import question_store
from app.services.cognitive_protocol import PROTOCOL_VERSION
from app.services.cognitive_repair_runtime import available_repair_steps
from app.services.question_release import digest
from tests.pg_release_fixture import release_pg


@pytest.mark.asyncio
async def test_java_repair_two_probes_and_two_fresh_retests(monkeypatch, release_pg):
    factory, uid = release_pg
    skill = "coding.loops"
    target = "fixture-loop-boundary"
    sources = {}

    def make(item_id, role=None):
        # Unique synthetic sources and families; no real protected question.
        raw = {"id": item_id, "type": "mcq", "topic": "loops", "difficulty": "medium",
               "language": "java", "question": "TEST ONLY: " + item_id,
               "options": ["Correct fixture option", "Incorrect fixture option"],
               "correct_index": 0, "explanation": "Fixture explanation.",
               "assessment_only": role != "intervention",
               "cognitive_mapping": {"review_status": "HUMAN_REVIEWED", "version": "1",
                                     "family": item_id, "components": [skill + ".boundary"]}}
        if role:
            raw["cognitive_protocol"] = {
                "review_status": "HUMAN_REVIEWED", "version": PROTOCOL_VERSION,
                "role": role, "discriminator": target,
                **({"signals": {"1": target}} if role == "diagnostic" else {}),
            }
        sources[item_id] = raw

    make("fixture-initial")
    for item, role in (("fixture-d1", "diagnostic"), ("fixture-d2", "diagnostic"),
                       ("fixture-i1", "intervention"), ("fixture-r1", "retest"), ("fixture-r2", "retest")):
        make(item, role)

    async with factory.begin() as db:
        user = await db.get(User, uid)
        user.onboarding = {"preparation_preferences_v1": {"language": "java", "preparation_goal": "placements"}}
        other = User(email=uuid4().hex + "@example.invalid", name="Other fixture", password_hash="fixture")
        db.add_all([other, Skill(name=skill, topic="coding", difficulty="medium", is_active=True)])
        await db.flush()
        other_id = other.id
        for raw in sources.values():
            db.add(QuestionMetadata(question_id=raw["id"], topic=raw["topic"], difficulty=raw["difficulty"],
                trust_status="TRUSTED", serving_status="PUBLISHED", is_active=True,
                content_bank="fixture", content_version="v1", content_hash=digest(raw),
                canonical_skill_id=skill, estimated_minutes=2))
    monkeypatch.setattr(question_store, "get_source_question",
                        lambda bank, qid: sources.get(qid) if bank == "fixture" else None)
    app = FastAPI()
    app.include_router(questions.router)
    app.include_router(repair.router)

    async def isolated_session():
        # The repair routes use the actual dependency's commit-on-exit contract.
        async with factory.begin() as db:
            yield db

    app.dependency_overrides[get_session] = isolated_session

    async def request(method, path, body=None, owner=uid, status=200):
        async def owned():
            return {"id": str(owner)}
        app.dependency_overrides[get_current_user] = owned
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            result = await client.request(method, path, **({"json": body} if body is not None else {}))
        assert result.status_code == status, result.text
        return result.json()

    async def attempts():
        async with factory() as db:
            return (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one()

    base = "/api/v1/questions/assessment"
    initial = await request("POST", base + "/start", {"skill_id": skill})
    assert initial["question"]["id"] == "fixture-initial"
    outcome = await request("POST", base + "/" + initial["session_id"] + "/answer",
                            {"version": "v1", "operation_id": str(uuid4()), "option_id": "1"})
    assert outcome["result"]["correct"] is False
    mission_id = outcome["result"]["new_repair_mission_id"]
    assert mission_id and await attempts() == 1
    path = "/api/v1/repair/missions/" + mission_id
    await request("POST", path + "/complete", status=409)
    await request("POST", path + "/cognitive/advance", owner=other_id, status=404)
    async with factory() as db:
        available = await available_repair_steps(db, uid)
        assert any(r["mission_id"] == mission_id and r["stage"] == "diagnostic" for r in available)

    seen = {initial["question"]["id"]}
    for index, (stage, option, next_stage) in enumerate((
        ("diagnostic", "1", "diagnostic"),
        ("diagnostic", "1", "intervention"),
        ("intervention", "0", "retest"),
        ("retest", "0", "retest"),
        ("retest", "0", "complete"),
    )):
        view = await request("POST", path + "/cognitive/advance")
        assert view["stage"] == stage
        assert not view["verified"]
        q = view["question"]
        assert q["id"] not in seen
        seen.add(q["id"])
        assert set(q) == {"id", "version", "encounter_id", "prompt", "format", "options"}
        resumed = await request("POST", path + "/cognitive/advance")
        assert resumed == view
        payload = {"operation_id": str(uuid4()), "encounter_id": q["encounter_id"],
                   "option_id": option, "version": q["version"]}
        if index == 0:
            await request("POST", path + "/cognitive/answer", {**payload, "version": "stale"}, status=409)
        result = await request("POST", path + "/cognitive/answer", payload)
        assert result["stage"] == next_stage
        assert result["verified"] is (next_stage == "complete")
        assert await request("POST", path + "/cognitive/answer", payload) == result
        await request("POST", path + "/cognitive/answer", {**payload, "option_id": "0" if option == "1" else "1"}, status=409)
        assert await attempts() == 1 + max(0, index - 2)

    assert len(seen) == 6
    assert (await request("GET", "/api/v1/repair/missions"))["missions"] == []
    async with factory() as db:
        mission = (await db.execute(select(RepairMission))).scalar_one()
        assert mission.status == "completed"
        for model in (LearningAttempt, LearningEvidence, BKTObservation):
            assert (await db.execute(select(func.count()).select_from(model))).scalar_one() == 3
        assert not await available_repair_steps(db, uid)
