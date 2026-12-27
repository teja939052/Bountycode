"""Current owned timed formative practice routes; PostgreSQL concurrency is separate."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import HTTPException
from app.routes import company_mocks as route


def question():
    return {"id":"q1","version":"v1","format":"single","type":"mcq","skill_id":"dsa.arrays",
            "question":"Choose the first element.","options":["A","B"],"correct_index":0,
            "explanation":"A is first.","hints":["Read left to right."],"assessment_only":False,
            "companies":[],"trust_status":"TRUSTED","serving_status":"PUBLISHED"}


@pytest.fixture
def session_fixture(monkeypatch):
    stamp=datetime(2026,12,17,12,tzinfo=timezone.utc)
    row=SimpleNamespace(id=uuid4(),completed=False,completed_at=None,current_step_index=0,
                        simulation_states={"company":"unified","role":"","language":"python",
                          "bindings":[{"id":"q1","version":"v1","skill_id":"dsa.arrays"}],
                          "ends_at":(stamp+timedelta(minutes=10)).isoformat()},
                        step_results={"answers":{}})
    user={"id":str(uuid4())}
    session=SimpleNamespace(flush=AsyncMock())
    monkeypatch.setattr(route,"now",lambda:stamp)
    monkeypatch.setattr(route,"owned",AsyncMock(return_value=row))
    monkeypatch.setattr(route,"get_grading_question",AsyncMock(return_value=question()))
    return row,session,user,stamp


@pytest.mark.asyncio
async def test_in_progress_never_projects_private_answers(session_fixture):
    row,session,_,_=session_fixture
    view=await route.view(session,row)
    assert view["status"]=="in_progress"
    assert "review_items" not in view and "skill_review" not in view
    assert "correct_index" not in view["questions"][0]
    assert "explanation" not in view["questions"][0]


@pytest.mark.asyncio
async def test_answer_is_locked_and_completed_review_uses_shared_projection(session_fixture):
    row,session,user,_=session_fixture
    request=route.Choice(question_id="q1",version="v1",option_id=1)
    result=await route.answer(row.id,request,user,session)
    assert row.completed and result["completion_reason"]=="all_answered"
    assert result["result"]["correct"]==0
    assert result["skill_review"][0]["incorrect"]==1
    assert result["review_items"][0]["outcome"]=="incorrect"
    assert await route.answer(row.id,request,user,session)==result
    with pytest.raises(HTTPException) as exc:
        await route.answer(row.id,route.Choice(question_id="q1",version="v1",option_id=0),user,session)
    assert exc.value.status_code==409
    review=await route.review_question(row.id,"q1",user,session)
    assert review["review"]["selected"]["text"]=="B"
    assert review["review"]["correct"]["text"]=="A"
    assert review["explanation"]=="A is first."
    assert review["mastery_credit"] is False


@pytest.mark.asyncio
async def test_review_requires_completion_and_submitted_binding(session_fixture):
    row,session,user,stamp=session_fixture
    with pytest.raises(HTTPException) as exc:
        await route.review_question(row.id,"q1",user,session)
    assert exc.value.status_code==409
    route.finish(row,stamp,"finished_early")
    with pytest.raises(HTTPException) as exc:
        await route.review_question(row.id,"q1",user,session)
    assert exc.value.status_code==404
    route.get_grading_question.assert_not_awaited()


@pytest.mark.asyncio
async def test_review_refuses_revoked_or_changed_release(session_fixture):
    row,session,user,_=session_fixture
    await route.answer(row.id,route.Choice(question_id="q1",version="v1",option_id=0),user,session)
    route.get_grading_question.return_value=None
    with pytest.raises(HTTPException) as exc:
        await route.review_question(row.id,"q1",user,session)
    assert exc.value.status_code==409


@pytest.mark.asyncio
async def test_expired_or_revoked_in_progress_session_closes_without_keys(session_fixture):
    row,session,user,stamp=session_fixture
    row.simulation_states["ends_at"]=stamp.isoformat()
    result=await route.answer(row.id,route.Choice(question_id="q1",version="v1",option_id=0),user,session)
    assert result["completion_reason"]=="time_expired" and result["result"]["answered"]==0
    assert result["questions"]==[]
    row.completed=False
    row.simulation_states["ends_at"]=(stamp+timedelta(minutes=1)).isoformat()
    route.get_grading_question.return_value=None
    result=await route.view(session,row)
    assert result["completion_reason"]=="release_changed"
    assert result["questions"]==[] and "review_items" not in result


@pytest.mark.asyncio
async def test_missing_owned_row_does_not_resolve_question(monkeypatch):
    user={"id":str(uuid4())}
    session=SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda:None)))
    monkeypatch.setattr(route,"_lock_user",AsyncMock())
    lookup=AsyncMock()
    monkeypatch.setattr(route,"get_grading_question",lookup)
    with pytest.raises(HTTPException) as exc:
        await route.review_question(uuid4(),"q1",user,session)
    assert exc.value.status_code==404
    lookup.assert_not_awaited()
