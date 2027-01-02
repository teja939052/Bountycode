"""Lesson catalog and current PostgreSQL/formative service regression tests.

The legacy catalog is still audited for structure. Runtime tests exercise the
actual async API, release checks, and the no-evidence formative boundary.
No test can award verified mastery or XP through legacy lesson completion.
"""
from copy import deepcopy
import pytest
from fastapi import HTTPException
from app.services import lesson_service as service
from app.services.lessons import _DROPPED_DUPLICATES, _LESSONS
from app.content.curriculum.registry import LESSON_REGISTRY
from app.content.lesson_access import lesson_available
from app.content.lesson_public import public_lesson_content, _PRIVATE_KEYS
from app.services.skill_taxonomy import is_canonical

def test_catalog_has_no_duplicate_ids():
    assert _DROPPED_DUPLICATES == [], f"duplicate lesson ids: {_DROPPED_DUPLICATES}"
    listed = [l["id"] for l in _LESSONS.values()]
    assert len(listed) == len(set(listed))


def test_catalog_has_no_broken_prerequisites():
    ids = set(_LESSONS)
    broken = [
        (lesson_id, prereq)
        for lesson_id, lesson in _LESSONS.items()
        for prereq in (lesson.get("prerequisites") or [])
        if prereq not in ids
    ]
    assert broken == []


def test_catalog_has_no_template_filler():
    filler = [
        lesson_id
        for lesson_id, lesson in _LESSONS.items()
        if "Example code here" in str(lesson) or "hands-on examples" in str(lesson)
    ]
    assert filler == []


@pytest.mark.parametrize("lesson_id", sorted(_LESSONS))
def test_every_lesson_has_gradable_shape(lesson_id):
    """Every lesson must teach or test something; no empty shells."""
    lesson = _LESSONS[lesson_id]
    assert lesson["steps"], f"{lesson_id} has no steps"
    for step in lesson["steps"]:
        assert step["type"] in ("explain", "exercise", "quiz")
        if step["type"] == "quiz":
            assert step.get("options"), f"{lesson_id}/{step['id']} quiz has no options"
            assert isinstance(step.get("correctIndex"), int), (
                f"{lesson_id}/{step['id']} quiz has no server answer key"
            )



def assert_no_private(value):
    if isinstance(value, dict):
        assert not (_PRIVATE_KEYS & value.keys())
        for child in value.values():
            assert_no_private(child)
    elif isinstance(value, list):
        for child in value:
            assert_no_private(child)


@pytest.mark.parametrize("slug", sorted(LESSON_REGISTRY))
@pytest.mark.asyncio
async def test_public_lesson_never_leaks_answer_keys(slug, monkeypatch):
    # Explicit test-only preview permits inspection of unpublished drafts;
    # the production access gate is exercised separately.
    monkeypatch.setattr(service, "preview_enabled", lambda: True)
    raw = LESSON_REGISTRY[slug]
    lesson = await service.get_public_lesson(slug)
    if lesson is None:
        # Unsupported/quarantined entries must not escape via the public route.
        from app.routes.lessons import get_lesson_route
        with pytest.raises(HTTPException) as exc:
            await get_lesson_route(slug, user={"id": "student"})
        assert exc.value.status_code == 404
        return
    original = deepcopy(lesson)
    public = await service.sanitize_lesson(lesson)
    assert_no_private(public)
    assert lesson == original
    if slug.startswith("kinetic."):
        assert is_canonical(raw["skill_id"])
        assert not lesson_available(raw, slug, preview=False)


@pytest.fixture
def authored(monkeypatch):
    raw = {"slug": "fixture", "title": "Fixture", "domain": "coding",
           "steps": [{"step_id": "teach", "step_type": "explain", "explanation": "Teaching"},
                     {"step_id": "q", "step_type": "practice", "options": ["A", "B"],
                      "correct_index": 0, "explanation": "A is correct"},
                     {"step_id": "code", "step_type": "code_lab", "solution": "print(1)"}]}
    monkeypatch.setattr(service, "preview_enabled", lambda: True)
    monkeypatch.setattr(service, "get_lesson_dict", lambda slug: raw if slug == "fixture" else None)
    monkeypatch.setattr(service, "LESSON_SLUGS", ["fixture"])
    async def forbidden(*args, **kwargs):
        pytest.fail("Formative feedback cannot write learning progress or XP")
    monkeypatch.setattr(service, "_run", forbidden)
    return raw


@pytest.mark.asyncio
async def test_lesson_routes_return_sanitized_payloads(authored):
    from app.routes.lessons import get_lesson_route, list_all_lessons, search_lessons_route
    user = {"id": "student"}
    lesson = await get_lesson_route("fixture", user=user)
    assert_no_private(lesson)
    assert lesson["steps"][0]["explanation"] == "Teaching"
    assert "explanation" not in lesson["steps"][1]
    lesson["steps"][1]["options"].append("mutated")
    assert authored["steps"][1]["options"] == ["A", "B"]
    for result in (await list_all_lessons(track="coding", user=user),
                   await search_lessons_route("Fixture", user=user)):
        assert result["lessons"]
        assert_no_private(result)


