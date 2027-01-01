"""Real-source learning journey in an isolated PostgreSQL schema.

Requires the local CI bountycode_test database, never a production URL.
Only this test's in-memory lesson approval and isolated question metadata
simulate publication. The production manifest and user data are untouched.
"""
import os
from contextlib import asynccontextmanager
from urllib.parse import urlsplit
from uuid import uuid4
from datetime import datetime
from zoneinfo import ZoneInfo
import pytest
from fastapi import FastAPI
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select, func, text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.models import Base
from app.models.identity import User
from app.models.learning import Skill, LearningAttempt, LearnerSkillState, LearningSession
from app.models.content import QuestionMetadata
from app.content.curriculum.registry import LESSON_REGISTRY
from app.content import lesson_release
from app.services import daily_planner, skill_assessment, lesson_service, question_store
from app.routes import lessons, questions, study, company_prep, diagnostic, adaptive_learning
from app.database import get_session
from app.middleware.auth import get_current_user
from scripts.foundation_review_packet import SLUGS, BANK, build_packet


@pytest.mark.asyncio
@pytest.mark.parametrize('goal', ['foundations', 'placements'])
@pytest.mark.parametrize('language', ['python'])
async def test_real_source_planner_learning_loop(monkeypatch, goal, language):
    url = os.environ.get("SUPABASE_DB_URL", "")
    parsed = urlsplit(url)
    if (parsed.scheme != "postgresql+asyncpg" or parsed.hostname not in {"127.0.0.1","localhost"}
            or parsed.path != "/bountycode_test" or parsed.username != "bountyops_test"
            or parsed.query or parsed.fragment):
        pytest.fail("An isolated local bountycode_test database is mandatory")
    engine = create_async_engine(url)
    schema = "foundation_" + uuid4().hex
    try:
        async with engine.connect() as conn:
            async with conn.begin() as outer:
                identity = (await conn.execute(text(
                    "SELECT current_database(), current_user, host(inet_server_addr())"
                ))).one()
                expected_address = os.environ.get("BOUNTYCODE_TEST_SERVER_ADDRESS", "127.0.0.1")
                assert tuple(identity) == ("bountycode_test", "bountyops_test", expected_address)
                if expected_address != "127.0.0.1":
                    expected_cluster = os.environ.get("BOUNTYCODE_TEST_CLUSTER_NAME", "")
                    assert expected_cluster.startswith("bountycode-release-")
                    cluster = (await conn.execute(text(
                        "SELECT current_setting('cluster_name')"
                    ))).scalar_one()
                    assert cluster == expected_cluster

                await conn.execute(text("CREATE SCHEMA "+schema))
                await conn.execute(text("SET LOCAL search_path TO "+schema))
                assert (await conn.execute(text("SELECT current_schema()"))).scalar_one() == schema
                assert (await conn.execute(text("SELECT current_schemas(false)"))).scalar_one() == [schema]
                assert all(t.schema is None for t in Base.metadata.tables.values())
                await conn.run_sync(lambda sync: Base.metadata.create_all(sync, checkfirst=False))
                actual = set((await conn.execute(text(
                    "SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname = :schema"
                ), {"schema": schema})).scalars().all())
                assert {t.name for t in Base.metadata.tables.values()} <= actual
                factory = async_sessionmaker(bind=conn,expire_on_commit=False,join_transaction_mode="create_savepoint")
                async with factory() as db:
                    user = User(email="foundation@example.invalid",name="Fixture learner",password_hash="fixture",
                        onboarding={"preparation_preferences_v1":{"language":language,"preparation_goal":goal,"academic_year":1,
                            "experience_level":"beginner","weekday_minutes":[120]*7,"targets":[]}})
                    skill=Skill(name="coding.variables",topic="coding",difficulty="medium",is_active=True)
                    db.add_all([user,skill])
                    await db.flush()
                    packet=build_packet()
                    # Empty inventory first, using the real planner's DB query.
                    monkeypatch.setattr(lesson_release,"load_approvals",lambda:{})
                    monkeypatch.setattr(daily_planner,"LESSON_SLUGS",SLUGS)
                    monkeypatch.setattr(lesson_service,"preview_enabled",lambda:False)
                    @asynccontextmanager
                    async def scope():
                        yield db
                    for module in (daily_planner,skill_assessment,study,question_store):
                        monkeypatch.setattr(module,"get_session_factory",lambda:scope)
                    app=FastAPI()
                    for route in (lessons,questions,study,company_prep,diagnostic,adaptive_learning):
                        app.include_router(route.router)
                    async def owned():
                        return {"id":str(user.id)}
                    async def request_session():
                        yield db
                        await db.commit()
                    app.dependency_overrides[get_current_user]=owned
                    app.dependency_overrides[get_session]=request_session
                    async with AsyncClient(transport=ASGITransport(app=app),base_url="http://test") as client:
                        async def today():
                            response=await client.get("/api/v1/study/today?budget_minutes=120")
                            assert response.status_code==200,response.text
                            return response.json()["data"]
                        # Revision is owned, durable and never counted as independent evidence.
                        item_id="curated-06:DSA-001"
                        base="/api/v1/company-prep/revision"
                        detail=await client.get(base+"/item/"+item_id)
                        assert detail.status_code==200,detail.text
                        version=detail.json()["version"]
                        for _ in range(2):
                            saved=await client.post(base+"/item/"+item_id+"/reviewed",json={"version":version})
                            assert saved.status_code==200,saved.text
                            assert saved.json()["reviewed"] and not saved.json()["graded"]
                        stale=await client.post(base+"/item/"+item_id+"/reviewed",json={"version":"0"*64})
                        assert stale.status_code==409
                        from app.services.curated_revision import reviewed_items, REVISION_STATE
                        assert await reviewed_items(db,user.id,[item_id])=={item_id}
                        assert await reviewed_items(db,uuid4(),[item_id])==set()
                        assert (await db.execute(select(func.count()).select_from(LearningSession).where(LearningSession.state==REVISION_STATE))).scalar_one()==1
                        assert (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one()==0
                        # No published formative/assessment content does not imply
                        # no authorized non-graded reference material. Exercise the
                        # real reference inventory before isolating the foundation loop.
                        from app.services import curated_revision
                        initial=await today()
                        next_id=initial["next_action_id"]
                        if next_id is not None:
                            reference=next(m for m in initial["missions"] if m["id"]==next_id)
                            assert reference["kind"]=="reference_review"
                            assert next_id=="reference:"+reference["content_id"]
                            assert reference["content_id"]!=item_id
                            inventory,_=curated_revision.inventory()
                            assert reference["content_id"] in inventory
                            assert reference["version"]==curated_revision.revision_version(reference["content_id"])
                        assert all(m["kind"]=="reference_review" for m in initial["missions"])
                        assert (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one()==0
                        # Verify truly empty inventory still fails closed. Suppress only
                        # the separate reference inventory for the rest of this fixture
                        # so reference history cannot contaminate formative time/evidence.
                        monkeypatch.setattr(curated_revision,"inventory",lambda: ({},{}))
                        empty=await today()
                        assert empty["next_action_id"] is None
                        assert not empty["missions"]
                        assert empty["status"]=="no_released_content"
                        # Deliberately isolated publication fixtures for actual repo content.
                        approvals={x["lesson_id"]:{**x,"decision":"APPROVED","reviewer":"TEST FIXTURE",
                            "review_evidence":"isolated test only","reviewed_at":"2026-12-06"}
                            for x in packet["lessons"]}
                        monkeypatch.setattr(lesson_release,"load_approvals",lambda:approvals)
                        for q in packet["questions"]:
                            raw=question_store.get_source_question(BANK,q["id"])
                            db.add(QuestionMetadata(question_id=q["id"],topic=raw["topic"],difficulty=raw["difficulty"],
                                trust_status="TRUSTED",serving_status="PUBLISHED",is_active=True,content_bank=BANK,
                                content_version=q["version"],content_hash=q["source_sha256"],
                                canonical_skill_id=q["skill_id"],estimated_minutes=q["estimated_minutes"]))
                        await db.flush()
                        plan=await today()
                        task=next(x for x in plan["missions"] if x["id"]==plan["next_action_id"])
                        assert task["kind"]=="lesson" and task["content_id"] in SLUGS
                        slug=task["content_id"]
                        raw=LESSON_REGISTRY[slug]
                        dto=await client.get("/api/v1/lessons/"+slug)
                        assert dto.status_code==200 and "correct_index" not in dto.json()["assessment"]["questions"][0]
                        graded=await client.post("/api/v1/lessons/formative-check",json={"lesson_id":slug,
                            "answers":{str(i):q["correct_index"] for i,q in enumerate(raw["assessment"])}})
                        assert graded.status_code==200 and graded.json()["formative_progress_saved"] is True
                        assert (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one()==0
                        plan=await today()
                        assert plan["accounted_minutes"]==task["estimated_minutes"]
                        task=next(x for x in plan["missions"] if x["id"]==plan["next_action_id"])
                        assert task["kind"]=="practice"
                        practice=await client.post("/api/v1/questions/practice/start",json={"question_id":task["content_id"]})
                        assert practice.status_code==200,practice.text
                        view=practice.json()
                        raw=question_store.get_source_question(BANK,view["question"]["id"])
                        graded=await client.post("/api/v1/questions/practice/"+view["session_id"]+"/answer",
                            json={"version":view["question"]["version"],"operation_id":str(uuid4()),
                                  "option_id":str(raw["correct_index"])})
                        assert graded.status_code==200,graded.text
                        assert (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one()==0
                        plan=await today()
                        task=next(x for x in plan["missions"] if x["id"]==plan["next_action_id"])
                        assert task["kind"]=="assessment"
                        used=set()
                        for _ in range(8):  # eight easy correct items -> weighted evidence >=6
                            response=await client.post("/api/v1/questions/assessment/start",json={"skill_id":skill.name})
                            assert response.status_code==200,response.text
                            check=response.json()
                            if not used:
                                resumed = await today()
                                assert resumed["resume"]["session_id"] == check["session_id"]
                                assert resumed["next_action_id"] == "resume:" + check["session_id"]
                                assert any(m["session_id"] == check["session_id"] for m in resumed["missions"])
                                same = await client.post("/api/v1/questions/assessment/start",json={"skill_id":skill.name})
                                assert same.json()["session_id"] == check["session_id"]
                                assert (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one()==0
                            qid=check["question"]["id"]
                            assert qid not in used
                            used.add(qid)
                            raw=question_store.get_source_question(BANK,qid)
                            assert raw["assessment_only"] is True
                            response=await client.post("/api/v1/questions/assessment/"+check["session_id"]+"/answer",
                                json={"version":check["question"]["version"],"operation_id":str(uuid4()),
                                      "option_id":str(raw["correct_index"])})
                            assert response.status_code==200,response.text
                            assert response.json()["result"]["correct"] is True
                        assert response.json()["result"]["mastery_level"]=="level_3"
                        state=(await db.execute(select(LearnerSkillState))).scalar_one()
                        assert state.total_attempts==8 and state.mastery_level=="level_3"
                        assert (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one()==8
                        final_plan = await today()
                        assert final_plan["accounted_minutes"]>0
                        assert final_plan["resume"] is None
                        # Compatibility APIs must read the same durable learner
                        # state, not fall back to an independent zero-score planner.
                        horizon = await client.get("/api/v1/study/horizon")
                        assert horizon.status_code == 200, horizon.text
                        tracker = horizon.json()["tracker"]
                        for prefix in ("diagnostic", "adaptive"):
                            base = "/api/v1/" + prefix
                            overview = await client.get(base + "/skills")
                            assert overview.status_code == 200, overview.text
                            assert overview.json()["summary"] == tracker["summary"]
                            observed = overview.json()["skills"][skill.name]
                            assert observed["independent_count"] == 8
                            assert observed["status"] == "developing"
                            alias_plan = await client.get(base + "/daily-plan")
                            assert alias_plan.status_code == 200, alias_plan.text
                            assert alias_plan.json()["missions"] == final_plan["missions"]
                            forged = await client.post(base + "/activity", json={"correct": True, "score": 10})
                            assert forged.status_code == 422
                        assert (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one()==8
                        lens = await client.get("/api/v1/company-prep/lens/unified")
                        assert lens.status_code == 200, lens.text
                        readiness = lens.json()["readiness"]
                        assert readiness["score"] is None
                        coverage = readiness["coverage"]
                        assert coverage["independently_observed_skills"] == 1
                        assert coverage["demonstrated_skills"] == 1
                        assert coverage["required_skills"] > coverage["demonstrated_skills"]
                        assert coverage["skills_without_released_supply"] > 0
                        week=await client.get("/api/v1/study/week")
                        assert week.status_code==200,week.text
                        days=week.json()["days"]
                        assert len(days)==7
                        planned=[m["id"] for day in days for m in day["missions"] if m["status"]=="planned"]
                        assert len(planned)==len(set(planned))
                await outer.rollback()
    finally:
        await engine.dispose()
