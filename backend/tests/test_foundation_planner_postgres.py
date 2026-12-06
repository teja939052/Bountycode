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
from app.routes import lessons, questions, study, company_prep
from app.database import get_session
from app.middleware.auth import get_current_user
from scripts.foundation_review_packet import SLUGS, BANK, build_packet


@pytest.mark.asyncio
async def test_real_source_planner_learning_loop(monkeypatch):
    url = os.environ.get("SUPABASE_DB_URL", "")
    parsed = urlsplit(url)
    if parsed.hostname not in {"127.0.0.1","localhost"} or parsed.path != "/bountycode_test":
        pytest.fail("An isolated local bountycode_test database is mandatory")
    engine = create_async_engine(url)
    schema = "foundation_" + uuid4().hex
    try:
        async with engine.connect() as conn:
            async with conn.begin() as outer:
                await conn.execute(text("CREATE SCHEMA " + schema))
                await conn.execute(text("SET LOCAL search_path TO " + schema + ",public"))
                await conn.run_sync(Base.metadata.create_all)
                factory = async_sessionmaker(bind=conn,expire_on_commit=False,join_transaction_mode="create_savepoint")
                async with factory() as db:
                    user = User(email="foundation@example.invalid",name="Fixture learner",password_hash="fixture",
                        onboarding={"preparation_preferences_v1":{"language":"python","academic_year":1,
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
                    for route in (lessons,questions,study,company_prep):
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
                        initial=await today()
                        assert initial["next_action_id"] is None
                        budget_req={"date":initial["date"],"revision":initial["revision"],"minutes":90}
                        budget_saved=await client.put("/api/v1/study/today/budget",json=budget_req)
                        assert budget_saved.status_code==200,budget_saved.text
                        assert budget_saved.json()["budget_minutes"]==90
                        assert (await client.get("/api/v1/study/today")).json()["data"]["budget_minutes"]==90
                        assert (await client.put("/api/v1/study/today/budget",json=budget_req)).status_code==200
                        assert (await client.put("/api/v1/study/today/budget",json={**budget_req,"minutes":60})).status_code==409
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
                        launch={"action_id":task["id"],"version":task["version"],"budget_minutes":120}
                        started=await client.post("/api/v1/study/missions/start",json=launch)
                        assert started.status_code==200,started.text
                        mission=started.json()
                        assert (await client.post("/api/v1/study/missions/start",json=launch)).json()==mission
                        active=await today()
                        assert active["next_action_id"]==task["id"]
                        assert active["accounted_minutes"]==task["estimated_minutes"]
                        assert next(x for x in active["missions"] if x["id"]==task["id"])["status"]=="in_progress"
                        endpoint="/api/v1/study/missions/"+mission["mission_id"]
                        position={"revision":0,"step_index":0,"phase":"learn"}
                        saved_position=await client.put(endpoint+"/bookmark",json=position)
                        assert saved_position.status_code==200,saved_position.text
                        assert (await client.put(endpoint+"/bookmark",json=position)).json()==saved_position.json()
                        assert (await client.get(endpoint)).json()["revision"]==1
                        raw=LESSON_REGISTRY[slug]
                        dto=await client.get("/api/v1/lessons/"+slug)
                        assert dto.status_code==200 and "correct_index" not in dto.json()["assessment"]["questions"][0]
                        graded=await client.post("/api/v1/lessons/formative-check",json={"lesson_id":slug,
                            "answers":{str(i):q["correct_index"] for i,q in enumerate(raw["assessment"])}})
                        assert graded.status_code==200 and graded.json()["formative_progress_saved"] is True
                        assert (await client.get(endpoint)).status_code==409
                        assert (await today())["accounted_minutes"]==task["estimated_minutes"]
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
                        assert (await today())["accounted_minutes"]>0
                        week=await client.get("/api/v1/study/week")
                        assert week.status_code==200,week.text
                        days=week.json()["days"]
                        assert len(days)==7
                        planned=[m["id"] for day in days for m in day["missions"] if m["status"]=="planned"]
                        assert len(planned)==len(set(planned))
                await outer.rollback()
    finally:
        await engine.dispose()