@pytest.mark.asyncio
async def test_individual_step_route_never_returns_grading_keys(authored, monkeypatch):
    from app.routes import lesson as lesson_route

    raw = authored
    raw["steps"].append({
        "step_id": "assessment-private", "step_type": "assessment",
        "prompt": "Choose the correct option.", "options": ["A", "B"],
        "correct_index": 1, "correct_answer": "B", "answer": "B",
        "expected_answer": "B", "explanation": "The second option wins.",
        "repair_steps": ["Use option B."],
    })
    monkeypatch.setattr(lesson_route, "get_lesson_dict", lambda slug: raw if slug == "fixture" else None)
    monkeypatch.setattr(lesson_route, "lesson_available", lambda *args, **kwargs: True)

    result = await lesson_route.get_step("fixture", "assessment-private", user={"id": "student"})
    assert result["step_key"] == "assessment-private"
    assert_no_private(result["step"])
    assert "explanation" not in result["step"]
    assert "repair_steps" not in result["step"]


@pytest.mark.asyncio
async def test_legacy_lesson_routes_refuse_unreleased_content(monkeypatch):
    from fastapi import HTTPException
    from app.routes import lesson as lesson_route

    raw = {"slug": "unreleased-fixture", "title": "Unreleased", "trust_status": "UNVERIFIED",
           "publication_status": "UNPUBLISHED", "version": "v1", "steps": []}
    monkeypatch.setattr(lesson_route, "get_lesson_dict", lambda slug: raw if slug == "unreleased-fixture" else None)
    monkeypatch.setattr(lesson_route, "preview_enabled", lambda: False)

    with pytest.raises(HTTPException) as error:
        await lesson_route.get_lesson("unreleased-fixture", user={"id": "student"})
    assert error.value.status_code == 404

    with pytest.raises(HTTPException) as error:
        await lesson_route.get_step("unreleased-fixture", "private-step", user={"id": "student"})
    assert error.value.status_code == 404


@pytest.mark.asyncio
async def test_client_score_cannot_complete_lesson_without_owned_assessment(monkeypatch):
    from fastapi import HTTPException
    from app.routes import lesson as lesson_route

    raw = {"slug": "released-fixture", "title": "Released", "trust_status": "TRUSTED",
           "publication_status": "PUBLISHED", "version": "v1", "skill_id": "coding.variables",
           "steps": [], "assessment": {"mastery_threshold": 0.7}}
    monkeypatch.setattr(lesson_route, "get_lesson_dict", lambda slug: raw if slug == "released-fixture" else None)
    monkeypatch.setattr(lesson_route, "lesson_available", lambda *args, **kwargs: True)

    async def reject_score_only_completion(self, **kwargs):
        raise ValueError("Verified lesson completion requires an owned assessment encounter")

    monkeypatch.setattr(lesson_route.LessonService, "complete_lesson", reject_score_only_completion)
    with pytest.raises(HTTPException) as error:
        await lesson_route.complete_lesson(
            "released-fixture", lesson_route.CompleteRequest(score=100), user={"id": "student"})
    assert error.value.status_code == 409
    assert "owned assessment encounter" in error.value.detail


@pytest.mark.asyncio
async def test_unreleased_route_refuses_production(authored, monkeypatch):
    from app.routes.lessons import get_lesson_route, list_all_lessons
    monkeypatch.setattr(service, "preview_enabled", lambda: False)
    with pytest.raises(HTTPException) as exc:
        await get_lesson_route("fixture", user={"id": "student"})
    assert exc.value.status_code == 404
    assert (await list_all_lessons(user={"id": "student"}))["lessons"] == []


def test_static_lesson_routes_precede_dynamic_route():
    from app.routes.lessons import router
    paths = [route.path for route in router.routes]
    dynamic = paths.index("/api/v1/lessons/{lesson_id}")
    assert paths.index("/api/v1/lessons/progress") < dynamic
    assert paths.index("/api/v1/lessons/next") < dynamic


@pytest.mark.parametrize("answer,correct", [("0", True), ("1", False), ("bad", False), ("", None)])
@pytest.mark.asyncio
async def test_formative_quiz_grading_never_awards_completion(authored, answer, correct):
    result = await service.complete_step("student", "fixture", "q", answer=answer)
    assert result["is_correct"] is correct
    assert result["graded"] is (correct is not None)
    assert not result["step_completed"]
    assert not result["lesson_complete"]
    assert not result["lesson_verified"]
    assert result["xp_earned"] == 0
    if correct is not True:
        assert "A is correct" not in result["feedback"]


@pytest.mark.asyncio
async def test_unexecuted_code_and_explanation_never_award_mastery(authored):
    for step in ("code", "teach"):
        result = await service.complete_step("student", "fixture", step, code="print(1)")
        assert not result["graded"]
        assert not result["verified"]
        assert not result["lesson_complete"]
        assert result["xp_earned"] == 0


@pytest.mark.asyncio
async def test_legacy_score_only_completion_rejected():
    with pytest.raises(ValueError, match="assessment encounter"):
        await service.record_lesson_progress("student", "fixture", 100)


@pytest.mark.parametrize("score,tier", [(0,"critical"), (34.9,"critical"), (35,"high"), (59.9,"high"), (60,"medium"), (80,"low")])
def test_weakness_tier_uses_percentage_scale(score,tier):
    assert service.weakness_tier_for(score) == tier
