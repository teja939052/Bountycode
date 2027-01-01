"""J01 additional golden repair transaction with real isolated PostgreSQL.

Uses the actual repository Java lesson, real JDK execution of two fixed
source-derived fixtures through the compiler HTTP boundary, and synthetic
source-hash-bound assessment families. No production promotions or arbitrary
host code execution. This does not certify the deployed isolated judge.
"""
import asyncio
import shutil
import subprocess
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from app.database import get_session
from app.middleware.auth import create_access_token
from app.middleware import auth as auth_middleware
from app.models.content import QuestionMetadata
from app.models.identity import User
from app.models.learning import LearningAttempt, LearningEvidence, BKTObservation, RepairMission, Skill, LearningSession
from app.routes import compiler, lessons, questions, repair, study
from app.content.curriculum.registry import LESSON_REGISTRY
from app.content import lesson_release
from app.services import code_executor, lesson_service, daily_planner, skill_assessment
from app.services import question_store, compiler_repair
from app.services.cognitive_protocol import PROTOCOL_VERSION
from app.services.cognitive_repair_runtime import available_repair_steps
from app.services.question_release import digest
from tests.pg_release_fixture import release_pg


@pytest.mark.asyncio
@pytest.mark.parametrize("runtime", ["java", "python"])
@pytest.mark.parametrize("release_pg", [False, True], indirect=True, ids=["orm", "migrations"])
async def test_java_repair_two_probes_and_two_fresh_retests(monkeypatch, release_pg, tmp_path, runtime):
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
                **({"signals": {"1": target}, "compiler_hypotheses": ["array_bounds"]} if role == "diagnostic" else {}),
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
        db.add(other)
        # Migration-only schema already contains the canonical skill identity.
        if (await db.execute(select(Skill).where(Skill.name == skill))).scalar_one_or_none() is None:
            db.add(Skill(name=skill, topic="coding", difficulty="medium", is_active=True))
        await db.flush()
        other_id = other.id
        for raw in sources.values():
            db.add(QuestionMetadata(question_id=raw["id"], topic=raw["topic"], difficulty=raw["difficulty"],
                trust_status="TRUSTED", serving_status="PUBLISHED", is_active=True,
                content_bank="fixture", content_version="v1", content_hash=digest(raw),
                canonical_skill_id=skill, estimated_minutes=2))
    monkeypatch.setattr(question_store, "get_source_question",
                        lambda bank, qid: sources.get(qid) if bank == "fixture" else None)
    # Test-only approval of a real, immutable authored Java lesson. Never
    # publish the source or mutate the actual release manifest.
    slug = "kinetic.java.application.10.v2"
    actual_lesson = LESSON_REGISTRY[slug]
    assert actual_lesson["skill_id"] == skill
    assert actual_lesson["trust_status"] == "UNVERIFIED"
    monkeypatch.setattr(lesson_release, "load_approvals", lambda: {slug: {
        "lesson_id": slug, "version": str(actual_lesson["version"]), "skill_id": skill,
        "source_sha256": lesson_release.lesson_digest(actual_lesson),
        "decision": "APPROVED", "reviewer": "TEST FIXTURE",
        "review_evidence": "isolated source test only", "reviewed_at": "2026-12-31",
    }})
    monkeypatch.setattr(lesson_service, "preview_enabled", lambda: False)
    java = shutil.which("java")
    assert java, "Java runtime is required for the golden journey"
    fixed = actual_lesson["worked_example"]["teaching_cases"][1]["code"]
    wrong = fixed.replace("i<a.length", "i<=a.length")
    assert wrong != fixed
    if runtime == "python":
        fixed = "a = [2, 4]\nprint([a[i] for i in range(len(a))])"
        wrong = fixed.replace("len(a)", "len(a)+1")
    # Test only: run the exact two known fixtures locally. No submitted or
    # arbitrary source is ever allowed to reach a host subprocess.
    async def fixture_post(url, *, json, headers):
        assert json["language"] == runtime
        if runtime == "java":
            assert json["files"][0]["name"] == "Main.java"
        assert 0 < json["run_timeout"] <= 3000
        source = json["files"][0]["content"]
        assert source in {fixed, wrong}, "Unapproved source cannot run on the test host"
        file = tmp_path / ("Main.java" if runtime == "java" else "main.py")
        file.write_text(source, encoding="utf-8")
        completed = await asyncio.to_thread(subprocess.run,
            ([java, "-Xmx96m", str(file)] if runtime == "java" else [__import__("sys").executable, "-I", str(file)]), cwd=tmp_path, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
        return SimpleNamespace(status_code=200, json=lambda: {"run": {
            "code": completed.returncode, "stdout": completed.stdout, "stderr": completed.stderr,
        }})
    monkeypatch.setenv("BOUNTYCODE_JAVA_AST_ENABLED", "1")
    monkeypatch.setattr(compiler_repair, "get_session_factory", lambda: factory)
    monkeypatch.setattr(auth_middleware.settings,"AUTH_PROVIDER","legacy")
    monkeypatch.setattr(compiler, "is_feature_enabled", lambda name: True)
    monkeypatch.setattr(compiler.settings, "DOCKER_SANDBOX_ENABLED", False)
    monkeypatch.setattr(compiler.engine, "_check_circuit_breaker", AsyncMock(return_value=True))
    monkeypatch.setattr(compiler.engine, "_get_client", AsyncMock(return_value=SimpleNamespace(post=fixture_post)))
    monkeypatch.setattr(compiler.engine, "_get_semaphore", AsyncMock(return_value=asyncio.Semaphore(1)))
    monkeypatch.setattr(compiler.engine, "_record_success", AsyncMock())
    monkeypatch.setattr(compiler.engine, "_record_failure", AsyncMock())
    monkeypatch.setattr(code_executor.request_metrics, "record", AsyncMock())
    for module in (daily_planner, study, skill_assessment, question_store):
        monkeypatch.setattr(module, "get_session_factory", lambda: factory)
    monkeypatch.setattr(daily_planner, "LESSON_SLUGS", (slug,))
    app = FastAPI()
    app.include_router(study.router)
    app.include_router(compiler.router)
    app.include_router(lessons.router)
    app.include_router(questions.router)
    app.include_router(repair.router)

    async def isolated_session():
        # The repair routes use the actual dependency's commit-on-exit contract.
        async with factory.begin() as db:
            yield db

    app.dependency_overrides[get_session] = isolated_session

    async def request(method, path, body=None, owner=uid, status=200):
        headers = {"Authorization": "Bearer " + create_access_token(str(owner))} if owner is not None else {}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            result = await client.request(method, path, headers=headers, **({"json": body} if body is not None else {}))
        assert result.status_code == status, result.text
        return result.json()

    async def attempts():
        async with factory() as db:
            return (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one()

    async def plan():
        return (await request("GET", "/api/v1/study/today?budget_minutes=120"))["data"]

    first_plan = await plan()
    assert not any(m["kind"] == "repair" for m in first_plan["missions"])
    await request("GET", "/api/v1/lessons/" + slug + "/learning-context", owner=None, status=401)
    lesson = await request("GET", "/api/v1/lessons/" + slug)
    assert "correct_index" not in lesson["assessment"]["questions"][0]
    context = await request("GET", "/api/v1/lessons/" + slug + "/learning-context")
    assert context["assessment_available"] == 1
    assert context["mastery"] is None
    run = "/api/v1/compiler/execute"
    failed = await request("POST", run, {"language": runtime, "code": wrong})
    assert not failed["success"] and ("ArrayIndexOutOfBoundsException" if runtime == "java" else "IndexError") in failed["stderr"]
    d = failed["diagnostics"]
    assert d["category"] == "runtime_failure" and d["syntax_tree_valid"]
    assert any(n["kind"] == ("ARRAY_ACCESS" if runtime == "java" else "Subscript") for n in d["static_findings"])
    assert {h["status"] for h in d["hypotheses"]} == {"unconfirmed"}
    assert not d["mastery_eligible"] and await attempts() == 0
    corrected = await request("POST", run, {"language": runtime, "code": fixed})
    assert corrected["success"] and corrected["stdout"] == "[2, 4]"
    assert not corrected["diagnostics"]["mastery_eligible"]
    formative = await request("POST", "/api/v1/lessons/formative-check", {
        "lesson_id": slug, "answers": {str(i): q["correct_index"]
                                      for i, q in enumerate(actual_lesson["assessment"])},
    })
    assert formative["formative_progress_saved"] and not formative["verified_completion"]
    assert await attempts() == 0

    base = "/api/v1/questions/assessment"
    initial = await request("POST", base + "/start", {"skill_id": skill})
    assert initial["question"]["id"] == "fixture-initial"
    outcome = await request("POST", base + "/" + initial["session_id"] + "/answer",
                            {"version": "v1", "operation_id": str(uuid4()), "option_id": "1"})
    assert outcome["result"]["correct"] is False
    mission_id = outcome["result"]["new_repair_mission_id"]
    assert mission_id and await attempts() == 1
    repair_plan = await plan()
    assert any(m["kind"] == "repair" and m["content_id"] == mission_id for m in repair_plan["missions"])
    path = "/api/v1/repair/missions/" + mission_id
    await request("POST", path + "/complete", status=409)
    await request("POST", path + "/cognitive/advance", owner=other_id, status=404)
    async with factory() as db:
        available = await available_repair_steps(db, uid)
        assert any(r["mission_id"] == mission_id and r["stage"] == "diagnostic" for r in available)

    linked = {"language": runtime, "code": wrong, "repair_mission_id": mission_id}
    await request("POST", run, linked, owner=other_id, status=404)
    linked_success = await request("POST", run, {**linked, "code": fixed})
    assert linked_success["repair"] == {"status": "not_matched"}
    selected = await request("POST", run, linked)
    assert selected["repair"]["status"] == "probe_available"
    first_probe = selected["repair"]["view"]
    assert first_probe["stage"] == "diagnostic" and not first_probe["verified"]
    assert "discriminator" not in str(first_probe) and "signals" not in str(first_probe)
    assert (await request("POST", run, linked))["repair"]["view"] == first_probe
    # Queue the same authenticated request, then run the actual worker handler
    # using the same isolated database and fixed compiler fixture.
    from app.services.code_execution_worker import CodeExecutionWorker
    worker = CodeExecutionWorker.__new__(CodeExecutionWorker)
    worker.engine = compiler.engine
    worker.ws_manager = SimpleNamespace(send_personal=AsyncMock())
    enqueue = AsyncMock(return_value="fixture-job")
    monkeypatch.setattr(compiler.job_queue, "enqueue", enqueue)
    queued = await request("POST", run, {**linked, "async_mode": True})
    assert queued["status"] == "queued"
    job = enqueue.await_args.args[0]
    assert job.user_id == str(uid) and job.payload["repair_mission_id"] == mission_id
    queued_result = await worker._handle_code_execution(job)
    assert queued_result["repair"]["view"] == first_probe
    assert worker.ws_manager.send_personal.await_args.args[0] == str(uid)
    assert await attempts() == 1
    async def change_source(item_id, new_source):
        async with factory.begin() as db:
            metadata = (await db.execute(select(QuestionMetadata).where(
                QuestionMetadata.question_id == item_id))).scalar_one()
            metadata.content_hash = digest(new_source)
        sources[item_id] = new_source

    seen = {initial["question"]["id"]}
    for index, (stage, option, next_stage) in enumerate((
        ("diagnostic", "1", "diagnostic"),
        ("diagnostic", "1", "intervention"),
        ("intervention", "0", "retest"),
        ("retest", "0", "retest"),
        ("retest", "0", "complete"),
    )):
        if index == 1:
            # Even an earlier accepted probe cannot route later repair after
            # its source changes while retaining the same content version.
            previous_id = first_probe["question"]["id"]
            original = sources[previous_id]
            await change_source(previous_id, {**original, "question": "TEST ONLY changed probe"})
            await request("POST", path + "/cognitive/advance", status=409)
            async with factory() as db:
                assert not await available_repair_steps(db, uid)
            assert await attempts() == 1
            await change_source(previous_id, original)
        view = await request("POST", path + "/cognitive/advance")
        assert view["stage"] == stage
        if index == 0:
            assert view == first_probe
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
        if index in {0, 3}:
            original = sources[q["id"]]
            before_attempts = await attempts()
            await change_source(q["id"], {**original, "question": "TEST ONLY same-version revision"})
            await request("POST", path + "/cognitive/advance", status=409)
            await request("POST", path + "/cognitive/answer", payload, status=409)
            assert await attempts() == before_attempts
            await change_source(q["id"], original)
        result = await request("POST", path + "/cognitive/answer", payload)
        assert result["stage"] == next_stage
        assert result["verified"] is (next_stage == "complete")
        assert await request("POST", path + "/cognitive/answer", payload) == result
        await request("POST", path + "/cognitive/answer", {**payload, "option_id": "0" if option == "1" else "1"}, status=409)
        assert await attempts() == 1 + max(0, index - 2)
        if index == 0:
            assert (await request("POST", run, linked))["repair"] == {"status": "not_matched"}

    await request("POST", run, linked, status=409)
    assert len(seen) == 6
    context = await request("GET", "/api/v1/lessons/" + slug + "/learning-context")
    assert context["open_repair_count"] == 0
    final_plan = await plan()
    assert not any(m["kind"] == "repair" and m["content_id"] == mission_id and m["status"] == "planned"
                   for m in final_plan["missions"])
    assert context["mastery"]["recorded_attempts"] == 3
    assert (await request("GET", "/api/v1/repair/missions"))["missions"] == []
    async with factory() as db:
        mission = (await db.execute(select(RepairMission))).scalar_one()
        assert mission.status == "completed"
        row = (await db.execute(select(LearningSession).where(
            LearningSession.state == "cognitive_repair_protocol"))).scalar_one()
        for entry in row.step_results["history"]:
            assert entry["release_binding"]["source_sha256"] == digest(sources[entry["item"]])
            if entry["role"] == "retest":
                from uuid import UUID
                attempt = await db.get(LearningAttempt, UUID(entry["attempt_id"]))
                assert attempt.attempt_metadata["repair_release_binding"] == entry["release_binding"]
        for model in (LearningAttempt, LearningEvidence, BKTObservation):
            assert (await db.execute(select(func.count()).select_from(model))).scalar_one() == 3
        assert not await available_repair_steps(db, uid)
