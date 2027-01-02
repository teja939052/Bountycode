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
from app.models.learning import Skill, LearningAttempt, LearningEvidence, LearnerSkillState, BKTObservation, ReviewCard, RepairMission, LearningSession
from app.models.content import QuestionMetadata
from app.services.question_release import digest
from app.services import question_store, released_assessment as checks, released_practice
from fastapi import HTTPException, FastAPI
from httpx import ASGITransport, AsyncClient
from app.routes import lessons as lesson_routes, repair as repair_routes, questions as question_routes
from app.services import lesson_service
from app.content.lesson_access import lesson_skill_id
from app.content.curriculum.kinetic_intake import load_kinetic_intake
from app.database import get_session
from app.middleware.auth import get_current_user
from tests.pg_release_fixture import release_pg

@pytest.mark.asyncio
async def test_independent_assessment_roundtrip(monkeypatch):
    from app.content import lesson_release
    monkeypatch.setattr(lesson_release,"load_approvals",lambda:{})
    url=os.environ.get("SUPABASE_DB_URL","")
    parsed=urlsplit(url)
    if parsed.hostname not in {"localhost","127.0.0.1"} or parsed.path!="/bountycode_test":
        pytest.fail("This smoke test requires the isolated local bountycode_test database")
    engine=create_async_engine(url)
    schema="check_"+uuid4().hex
    try:
        async with engine.connect() as conn:
            async with conn.begin() as outer:
                identity = (await conn.execute(text(
                    "SELECT current_database(), current_user"
                ))).one()
                assert tuple(identity) == ("bountycode_test", "bountyops_test")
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
                factory=async_sessionmaker(bind=conn,expire_on_commit=False,join_transaction_mode="create_savepoint")
                async with factory() as db:
                    user=User(email="learner@example.invalid",name="Learner",password_hash="fixture")
                    other=User(email="other@example.invalid",name="Other",password_hash="fixture")
                    skill=Skill(name="coding.variables",topic="coding",difficulty="medium")
                    db.add_all([user,other,skill])
                    await db.flush()
                    fixtures={}
                    for i in range(3):
                        q={"id":f"fixture-{i}","type":"mcq","topic":"variables","difficulty":"medium", "language":"python",
                           "question":("Fixture: choose the numeric value assigned to a count.",
                                       "Fixture: choose the value of a variable after assignment.",
                                       "Fixture: choose a valid integer-valued loop counter.")[i],
                           "options":["4","text"],"correct_index":0,
                           "assessment_only":True,"explanation":"4 is an integer.",
                           # Synthetic test-only family identities; never canonical bank promotion.
                           "cognitive_mapping":{"review_status":"HUMAN_REVIEWED","version":"fixture-v1",
                                                "family":f"fixture-family-{i}",
                                                "components":[skill.name+".fixture_assignment"]}}
                        fixtures[q["id"]]=q
                        db.add(QuestionMetadata(question_id=q["id"],topic=q["topic"],difficulty=q["difficulty"],
                            trust_status="TRUSTED",serving_status="PUBLISHED",is_active=True,content_bank="fixture",
                            content_version="v1",content_hash=digest(q),canonical_skill_id=skill.name,estimated_minutes=2))
                    await db.flush()
                    monkeypatch.setattr(question_store,"get_source_question",lambda bank,qid:fixtures.get(qid))
                    assert await question_store.find(session=db)==[]
                    assert (await checks.catalog(db,user.id))[0]["available"]==3
                    # Do not offer or start Python-only assessments to a learner
                    # who selected Java unless Python is also selected.
                    user.onboarding = {"preparation_preferences_v1": {"language": "java"}}
                    await db.flush()
                    assert await checks.catalog(db,user.id) == []
                    with pytest.raises(HTTPException) as unavailable:
                        await checks.start(db,user.id,skill.name)
                    assert unavailable.value.status_code == 409
                    user.onboarding = {"preparation_preferences_v1": {"language": "java", "additional_languages": ["python"]}}
                    await db.flush()
                    assert (await checks.catalog(db,user.id))[0]["available"] == 3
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
                    app.include_router(question_routes.router)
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
                        # Every future authored batch inherits this real API contract.
                        drafts = load_kinetic_intake()
                        assert drafts
                        catalog = await client.get("/api/v1/lessons")
                        assert catalog.status_code == 200
                        assert not (set(drafts) & {item["slug"] for item in catalog.json()["lessons"]})
                        monkeypatch.setattr(lesson_service, "preview_enabled", lambda: True)
                        catalog = await client.get("/api/v1/lessons")
                        assert catalog.status_code == 200
                        assert set(drafts) <= {item["slug"] for item in catalog.json()["lessons"]}
                        for slug, raw in drafts.items():
                            base = "/api/v1/lessons/" + slug
                            public = await client.get(base)
                            assert public.status_code == 200, slug
                            dto = public.json()
                            assert dto["skill_id"] == lesson_skill_id(raw)
                            assert dto["teaching_mode"] == raw["teaching_mode"]
                            assert dto["mode"] == "formative"
                            cases = raw.get("worked_example", {}).get("teaching_cases")
                            if cases:
                                dynamic = [step for step in dto["steps"] if "teaching_cases" in step]
                                assert len(dynamic) == 1, slug
                                assert dynamic[0]["step_type"] == "explain"
                                assert dynamic[0]["teaching_cases"] == cases
                                assert all("teaching_cases" not in q for q in dto["assessment"]["questions"])

                            lenses = raw.get("worked_example", {}).get("language_lenses")
                            if lenses:
                                multilingual = [step for step in dto["steps"] if "language_lenses" in step]
                                assert len(multilingual) == 1, slug
                                assert multilingual[0]["language_lenses"] == lenses
                                assert set(lenses) == {"c", "cpp", "python", "java"}
                                assert all("language_lenses" not in q for q in dto["assessment"]["questions"])
                            assert all("correct_index" not in step for step in dto["steps"])
                            assert all("correct_index" not in q and "hints" not in q
                                       for q in dto["assessment"]["questions"])
                            context = await client.get(base + "/learning-context")
                            assert context.status_code == 200, slug
                            assert context.json()["status"] == "preview_only"
                            assert context.json()["assessment_available"] == 0
                            assert context.json()["mastery"] is None
                            for practice in raw["interactive_practice"]:
                                result = await client.post("/api/v1/lessons/step", json={
                                    "lesson_id": slug, "step_id": practice["id"],
                                    "answer": str(practice["correct_index"]),
                                })
                                assert result.status_code == 200, slug
                                assert result.json()["correct"] is True
                                assert result.json()["verified"] is False
                                assert result.json()["xp_earned"] == 0
                            result = await client.post("/api/v1/lessons/formative-check", json={
                                "lesson_id": slug,
                                "answers": {str(i): q["correct_index"] for i, q in enumerate(raw["assessment"])},
                            })
                            assert result.status_code == 200, slug
                            assert result.json()["passed"] is True
                            assert result.json()["verified_completion"] is False
                            assert result.json()["formative_progress_saved"] is False
                        monkeypatch.setattr(lesson_service, "preview_enabled", lambda: False)
                        for slug in drafts:
                            base = "/api/v1/lessons/" + slug
                            assert (await client.get(base)).status_code == 404, slug
                            assert (await client.get(base + "/learning-context")).status_code == 404, slug
                        for model in (LearningAttempt, LearningEvidence, LearnerSkillState, BKTObservation, ReviewCard, RepairMission):
                            assert (await db.execute(select(func.count()).select_from(model))).scalar_one() == 0
                        feedback = await client.post("/api/v1/lessons/formative-check",
                                                     json={"lesson_id": lesson_slug, "answers": {"0": 0}})
                        assert feedback.status_code == 200 and feedback.json()["passed"]
                        assert feedback.json()["verified_completion"] is False
                        assert feedback.json()["formative_progress_saved"] is True
                        first_pass = (await db.execute(select(LearningSession).where(
                            LearningSession.state=="formative_lesson_check"))).scalar_one()
                        completed_at = first_pass.completed_at
                        assert first_pass.user_id == user.id and first_pass.content_version == "v1"
                        assert (await client.post("/api/v1/lessons/formative-check",
                            json={"lesson_id":lesson_slug,"answers":{"0":0}})).json()["formative_progress_saved"] is True
                        await db.refresh(first_pass)
                        assert first_pass.completed_at == completed_at
                        assert (await db.execute(select(func.count()).select_from(LearningSession).where(
                            LearningSession.state=="formative_lesson_check"))).scalar_one()==1
                        assert (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one() == 0
                        assert (await client.get("/api/v1/repair/missions")).json()["missions"] == []
                    first=await checks.start(db,user.id,skill.name)
                    sid=__import__("uuid").UUID(first["session_id"])
                    # Changing language must not strand an active assessment.
                    user.onboarding = {"preparation_preferences_v1": {"language": "java"}}
                    await db.flush()
                    assert (await checks.catalog(db,user.id))[0]["available"] == 1
                    assert (await checks.start(db,user.id,skill.name))["session_id"]==first["session_id"]
                    user.onboarding = {"preparation_preferences_v1": {"language": "java", "additional_languages": ["python"]}}
                    await db.flush()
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
                    # Same prompt and ordered choices under a new ID/family must
                    # remain unavailable after the learner has seen the original.
                    alias={**fixtures["fixture-0"],"id":"fixture-alias",
                           "cognitive_mapping":{"review_status":"HUMAN_REVIEWED","version":"fixture-v1",
                                                "family":"fixture-alias-family",
                                                "components":[skill.name+".fixture_assignment"]}}
                    fixtures[alias["id"]]=alias
                    db.add(QuestionMetadata(question_id=alias["id"],topic=alias["topic"],difficulty=alias["difficulty"],
                        trust_status="TRUSTED",serving_status="PUBLISHED",is_active=True,content_bank="fixture",
                        content_version="v1",content_hash=digest(alias),canonical_skill_id=skill.name,estimated_minutes=2))
                    await db.flush()
                    remaining=await checks.catalog(db,user.id,skill.name)
                    assert all(item["id"]!="fixture-alias" for item in remaining)
                    assert sum(item["available"] for item in remaining)==2
                    card = (await db.execute(select(ReviewCard))).scalar_one()
                    initial_schedule = (card.next_review, card.interval, card.repetitions, card.ease_factor)
                    second=await checks.start(db,user.id,skill.name)
                    assert second["question"]["id"]!=first["question"]["id"]
                    await checks.answer(db,user.id,__import__("uuid").UUID(second["session_id"]),uuid4(),"1","v1")
                    await db.flush()
                    for model,n in [(LearningAttempt,2),(LearningEvidence,2),(BKTObservation,2),(ReviewCard,1),(RepairMission,1)]:
                        assert (await db.execute(select(func.count()).select_from(model))).scalar_one()==n
                    await db.refresh(card)
                    assert (card.next_review, card.interval, card.repetitions, card.ease_factor) == initial_schedule
                    # Simulate an elapsed due date only in this disposable schema.
                    # The upcoming ordinary repair follow-up must not consume it.
                    from datetime import datetime, timedelta, timezone
                    overdue = datetime.now(timezone.utc) - timedelta(days=1)
                    card.next_review = overdue
                    await db.flush()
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
                        followup_path = "/api/v1/repair/missions/" + mission_id + "/follow-up"
                        followup = await client.post(followup_path)
                        assert followup.status_code == 200, followup.text
                        check = followup.json()
                        assert check["repair_mission_id"] == mission_id
                        assert check["repair_resolution_verified"] is False
                        assert check["question"]["id"] not in {first["question"]["id"], second["question"]["id"]}
                        assert (await client.post(followup_path)).json()["session_id"] == check["session_id"]
                        check_path = "/api/v1/questions/assessment/" + check["session_id"]
                        identity["id"] = str(other.id)
                        assert (await client.post(followup_path)).status_code == 404
                        assert (await client.get(check_path)).status_code == 404
                        identity["id"] = str(user.id)
                        assert (await client.get(check_path)).json()["repair_mission_id"] == mission_id
                        payload = {"operation_id": str(uuid4()), "option_id": "0", "version": "v1"}
                        answered = await client.post(check_path + "/answer", json=payload)
                        assert answered.status_code == 200, answered.text
                        assert answered.json()["result"]["correct"] is True
                        assert answered.json()["repair_resolution_verified"] is False
                        await db.refresh(card)
                        assert card.next_review == overdue
                        assert card.repetitions == initial_schedule[2]
                        assert (await client.post(check_path + "/answer", json=payload)).json() == answered.json()
                        assert (await client.get("/api/v1/repair/missions")).json()["missions"][0]["status"] == "open"
                        assert (await client.post(followup_path)).status_code == 409
                        for model in (LearningAttempt, LearningEvidence, BKTObservation):
                            assert (await db.execute(select(func.count()).select_from(model))).scalar_one() == 3

                    await db.commit()
                await outer.rollback()
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_owned_due_and_upcoming_cards_and_unverified_review_rejection(release_pg):
    """Real persisted schedule rows; no client-authorized retention or evidence."""
    from datetime import datetime, timedelta, timezone
    from uuid import UUID
    from app.routes import srs

    factory, owner = release_pg
    now = datetime.now(timezone.utc)
    due_at = now - timedelta(days=2)
    future_at = now + timedelta(days=2)
    async with factory.begin() as db:
        another_user = User(email=f"{uuid4().hex}@example.invalid",
                            name="Another learner", password_hash="fixture")
        db.add(another_user)
        await db.flush()
        due = ReviewCard(user_id=owner, problem_id="owned-due", next_review=due_at,
                         difficulty="medium", interval=3, repetitions=1, ease_factor=2500)
        future = ReviewCard(user_id=owner, problem_id="owned-future", next_review=future_at,
                            difficulty="easy", interval=6, repetitions=2, ease_factor=2350)
        private = ReviewCard(user_id=another_user.id, problem_id="other-private",
                             next_review=due_at, difficulty="medium", interval=1,
                             repetitions=0, ease_factor=2500)
        db.add_all([due, future, private])
        await db.flush()
        due_id, future_id, private_id = due.id, future.id, private.id

    app = FastAPI()
    app.include_router(srs.router)

    async def authenticated():
        return {"id": str(owner)}

    async def session():
        async with factory() as db:
            yield db

    app.dependency_overrides[get_current_user] = authenticated
    app.dependency_overrides[get_session] = session

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/srs/cards")
        assert response.status_code == 200, response.text
        assert response.headers["cache-control"] == "private, no-store"
        cards = response.json()["cards"]
        assert [UUID(row["id"]) for row in cards] == [due_id, future_id]
        assert cards[1]["ease_factor"] == 2.35
        assert datetime.fromisoformat(cards[1]["next_review"].replace("Z", "+00:00")) == future_at

        response = await client.get("/api/v1/srs/due?limit=1")
        assert response.status_code == 200, response.text
        assert [UUID(row["id"]) for row in response.json()["cards"]] == [due_id]
        assert (await client.get("/api/v1/srs/cards?limit=0")).status_code == 422
        assert (await client.get("/api/v1/srs/due?limit=101")).status_code == 422

        for candidate in (due_id, future_id, private_id, uuid4()):
            rejected = await client.post(f"/api/v1/srs/cards/{candidate}/review?score=100")
            assert rejected.status_code == 409
            assert rejected.json()["detail"]["code"] == "verified_review_required"
            assert rejected.headers["cache-control"] == "private, no-store"

        async def malformed_identity():
            return {"id": "not-a-uuid"}

        app.dependency_overrides[get_current_user] = malformed_identity
        assert (await client.get("/api/v1/srs/due")).status_code == 401

        async def unauthorized():
            raise HTTPException(status_code=401, detail="Not authenticated")

        app.dependency_overrides[get_current_user] = unauthorized
        assert (await client.get("/api/v1/srs/cards")).status_code == 401
        assert (await client.post(f"/api/v1/srs/cards/{due_id}/review?score=100")).status_code == 401

    async with factory() as db:
        persisted = await db.get(ReviewCard, due_id)
        assert persisted.next_review == due_at
        assert persisted.repetitions == 1
        assert (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one() == 0
        assert (await db.execute(select(func.count()).select_from(LearningEvidence))).scalar_one() == 0


def test_review_schedule_transition_requires_elapsed_verified_retrieval():
    from datetime import datetime, timedelta, timezone
    from app.services.spaced_repetition import should_update_review_schedule

    now = datetime(2026, 12, 31, 9, tzinfo=timezone.utc)
    assert should_update_review_schedule(None, verified_retention=False, now=now)
    for due in (now - timedelta(days=1), now, now + timedelta(days=1)):
        assert not should_update_review_schedule(due, verified_retention=False, now=now)
    assert not should_update_review_schedule(now + timedelta(seconds=1), verified_retention=True, now=now)
    assert should_update_review_schedule(now, verified_retention=True, now=now)
    assert should_update_review_schedule(now - timedelta(days=1), verified_retention=True, now=now)
    with pytest.raises(ValueError):
        should_update_review_schedule(now.replace(tzinfo=None), verified_retention=True, now=now)


@pytest.mark.asyncio
async def test_delayed_retrieval_advances_due_schedule_only_after_verified_context(release_pg, monkeypatch):
    """A19: real accepted context checks; elapsed timestamps in a disposable schema."""
    from datetime import datetime, timedelta, timezone
    from uuid import UUID
    from app.services.cognitive_checks import VERSION as CHECK_VERSION

    factory, owner = release_pg
    async with factory.begin() as db:
        skill = Skill(name="coding.variables", topic="coding", difficulty="medium", is_active=True)
        db.add(skill)
        await db.flush()
        component = skill.name + ".fixture_assignment"
        fixtures = {}
        for key, kind, delay in (("a", "acquisition", None),
                                 ("b", "acquisition", None),
                                 ("r7", "retention", 7)):
            qid = "srs-context-fixture-" + key
            context = {"review_status": "HUMAN_REVIEWED", "version": CHECK_VERSION,
                       "kind": kind, "component": component, "context": "fixture"}
            if delay is not None:
                context.update(source_context="fixture", delay_days=delay)
            # Synthetic fixture only. This never registers or approves source content.
            raw = {"id": qid, "type": "mcq", "topic": "variables", "difficulty": "medium",
                   "question": f"Test-only context {key}", "options": ["valid", "invalid"],
                   "correct_index": 0, "assessment_only": True,
                   "explanation": "Fixture answer.", "cognitive_check": context,
                   "cognitive_mapping": {"review_status": "HUMAN_REVIEWED", "version": "fixture-v1",
                                         "family": qid, "components": [component]}}
            fixtures[qid] = raw
            db.add(QuestionMetadata(question_id=qid, topic="variables", difficulty="medium",
                                    trust_status="TRUSTED", serving_status="PUBLISHED", is_active=True,
                                    content_bank="fixture", content_version="v1", content_hash=digest(raw),
                                    canonical_skill_id=skill.name, estimated_minutes=5))
        await db.flush()
        monkeypatch.setattr(question_store, "get_source_question", lambda bank, qid: fixtures.get(qid))
        assert await question_store.find(session=db) == []

        # Fresh acquisition: two separate eligible families, no retention advancement.
        for _ in range(2):
            check = await checks.start(db, owner, skill.name)
            assert check["check_kind"] == "acquisition"
            assert "correct_index" not in check["question"]
            result = await checks.answer(db, owner, UUID(check["session_id"]), uuid4(), "0", "v1")
            assert result["result"]["correct"] is True
            assert result["result"]["check_kind"] == "acquisition"
        card = (await db.execute(select(ReviewCard).where(ReviewCard.user_id == owner))).scalar_one()
        assert card.repetitions == 1
        assert await checks.catalog(db, owner) == []
        with pytest.raises(HTTPException) as exc:
            await checks.start(db, owner, skill.name)
        assert exc.value.status_code == 409

        # Test-clock fixture: anchor rows and due date are aged inside this isolated
        # transaction. Neither a client timestamp nor a production clock is changed.
        now = datetime.now(timezone.utc)
        attempts = (await db.execute(select(LearningAttempt).where(
            LearningAttempt.user_id == owner).order_by(LearningAttempt.created_at, LearningAttempt.id)
        )).scalars().all()
        assert len(attempts) == 2
        for index, attempt in enumerate(attempts):
            attempt.created_at = now - timedelta(days=9-index)
        card.next_review = now - timedelta(days=1)
        overdue = card.next_review
        await db.flush()

        catalog = await checks.catalog(db, owner)
        assert catalog == [{"skill_id": skill.name, "available": 1, "next_kind": "retention"}]
        check = await checks.start(db, owner, skill.name)
        assert check["check_kind"] == "retention"
        assert check["question"]["id"] == "srs-context-fixture-r7"
        op = uuid4()
        result = await checks.answer(db, owner, UUID(check["session_id"]), op, "0", "v1")
        assert result["result"]["context_check_verified"] is True
        assert result["result"]["correct"] is True
        await db.refresh(card)
        assert card.next_review > overdue
        assert card.interval == 6
        assert card.repetitions == 2
        advanced = card.next_review
        assert await checks.answer(db, owner, UUID(check["session_id"]), op, "0", "v1") == result
        await db.refresh(card)
        assert card.next_review == advanced and card.repetitions == 2
        retained = (await db.execute(select(LearningAttempt).where(
            LearningAttempt.user_id == owner,
            LearningAttempt.question_id == "srs-context-fixture-r7"))).scalar_one()
        assert retained.evidence_type == "independent"
        assert retained.attempt_metadata["retention_verified"] is True
        assert retained.attempt_metadata["cognitive_check"]["delay_days"] == 7
        assert await checks.catalog(db, owner) == []
