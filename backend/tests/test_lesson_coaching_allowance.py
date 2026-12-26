"""Test actual route gating and the quota SQL contract without calling a provider."""
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4
import pytest
from fastapi import HTTPException
from app.services.lesson_coaching_allowance import reserve_lesson_request
from app.routes.captain_byte import LessonExplanationRequest, lesson_explanation


@pytest.mark.asyncio
async def test_remaining_allowance_and_atomic_statement():
    uid = uuid4()
    session = AsyncMock()
    result = MagicMock()
    session.execute.return_value = result
    result.scalar_one_or_none.side_effect = [1, 2, 3, None]
    for remaining in (2, 1, 0, None):
        assert await reserve_lesson_request(session, uid, "java.example") == remaining
    statement, params = session.execute.call_args.args
    assert "ON CONFLICT (user_id, lesson_id) DO UPDATE" in str(statement)
    assert "WHERE lesson_coaching_allowances.used < :limit" in str(statement)
    assert params == {"user_id": uid, "lesson_id": "java.example", "limit": 3}


@pytest.mark.asyncio
async def test_authorized_teaching_route_reserves_before_provider_and_fails_closed():
    row = {"lesson_id": "example", "title": "Example", "skill_id": "coding.variables", "steps":[
        {"step_id":"teach", "step_type":"explain", "content":"A variable holds a value."},
        {"step_id":"quiz", "step_type":"practice", "content":"PRIVATE", "correct_index":1}]}
    uid = {"id": str(uuid4())}
    session = AsyncMock()
    factory = MagicMock()
    factory.return_value.__aenter__ = AsyncMock(return_value=session)
    factory.return_value.__aexit__ = AsyncMock(return_value=False)
    async def provider(**kwargs):
        session.commit.assert_awaited()
        assert kwargs["facts"] == [{"id":"authored_explanation","text":"A variable holds a value."}]
        assert "PRIVATE" not in str(kwargs)
        return {"status":"authored_fallback","message":"A variable holds a value."}
    with patch("app.content.curriculum_quarantine.is_servable", return_value=True), patch(
            "app.content.curriculum.registry.get_lesson_dict", return_value=row), patch(
            "app.content.lesson_access.lesson_available", return_value=True) as available, patch(
            "app.services.lesson_service.get_public_lesson", new=AsyncMock(return_value=row)), patch(
            "app.database.get_session_factory", return_value=factory), patch(
            "app.services.lesson_coaching_allowance.reserve_lesson_request", new=AsyncMock(side_effect=[2, None, RuntimeError("db down")])) as reserve, patch(
            "app.routes.captain_byte.captain_byte_contextual", new=AsyncMock(side_effect=provider)) as model:
        req=LessonExplanationRequest(lesson_id="example",step_id="teach",student_message="Why?")
        assert (await lesson_explanation(req, uid))["remaining_requests"] == 2
        for code in (429,503):
            with pytest.raises(HTTPException) as err:
                await lesson_explanation(req, uid)
            assert err.value.status_code == code
        model.assert_awaited_once()
        with pytest.raises(HTTPException) as err:
            await lesson_explanation(req.model_copy(update={"step_id":"quiz"}), uid)
        assert err.value.status_code == 403
        available.return_value = False
        with pytest.raises(HTTPException) as err:
            await lesson_explanation(req, uid)
        assert err.value.status_code == 404
        assert reserve.await_count == 3
