"""Proposed coordinator regression: run on the real pinned checkout after patch.
No bank assets, official keys, network requests, or database writes.
"""
from copy import deepcopy
import itertools
import json

import pytest

from app.content.curriculum.registry import get_lesson_dict
from app.content.lesson_access import lesson_available, lesson_skill_id
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_public import public_lesson_content
from app.services import lesson_service

SLUG = "cs_http_api"
PRIVATE = {"correct_index", "correct_order", "expected_output", "deterministic_answer_key"}


def keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from keys(v)


def test_existing_registry_candidate_identity_and_release_gate():
    raw = get_lesson_dict(SLUG)
    assert raw["lesson_id"] == "cs_http_api_01"
    assert raw["version"] == "2.0.0"
    assert lesson_skill_id(raw) == "networking.http_https"
    assert raw["xp_reward"] == 0
    assert lesson_available(raw, SLUG, preview=True)
    assert not lesson_available(raw, SLUG)
    assert not raw["company_relevance"]
    assert [s["step_number"] for s in raw["steps"]] == list(range(1, len(raw["steps"]) + 1))


def test_native_projection_keeps_renderable_fields_and_hides_keys():
    raw = get_lesson_dict(SLUG)
    original = deepcopy(raw)
    lesson = adapt_for_lesson_player(raw, SLUG)
    public = public_lesson_content(lesson)
    assert raw == original
    assert not PRIVATE.intersection(keys(public))
    assert len(public["steps"]) == 9
    assert len(public["assessment"]["questions"]) == 4
    assert all("explanation" not in q for q in public["assessment"]["questions"])
    assert all("explanation" not in s for s in public["steps"] if s.get("options"))
    assert any(s["step_type"] == "order_steps" and len(s["options"]) == 5 for s in public["steps"])
    assert len([s for s in public["steps"] if s["step_type"] == "api_scenario" and s.get("request_preview")]) == 4
    # JSON serialization used by the existing HTTP response is supported.
    assert json.loads(json.dumps(public)) == public


def test_sequence_grader_accepts_exactly_one_permutation():
    raw = get_lesson_dict(SLUG)
    step = next(s for s in raw["steps"] if s["step_type"] == "order_steps")
    accepted = []
    for order in itertools.permutations(range(len(step["options"]))):
        correct, _ = lesson_service._grade_step_answer(step, ",".join(map(str, order)))
        if correct:
            accepted.append([step["options"][i] for i in order])
    assert accepted == [[
        "Resolve the hostname", "Establish the TCP connection",
        "Validate TLS and establish the secure channel",
        "Send the HTTP request", "Receive the HTTP response",
    ]]
    assert lesson_service._grade_step_answer(step, "bad")[0] is False
    assert lesson_service._grade_step_answer(step, "")[0] is None


@pytest.mark.asyncio
async def test_actual_preview_step_grading_is_formative(monkeypatch):
    monkeypatch.setattr(lesson_service, "preview_enabled", lambda: True)
    async def forbidden(*args, **kwargs):
        pytest.fail("Preview must not write progress, official evidence or XP")
    monkeypatch.setattr(lesson_service, "_run", forbidden)
    lesson = await lesson_service.get_public_lesson(SLUG)
    for step in lesson["steps"]:
        if step["step_type"] not in ("api_scenario", "order_steps"):
            continue
        correct_answer = str(step["correct_index"]) if "correct_index" in step else ",".join(map(str, step["correct_order"]))
        incorrect_answer = str((step["correct_index"] + 1) % len(step["options"])) if "correct_index" in step else ",".join(map(str, reversed(step["correct_order"])))
        for attempt, expected in ((correct_answer, True), (incorrect_answer, False)):
            result = await lesson_service.complete_step("synthetic-student", SLUG, step["step_id"], answer=attempt)
            assert result["correct"] is expected
            assert result["graded"] is True
            assert result["mode"] == "formative"
            assert result["verified"] is False and result["lesson_complete"] is False
            assert result["xp_earned"] == 0


@pytest.mark.asyncio
async def test_candidate_unavailable_outside_preview(monkeypatch):
    monkeypatch.setattr(lesson_service, "preview_enabled", lambda: False)
    assert await lesson_service.get_public_lesson(SLUG) is None
    with pytest.raises(ValueError, match="Lesson not found"):
        await lesson_service.complete_step("synthetic-student", SLUG, "cs_http_api_01:v2:predict_dns", answer="1")


def test_formative_check_items_have_unique_supported_ids():
    raw = get_lesson_dict(SLUG)
    questions = raw["assessment"]["questions"]
    ids = [s["step_id"] for s in raw["steps"]] + [q["step_id"] for q in questions]
    assert len(ids) == len(set(ids))
    for q in questions:
        assert len(q["options"]) == len(set(q["options"])) == 4
        assert sum(lesson_service._grade_step_answer(q, str(i))[0] is True for i in range(4)) == 1
    assert raw["assessment"]["mastery_threshold"] == 0.75

def test_real_lesson_router_preview_and_formative_check(monkeypatch):
    # Actual FastAPI route + actual grading and response projection; isolate
    # authentication/database dependencies. Not production auth or DB E2E.
    from uuid import UUID
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.routes import lessons
    from app.middleware.auth import get_current_user
    from app.database import get_session

    app = FastAPI()
    app.include_router(lessons.router)
    app.dependency_overrides[get_current_user] = lambda: {"id": str(UUID(int=1))}
    def no_db():
        # Preview flow must not use this object to execute a query.
        yield object()
    app.dependency_overrides[get_session] = no_db
    monkeypatch.setattr(lesson_service, "preview_enabled", lambda: True)
    client = TestClient(app)
    prefix = lessons.router.prefix
    raw = get_lesson_dict(SLUG)
    response = client.get(f"{prefix}/{SLUG}")
    assert response.status_code == 200
    public = response.json()
    assert not PRIVATE.intersection(keys(public))
    assert public["skill_id"] == "networking.http_https"
    for step in raw["steps"]:
        if step["step_type"] != "api_scenario":
            continue
        response = client.post(f"{prefix}/step", json={
            "lesson_id": SLUG, "step_id": step["step_id"],
            "answer": str(step["correct_index"]),
        })
        assert response.status_code == 200
        assert response.json()["correct"] is True
        assert response.json()["verified"] is False
    answer_map = {str(i): q["correct_index"] for i, q in enumerate(raw["assessment"]["questions"])}
    response = client.post(f"{prefix}/formative-check", json={"lesson_id": SLUG, "answers": answer_map})
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["score"] == 100 and result["passed"]
    assert result["mode"] == "formative" and result["verified_completion"] is False
    assert result["formative_progress_saved"] is False
    context = client.get(f"{prefix}/{SLUG}/learning-context")
    assert context.status_code == 200
    assert context.json()["status"] == "preview_only"
    assert context.json()["assessment_available"] == 0
    monkeypatch.setattr(lesson_service, "preview_enabled", lambda: False)
    assert client.get(f"{prefix}/{SLUG}").status_code == 404
