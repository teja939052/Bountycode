"""Exercise the real canonical learning transaction with isolated release fixtures."""
import json
from datetime import datetime, timezone, timedelta
import os
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import select, func, text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.models import Base
from app.models.identity import User
from app.models.learning import Skill, LearningAttempt, BKTObservation, ReviewCard, RepairMission
from app.models.content import QuestionMetadata
from app.services.question_release import digest
from app.services import question_store, released_assessment as checks, cognitive_repair_runtime


@pytest.mark.asyncio
async def test_targeted_repair_roundtrip(monkeypatch):
    url = os.environ.get("SUPABASE_DB_URL", "")
    parsed = urlsplit(url)
    if parsed.hostname not in {"localhost", "127.0.0.1"} or parsed.path != "/bountycode_test":
        pytest.fail("Requires isolated local bountycode_test PostgreSQL")
    engine = create_async_engine(url)
    schema = "targeted_" + uuid4().hex
    try:
        async with engine.connect() as conn:
            async with conn.begin():
                await conn.execute(text("CREATE SCHEMA " + schema))
                await conn.execute(text("SET LOCAL search_path TO " + schema + ",public"))
                await conn.run_sync(Base.metadata.create_all)
                factory = async_sessionmaker(bind=conn, expire_on_commit=False, join_transaction_mode="create_savepoint")
                async with factory() as db:
                    user = User(email="repair@example.invalid", name="Learner", password_hash="fixture")
                    other = User(email="other@example.invalid", name="Other", password_hash="fixture")
                    skill = Skill(name="coding.variables", topic="coding", difficulty="medium")
                    db.add_all([user, other, skill])
                    await db.flush()
                    bank = Path(__file__).resolve().parents[1] / "app/data/releases/discriminating_review_candidates.json"
                    fixtures = {q["id"]:q for q in json.loads(bank.read_text(encoding="utf-8"))["questions"]
                                if q["misconception_id"] == "prog.scalar_copy"}
                    assert len(fixtures) == 5
                    for q in fixtures.values():
                        db.add(QuestionMetadata(question_id=q["id"], topic=q["topic"], difficulty=q["difficulty"],
                            trust_status="TRUSTED", serving_status="PUBLISHED", is_active=True, content_bank="fixture",
                            content_version="1", content_hash=digest(q), canonical_skill_id=skill.name, estimated_minutes=2))
                    await db.flush()
                    monkeypatch.setattr(question_store, "get_source_question", lambda bank,qid: fixtures.get(qid))
                    from app.data.discriminating_probes import PROBES
                    assert (await checks.catalog(db, user.id))[0]["available"] == 2

                    async def answer(view, correct, op=None):
                        raw = fixtures[view["question"]["id"]]
                        option = raw["correct_index"] if correct else raw["options"].index(PROBES[raw["id"]].misconception)
                        return await checks.answer(db, user.id, UUID(view["session_id"]), op or uuid4(), str(option), "1")

                    first = await checks.start(db, user.id, skill.name)
                    a = await answer(first, False)
                    assert a["result"]["diagnostic"]["state"] == "supporting"
                    second = await checks.start(db, user.id, skill.name)
                    b = await answer(second, False)
                    assert b["result"]["diagnostic"]["state"] == "confirmed"
                    mission = (await db.execute(select(RepairMission))).scalar_one()
                    assert (await checks.targeted_repair_catalog(db,user.id))[0]["phase"] == "guided"
                    assert await checks.targeted_repair_catalog(db,other.id) == []
                    # A second repair protocol cannot claim an actionable targeted mission.
                    with pytest.raises(HTTPException) as conflict:
                        await cognitive_repair_runtime.advance(db,user.id,mission.id)
                    assert conflict.value.status_code == 409
                    with pytest.raises(HTTPException):
                        await checks.start(db,other.id,skill.name,repair_mission_id=mission.id)

                    guided = await checks.start(db,user.id,skill.name,repair_mission_id=mission.id)
                    assert guided["repair_phase"] == "guided"
                    assert guided["repair_instruction"]
                    with pytest.raises(HTTPException) as conflict:
                        await cognitive_repair_runtime.advance(db,user.id,mission.id)
                    assert conflict.value.status_code == 409
                    assert await checks.catalog(db,user.id) == []
                    with pytest.raises(HTTPException):
                        await checks.start(db,user.id,skill.name)
                    raw = fixtures[guided["question"]["id"]]
                    wrong = str((raw["correct_index"] + 1) % 3)
                    failed = await checks.answer(db,user.id,UUID(guided["session_id"]),uuid4(),wrong,"1")
                    assert failed["result"]["formative_only"] is True
                    assert failed["repair_resolution_verified"] is False
                    retry = await checks.start(db,user.id,skill.name,repair_mission_id=mission.id)
                    assert retry["session_id"] == guided["session_id"] and not retry["completed"]
                    correct = await answer(retry,True)
                    assert correct["result"]["formative_only"] is True
                    assert correct["result"]["mastery_level"] is None
                    assert not correct["result"].get("xp_awarded", 0)
                    assert "reward_receipt" not in correct["result"]
                    assert (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one() == 2
                    assert (await checks.targeted_repair_catalog(db,user.id))[0]["phase"] == "transfer"

                    transfer = await checks.start(db,user.id,skill.name,repair_mission_id=mission.id)
                    assert transfer["repair_phase"] == "transfer"
                    assert transfer["question"]["id"] not in {first["question"]["id"],second["question"]["id"],guided["question"]["id"]}
                    assert "repair_instruction" not in transfer
                    with pytest.raises(HTTPException):
                        await checks.view(db,other.id,UUID(transfer["session_id"]))
                    op = uuid4()
                    passed = await answer(transfer,True,op)
                    assert passed["repair_resolution_verified"] is True
                    assert passed["result"]["diagnostic"]["state"] == "resolved"
                    assert await answer(transfer,True,op) == passed
                    assert (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one() == 3
                    assert (await db.execute(select(func.count()).select_from(BKTObservation))).scalar_one() == 3
                    assert (await db.execute(select(func.count()).select_from(ReviewCard))).scalar_one() == 1
                    # Resolution is specific, never automatic closure of a broad skill obligation.
                    assert mission.status == "open"
                    assert await checks.targeted_repair_catalog(db,user.id) == []
                    with pytest.raises(HTTPException):
                        await checks.start(db,user.id,skill.name,repair_mission_id=mission.id)
                    assert await checks.catalog(db,user.id) == []
                    card = (await db.execute(select(ReviewCard))).scalar_one()
                    card.next_review = datetime.now(timezone.utc) - timedelta(days=1)
                    await db.flush()
                    assert (await checks.catalog(db,user.id))[0]["available"] == 1
                    review = await checks.start(db,user.id,skill.name)
                    assert review["retention_review"] is True
                    assert review["question"]["id"].endswith(".retention")
                    retained = await answer(review,True)
                    assert retained["result"]["diagnostic"]["state"] == "retained"
                    assert (await db.execute(select(func.count()).select_from(BKTObservation))).scalar_one() == 4
                    assert await checks.catalog(db,user.id) == []
                    await db.commit()
                await conn.execute(text("DROP SCHEMA "+schema+" CASCADE"))
    finally:
        await engine.dispose()
