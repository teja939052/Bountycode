"""WINDOW intelligence contract in isolated PostgreSQL using synthetic reviews.

The real source remains unpublished. All approvals and questions below are
in-memory test fixtures; this test cannot approve, publish or mutate real content.
"""
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import func, select

from app.content import lesson_release
from app.content.curriculum.registry import LESSON_REGISTRY, get_lesson_dict
from app.content.lesson_access import lesson_available
from app.models.content import QuestionMetadata
from app.models.identity import User
from app.models.learning import LearningAttempt, LearningEvidence, RepairMission, ReviewCard, Skill
from app.services import lesson_learning_context, question_store, released_assessment
from app.services.question_release import digest
from tests.pg_release_fixture import release_pg


@pytest.mark.asyncio
async def test_window_source_handoff_independent_evidence_and_repair(monkeypatch, release_pg):
    factory, uid = release_pg
    slug = "kinetic.dsa.pattern.sliding-window.02.v3"
    skill_name = "dsa.sliding_window"
    raw = LESSON_REGISTRY[slug]
    assert raw["skill_id"] == skill_name
    assert raw["trust_status"] == "UNVERIFIED"
    # No test may rely on or modify a real review decision.
    monkeypatch.setattr(lesson_release, "load_approvals", lambda: {})
    assert not lesson_available(get_lesson_dict(slug), slug)
    assert (await lesson_learning_context.read_context(None, uid, skill_name, released=False))["status"] == "preview_only"

    # Test-only approval lets us exercise the real gate and server contracts.
    approval = {"lesson_id": slug, "version": str(raw["version"]), "skill_id": skill_name,
                "source_sha256": lesson_release.lesson_digest(raw), "decision": "APPROVED",
                "reviewer": "TEST ONLY", "review_evidence": "isolated fixture",
                "reviewed_at": "2027-01-02"}
    monkeypatch.setattr(lesson_release, "load_approvals", lambda: {slug: approval})
    assert lesson_available(get_lesson_dict(slug), slug)

    sources = {}
    async with factory.begin() as db:
        skill = Skill(name=skill_name, topic="dsa", difficulty="medium", is_active=True)
        other = User(email=uuid4().hex + "@example.invalid", name="Other", password_hash="fixture")
        db.add_all([skill, other])
        await db.flush()
        other_id = other.id
        for i in range(3):
            q = {"id": f"fixture-window-{i}", "type": "mcq", "topic": "dsa",
                 "difficulty": "medium", "language": "python",
                 "question": f"TEST ONLY window fixture {i}: choose a valid count.",
                 "options": ["valid", "invalid"], "correct_index": 0,
                 "explanation": "Fixture explanation.", "assessment_only": True,
                 "cognitive_mapping": {"review_status": "HUMAN_REVIEWED", "version": "fixture",
                     "family": f"test-only-window-{i}", "components": [skill_name + ".fixture"]}}
            sources[q["id"]] = q
            db.add(QuestionMetadata(question_id=q["id"], topic="dsa", difficulty="medium",
                trust_status="TRUSTED", serving_status="PUBLISHED", is_active=True,
                content_bank="fixture", content_version="v1", content_hash=digest(q),
                canonical_skill_id=skill_name, estimated_minutes=2))
        await db.flush()
    monkeypatch.setattr(question_store, "get_source_question", lambda bank, qid: sources.get(qid) if bank == "fixture" else None)

    async with factory.begin() as db:
        initial = await lesson_learning_context.read_context(db, uid, skill_name, released=True)
        assert initial["status"] == "available"
        assert initial["assessment_available"] == 3
        assert initial["mastery"] is None
        first = await released_assessment.start(db, uid, skill_name)
        assert "correct_index" not in first["question"] and "explanation" not in first["question"]
        sid = UUID(first["session_id"])
        with pytest.raises(HTTPException) as denied:
            await released_assessment.view(db, other_id, sid)
        assert denied.value.status_code == 404
        operation = uuid4()
        correct = await released_assessment.answer(db, uid, sid, operation, "0", "v1")
        assert correct["result"]["correct"] is True
        assert await released_assessment.answer(db, uid, sid, operation, "0", "v1") == correct
        assert (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one() == 1
        assert (await db.execute(select(func.count()).select_from(LearningEvidence))).scalar_one() == 1
        assert (await db.execute(select(func.count()).select_from(ReviewCard))).scalar_one() == 1
        second = await released_assessment.start(db, uid, skill_name)
        assert second["question"]["id"] != first["question"]["id"]
        wrong = await released_assessment.answer(db, uid, UUID(second["session_id"]), uuid4(), "1", "v1")
        assert wrong["result"]["correct"] is False
        assert wrong["result"]["new_repair_mission_id"]
        context = await lesson_learning_context.read_context(db, uid, skill_name, released=True)
        assert context["mastery"]["recorded_attempts"] == 2
        assert context["open_repair_count"] == 1
        missions = (await db.execute(select(RepairMission).where(RepairMission.user_id == uid))).scalars().all()
        assert len(missions) == 1 and missions[0].status == "open"
        other_context = await lesson_learning_context.read_context(db, other_id, skill_name, released=True)
        assert other_context["mastery"] is None and other_context["open_repair_count"] == 0

        # Synthetic reviewed protocol families exercise real stage and evidence
        # behavior only; these records are not production content approvals.
        from app.services import cognitive_repair_runtime as repair
        from app.services.cognitive_protocol import PROTOCOL_VERSION
        discriminator = "test-window-boundary"
        for item, role in (("d1", "diagnostic"), ("d2", "diagnostic"),
                           ("i1", "intervention"), ("r1", "retest"), ("r2", "retest")):
            qid = "fixture-protocol-" + item
            q = {"id": qid, "type": "mcq", "topic": "dsa", "difficulty": "medium",
                 "language": "python", "question": "TEST ONLY protocol " + item,
                 "options": ["valid", "invalid"], "correct_index": 0,
                 "explanation": "Fixture explanation.", "assessment_only": role != "intervention",
                 "cognitive_mapping": {"review_status": "HUMAN_REVIEWED", "version": "fixture",
                                       "family": qid, "components": [skill_name + ".fixture"]},
                 "cognitive_protocol": {"review_status": "HUMAN_REVIEWED", "version": PROTOCOL_VERSION,
                     "role": role, "discriminator": discriminator,
                     **({"signals": {"1": discriminator}} if role == "diagnostic" else {})}}
            sources[qid] = q
            db.add(QuestionMetadata(question_id=qid, topic="dsa", difficulty="medium",
                trust_status="TRUSTED", serving_status="PUBLISHED", is_active=True,
                content_bank="fixture", content_version="v1", content_hash=digest(q),
                canonical_skill_id=skill_name, estimated_minutes=2))
        await db.flush()
        mission_id = UUID(wrong["result"]["new_repair_mission_id"])
        seen = {first["question"]["id"], second["question"]["id"]}
        for stage, option, expected_next in (
            ("diagnostic", "1", "diagnostic"),
            ("diagnostic", "1", "intervention"),
            ("intervention", "0", "retest"),
            ("retest", "0", "retest"),
            ("retest", "0", "complete"),
        ):
            view = await repair.advance(db, uid, mission_id)
            assert view["stage"] == stage
            question = view["question"]
            assert question["id"] not in seen
            seen.add(question["id"])
            assert set(question) == {"id", "version", "encounter_id", "prompt", "format", "options"}
            assert await repair.advance(db, uid, mission_id) == view
            op = uuid4()
            answer = await repair.answer(db, uid, mission_id, op, UUID(question["encounter_id"]), option, question["version"])
            assert answer["stage"] == expected_next
            assert answer["verified"] is (expected_next == "complete")
            assert await repair.answer(db, uid, mission_id, op, UUID(question["encounter_id"]), option, question["version"]) == answer
        assert len(seen) == 7
        context = await lesson_learning_context.read_context(db, uid, skill_name, released=True)
        assert context["mastery"]["recorded_attempts"] == 4
        assert context["open_repair_count"] == 0
        assert (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one() == 4
        assert (await db.execute(select(func.count()).select_from(LearningEvidence))).scalar_one() == 4


@pytest.mark.asyncio
async def test_window_runtime_restores_the_same_adapted_step(monkeypatch, release_pg):
    """A test-only approved real source can resume without granting mastery."""
    from app.services.lesson_runtime import LessonRuntime, public_runtime_lesson
    factory, uid = release_pg
    slug = "kinetic.dsa.pattern.sliding-window.02.v3"
    raw = LESSON_REGISTRY[slug]
    approval = {"lesson_id": slug, "version": str(raw["version"]), "skill_id": raw["skill_id"],
                "source_sha256": lesson_release.lesson_digest(raw), "decision": "APPROVED",
                "reviewer": "TEST ONLY", "review_evidence": "isolated fixture",
                "reviewed_at": "2027-01-02"}
    monkeypatch.setattr(lesson_release, "load_approvals", lambda: {slug: approval})
    public = public_runtime_lesson(slug)
    assert public and public["id"] == slug
    assert public["steps"][0]["step_id"] == slug + ":concept"
    for step in public["steps"]:
        assert "correct_index" not in step and "hints" not in step
    for item in public["assessment"]["questions"]:
        assert "correct_index" not in item and "explanation" not in item and "hints" not in item
    runtime = LessonRuntime()
    runtime._session_factory = factory
    first = await runtime.start_session(str(uid), slug)
    assert first["current_step_index"] == 0
    before, step, error = await runtime.get_current_step(first["session_id"])
    assert error is None and step["step_id"] == slug + ":concept"
    result, error = await runtime.submit_interaction(first["session_id"], str(uid), "continue",
        {"submission_id": "window-continue-1", "expected_step_index": 0, "expected_revision": 0})
    assert error is None and result.current_step_index == 1
    resumed_runtime = LessonRuntime()
    resumed_runtime._session_factory = factory
    resumed = await resumed_runtime.start_session(str(uid), slug)
    assert resumed["session_id"] == first["session_id"]
    assert resumed["current_step_index"] == 1 and resumed["revision"] == 1
    _, next_step, error = await resumed_runtime.get_current_step(resumed["session_id"])
    assert error is None and next_step["step_id"] == slug + ":example"
    denied, error = await resumed_runtime.submit_interaction(resumed["session_id"], str(uuid4()),
        "continue", {"submission_id": "other-user"})
    assert denied is None and error == "session_ownership_mismatch"
    replay, error = await resumed_runtime.submit_interaction(resumed["session_id"], str(uid), "continue",
        {"submission_id": "window-continue-1", "expected_step_index": 0, "expected_revision": 0})
    assert error is None and replay.current_step_index == 1
    async with factory.begin() as db:
        assert (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one() == 0
        assert (await db.execute(select(func.count()).select_from(LearningEvidence))).scalar_one() == 0


@pytest.mark.asyncio
async def test_runtime_http_release_gate_cursor_and_owner(release_pg, monkeypatch):
    """Exercise real runtime routes with a disposable database and test-only lesson."""
    from fastapi import FastAPI, Request
    from httpx import ASGITransport, AsyncClient
    from app.middleware.auth import get_current_user
    from app.routes import lesson_runtime as routes
    from app.services import lesson_runtime as runtime_module

    factory, uid = release_pg
    other_id = uuid4()
    slug = "fixture.runtime.journey"
    lesson = {
        "id": slug, "version": "1", "skill_id": "python.variables",
        "trust_status": "UNVERIFIED", "publication_status": "UNPUBLISHED",
        "steps": [
            {"title": "First", "step_type": "explain", "content": "Test fixture first step."},
            {"title": "Second", "step_type": "explain", "content": "Test fixture second step."},
        ],
    }
    original_lookup = runtime_module.get_lesson_dict
    monkeypatch.setattr(runtime_module, "get_lesson_dict",
                        lambda key: lesson if key == slug else original_lookup(key))
    monkeypatch.setattr(routes.LESSON_RUNTIME, "_session_factory", factory)
    app = FastAPI()
    app.include_router(routes.router)

    async def identity(request: Request):
        return {"id": request.headers.get("x-fixture-user", str(uid))}
    app.dependency_overrides[get_current_user] = identity
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        start_url = "/api/v1/lesson-runtime/session"
        denied = await client.post(start_url, json={"lesson_id": slug})
        assert denied.status_code == 404
        lesson.update(trust_status="TRUSTED", publication_status="PUBLISHED")
        started = await client.post(start_url, json={"lesson_id": slug})
        assert started.status_code == 200, started.text
        session = started.json()
        assert session["current_step_index"] == 0 and session["revision"] == 0
        path = f"/api/v1/lesson-runtime/{session['session_id']}/interact"
        action = {"action": "continue", "expected_step_index": 0, "expected_revision": 0,
                  "submission_id": str(uuid4())}
        foreign = await client.post(path, json=action, headers={"x-fixture-user": str(other_id)})
        assert foreign.status_code == 403
        response = await client.post(path, json=action)
        assert response.status_code == 200, response.text
        assert response.json()["current_step_index"] == 1
        assert response.json()["revision"] == 1
        retry = await client.post(path, json=action)
        assert retry.status_code == 200 and retry.json() == response.json()
        stale = await client.post(path, json={**action, "submission_id": str(uuid4())})
        assert stale.status_code == 409
        resumed = await client.post(start_url, json={"lesson_id": slug})
        assert resumed.status_code == 200
        assert resumed.json()["session_id"] == session["session_id"]
        assert resumed.json()["current_step_index"] == 1
        assert resumed.json()["revision"] == 1
