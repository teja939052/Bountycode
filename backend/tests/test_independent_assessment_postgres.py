"""Isolated PostgreSQL smoke test. Only fixture questions are certified in this test.

The release resolver reads real metadata and checks the hash of the fixture.
A per-test schema is rolled back; this test never writes a production database.
This checks ORM schema integration, not production migration compatibility.
"""
import os
from uuid import uuid4
from urllib.parse import urlsplit
import pytest
from sqlalchemy import select, func, text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.models import Base
from app.models.identity import User
from app.models.learning import Skill, LearningAttempt, LearningEvidence, LearnerSkillState, BKTObservation, ReviewCard, RepairMission
from app.models.content import QuestionMetadata
from app.services.question_release import digest
from app.services import question_store, released_assessment as checks, released_practice
from fastapi import HTTPException, FastAPI
from httpx import ASGITransport, AsyncClient
from app.routes import lessons as lesson_routes, repair as repair_routes
from app.services import lesson_service
from app.database import get_session
from app.middleware.auth import get_current_user

@pytest.mark.asyncio
async def test_independent_assessment_roundtrip(monkeypatch):
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    if parsed.hostname not in {"localhost","127.0.0.1"} or parsed.path!="/bountycode_test":
        pytest.fail("This smoke test requires the isolated local bountycode_test database")
    engine=create_async_engine(url)
    schema="check_"+uuid4().hex
    try:
        async with engine.connect() as conn:
            async with conn.begin():
                await conn.execute(text("CREATE SCHEMA "+schema))
                await conn.execute(text("SET LOCAL search_path TO "+schema+",public"))
                await conn.run_sync(Base.metadata.create_all)
                factory=async_sessionmaker(bind=conn,expire_on_commit=False,join_transaction_mode="create_savepoint")
                async with factory() as db:
                    user=User(email="learner@example.invalid",name="Learner",password_hash="fixture")
                    other=User(email="other@example.invalid",name="Other",password_hash="fixture")
                    skill=Skill(name="coding.variables",topic="coding",difficulty="medium")
                    db.add_all([user,other,skill])
                    await db.flush()
                    fixtures={}
                    for i in range(3):
                        q={"id":f"fixture-{i}","type":"mcq","topic":"variables","difficulty":"medium",
                           "question":f"Which is an integer? {i}","options":["4","text"],"correct_index":0,
                           "assessment_only":True,"explanation":"4 is an integer."}
                        fixtures[q["id"]]=q
                        db.add(QuestionMetadata(question_id=q["id"],topic=q["topic"],difficulty=q["difficulty"],
                            trust_status="TRUSTED",serving_status="PUBLISHED",is_active=True,content_bank="fixture",
                            content_version="v1",content_hash=digest(q),canonical_skill_id=skill.name,estimated_minutes=2))
                    await db.flush()
                    monkeypatch.setattr(question_store,"get_source_question",lambda bank,qid:fixtures.get(qid))
                    assert await question_store.find(session=db)==[]
                    assert (await checks.catalog(db,user.id))[0]["available"]==3
                    # Exercise the real HTTP route, using the isolated PostgreSQL schema.
                    # Published lesson and questions below are test fixtures, not live content.
                    lesson_slug = "fixture-variables"
                    lesson_raw = {
                        "lesson_id": lesson_slug, "slug": lesson_slug, "title": "Fixture variables",
                        "skill_id": skill.name, "version": "v1", "trust_status": "TRUSTED",
                        "publication_status": "PUBLISHED",
                        "concept_explanation": {"title": "Variables", "text": "A variable names a value."},
                        "interactive_practice": [{"id": "fixture-p", "question": "Choose a number",
                                                  "options": ["7", "word"], "correct_index": 0}],
                        "assessment": [{"id": "fixture-f", "question": "Choose an integer",
                                        "options": ["2", "text"], "correct_index": 0}],
                    }
                    original_lookup = lesson_service.get_lesson_dict
                    def lookup(slug):
                        return lesson_raw if slug == lesson_slug else original_lookup(slug)
                    monkeypatch.setattr(lesson_service, "get_lesson_dict", lookup)
                    monkeypatch.setattr(lesson_routes, "get_lesson_dict", lookup)
                    monkeypatch.setattr(lesson_service, "preview_enabled", lambda: False)
                    app = FastAPI()
                    app.include_router(lesson_routes.router)
                    app.include_router(repair_routes.router)
                    identity = {"id": str(user.id)}
                    async def owned_user():
                        return identity
                    async def isolated_session():
                        yield db
                    app.dependency_overrides[get_current_user] = owned_user
                    app.dependency_overrides[get_session] = isolated_session
                    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                        endpoint = "/api/v1/lessons/" + lesson_slug + "/learning-context"
                        initial = await client.get(endpoint)
                        assert initial.status_code == 200
                        assert initial.json() == {
                            "skill_id": skill.name, "status": "available", "assessment_available": 3,
                            "mastery": None, "open_repair_count": 0,
                        }
                        draft = "kinetic.ct.specify.01.v2"
                        assert (await client.get("/api/v1/lessons/" + draft)).status_code == 404
                        assert (await client.get("/api/v1/lessons/" + draft + "/learning-context")).status_code == 404
                        monkeypatch.setattr(lesson_service, "preview_enabled", lambda: True)
                        preview = await client.get("/api/v1/lessons/" + draft + "/learning-context")
                        assert preview.status_code == 200
                        assert preview.json()["status"] == "preview_only"
                        assert preview.json()["assessment_available"] == 0
                        assert preview.json()["mastery"] is None
                        monkeypatch.setattr(lesson_service, "preview_enabled", lambda: False)
                        feedback = await client.post("/api/v1/lessons/formative-check",
                                                     json={"lesson_id": lesson_slug, "answers": {"0": 0}})
                        assert feedback.status_code == 200 and feedback.json()["passed"]
                        assert feedback.json()["verified_completion"] is False
                        assert (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one() == 0
                        assert (await client.get("/api/v1/repair/missions")).json()["missions"] == []
                    first=await checks.start(db,user.id,skill.name)
                    sid=__import__("uuid").UUID(first["session_id"])
                    assert (await checks.start(db,user.id,skill.name))["session_id"]==first["session_id"]
                    with pytest.raises(HTTPException) as exc:
                        await checks.view(db,other.id,sid)
                    assert exc.value.status_code==404
                    with pytest.raises(HTTPException):
                        await released_practice.start(db,user.id,first["question"]["id"])
                    op=uuid4()
                    verdict=await checks.answer(db,user.id,sid,op,"0","v1")
                    assert verdict["result"]["correct"] is True
                    assert verdict["result"]["mastery_level"]=="level_1"
                    assert await checks.answer(db,user.id,sid,op,"0","v1")==verdict
                    second=await checks.start(db,user.id,skill.name)
                    assert second["question"]["id"]!=first["question"]["id"]
                    await checks.answer(db,user.id,__import__("uuid").UUID(second["session_id"]),uuid4(),"1","v1")
                    await db.flush()
                    for model,n in [(LearningAttempt,2),(LearningEvidence,2),(BKTObservation,2),(ReviewCard,1),(RepairMission,1)]:
                        assert (await db.execute(select(func.count()).select_from(model))).scalar_one()==n
                    state=(await db.execute(select(LearnerSkillState))).scalar_one()
                    assert state.total_attempts==2
                    assert state.mastery_level=="level_1"
                    assert (await checks.view(db,user.id,sid))["result"]==verdict["result"]
                    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                        after = (await client.get(endpoint)).json()
                        assert after["mastery"] == {"level": "level_1", "recorded_attempts": 2}
                        assert after["assessment_available"] == 1
                        assert after["open_repair_count"] == 1
                        missions = (await client.get("/api/v1/repair/missions")).json()["missions"]
                        assert len(missions) == 1 and missions[0]["skill_id"] == skill.name
                        mission_id = missions[0]["mission_id"]
                        assert (await client.post("/api/v1/repair/missions/" + mission_id + "/complete")).status_code == 409
                        identity["id"] = str(other.id)
                        assert (await client.get("/api/v1/repair/missions")).json()["missions"] == []
                        assert (await client.post("/api/v1/repair/missions/" + mission_id + "/complete")).status_code == 404
                        assert (await client.get(endpoint)).json()["mastery"] is None
                        identity["id"] = str(user.id)
                        assert (await client.get("/api/v1/repair/missions")).json()["missions"][0]["status"] == "open"
                    await db.commit()
                await conn.execute(text("DROP SCHEMA "+schema+" CASCADE"))
    finally:
        await engine.dispose()
