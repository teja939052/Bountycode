import pytest
from app.services import lesson_service


@pytest.mark.asyncio
async def test_formative_check_is_not_verified_completion(monkeypatch):
    monkeypatch.setattr(lesson_service, "preview_enabled", lambda: True)
    monkeypatch.setattr(lesson_service, "get_lesson_dict", lambda _: {
        "steps": [{"step_id": "choice", "options": ["A", "B"], "correct_index": 0}]
    })
    async def forbidden(*args, **kwargs):
        pytest.fail("Formative feedback must not open the legacy write transaction")
    monkeypatch.setattr(lesson_service, "_run", forbidden)
    result = await lesson_service.complete_step("student", "lesson", "choice", answer="0")
    assert result["correct"] is True
    assert result["graded"] is True
    assert result["verified"] is False
    assert result["lesson_complete"] is False
    assert result["xp_earned"] == 0
    wrong = await lesson_service.complete_step("student", "lesson", "choice", answer="1")
    assert wrong["correct"] is False
    assert wrong["lesson_complete"] is False


@pytest.mark.asyncio
async def test_legacy_score_only_completion_rejected():
    with pytest.raises(ValueError, match="assessment encounter"):
        await lesson_service.record_lesson_progress("student", "lesson", 100)


@pytest.mark.asyncio
async def test_unreleased_lesson_does_not_grade_without_preview(monkeypatch):
    monkeypatch.setattr(lesson_service, "preview_enabled", lambda: False)
    monkeypatch.setattr(lesson_service, "get_lesson_dict", lambda _: {"steps":[{"step_id":"choice","options":["A","B"],"correct_index":0}]})
    assert await lesson_service.get_public_lesson("draft") is None
    with pytest.raises(ValueError, match="Lesson not found"):
        await lesson_service.complete_step("student","draft","choice",answer="0")
