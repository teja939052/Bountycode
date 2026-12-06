"""Daily mission boundaries; actual DB/browser verification remains mandatory."""
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4
import pytest
from fastapi import HTTPException
from app.services import daily_missions as missions


def row(**overrides):
    return SimpleNamespace(**({"id": uuid4(), "user_id": uuid4(), "study_date": date(2026, 12, 6),
        "action_id": "lesson_example", "content_id": "example", "content_version": "v1",
        "status": "in_progress", "revision": 0, "step_index": 0, "phase": "learn",
        "estimated_minutes": 15, "completed_at": None} | overrides))


def test_bookmark_is_not_completion_and_replay_is_idempotent():
    r = row()
    missions.update_bookmark(r, 0, 1, "learn", 3)
    missions.update_bookmark(r, 0, 1, "learn", 3)
    assert (r.revision, r.step_index, r.status) == (1, 1, "in_progress")
    assert missions.view(r)["verified_completion"] is False


@pytest.mark.parametrize("revision,index,phase,code", [
    (1, 0, "learn", 409), (0, 3, "learn", 422),
    (0, 1, "assessment", 422), (0, -1, "learn", 422)])
def test_invalid_or_stale_bookmark_rejected(revision,index,phase,code):
    r = row()
    with pytest.raises(HTTPException) as exc:
        missions.update_bookmark(r, revision, index, phase, 3)
    assert exc.value.status_code == code
    assert r.revision == 0


@pytest.mark.asyncio
async def test_formative_failure_does_not_complete_and_pass_only_closes_reservation(monkeypatch):
    r = row()
    session = AsyncMock()
    owned = AsyncMock(return_value=r)
    monkeypatch.setattr(missions, "owned", owned)
    monkeypatch.setattr(missions, "released_steps", lambda _: [{}, {}])
    await missions.record_formative_check(session,r.user_id,r.id,"example","v1",passed=False)
    assert r.status == "in_progress"
    result = await missions.record_formative_check(session,r.user_id,r.id,"example","v1",passed=True)
    assert result["status"] == "completed"
    assert result["verified_completion"] is False
    revision = r.revision
    await missions.record_formative_check(session,r.user_id,r.id,"example","v1",passed=True)
    assert r.revision == revision
    owned.assert_awaited_with(session,r.user_id,r.id,lock=True)


@pytest.mark.asyncio
async def test_wrong_version_never_closes_mission(monkeypatch):
    r = row()
    monkeypatch.setattr(missions, "owned", AsyncMock(return_value=r))
    with pytest.raises(HTTPException) as exc:
        await missions.record_formative_check(AsyncMock(),r.user_id,r.id,"example","other",passed=True)
    assert exc.value.status_code == 409
    assert r.status == "in_progress"


@pytest.mark.asyncio
async def test_non_owned_mission_is_not_found():
    session = AsyncMock()
    session.execute.return_value = SimpleNamespace(scalar_one_or_none=lambda: None)
    with pytest.raises(HTTPException) as exc:
        await missions.owned(session,uuid4(),uuid4(),lock=True)
    assert exc.value.status_code == 404


def test_revoked_release_rejected(monkeypatch):
    monkeypatch.setattr(missions,"get_lesson_dict",lambda _: {})
    monkeypatch.setattr(missions,"lesson_available",lambda *args,**kw:False)
    with pytest.raises(HTTPException) as exc:
        missions.released_steps(row())
    assert exc.value.status_code == 409
