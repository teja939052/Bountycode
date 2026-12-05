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
from fastapi import HTTPException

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
                    await db.commit()
                await conn.execute(text("DROP SCHEMA "+schema+" CASCADE"))
    finally:
        await engine.dispose()
