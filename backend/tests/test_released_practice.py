"""Formative practice contract tests; database concurrency is a separate integration concern."""
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4
import pytest
from fastapi import HTTPException
from app.services import released_practice as practice

def question():
    return {"id":"q1","version":"v1","format":"single","question":"Which value is even?",
            "options":["2","3"],"correct_index":0,"hints":["Check divisibility.","Divide by two."],
            "explanation":"Two is divisible by two."}

@pytest.fixture
def state(monkeypatch):
    row=SimpleNamespace(id=uuid4(),lesson_id=practice.lesson_key("q1"),state=practice.STATE,
                        content_version="v1",hints_used={},step_results={},completed=False,completed_at=None)
    q=question()
    monkeypatch.setattr(practice,"_owned",AsyncMock(return_value=(row,q)))
    return row,q,SimpleNamespace(flush=AsyncMock()),uuid4()

def test_verdict_rejects_invalid_option_and_bad_key():
    q=question()
    assert practice.choice_verdict(q,"0")["correct"] is True
    assert practice.choice_verdict(q,"1")["correct"] is False
    with pytest.raises(HTTPException) as exc:
        practice.choice_verdict(q,"2")
    assert exc.value.status_code==422
    q["correct_index"]=True
    with pytest.raises(HTTPException) as exc:
        practice.choice_verdict(q,"0")
    assert exc.value.status_code==503

def test_public_view_withholds_keys_and_unrevealed_hints(state):
    row,q,_,_=state
    view=practice._view(row,q)
    assert view["hints"]==[]
    assert view["hints_remaining"]==2
    assert view["verified_completion"] is False
    assert "correct_index" not in view["question"]
    assert "explanation" not in view["question"]

@pytest.mark.asyncio
async def test_answer_replay_and_conflict(state):
    row,q,session,user=state
    op=uuid4()
    first=await practice.answer(session,user,row.id,op,"0","v1")
    replay=await practice.answer(session,user,row.id,op,"0","v1")
    assert first==replay
    assert row.completed
    assert session.flush.await_count==1
    with pytest.raises(HTTPException) as exc:
        await practice.answer(session,user,row.id,op,"1","v1")
    assert exc.value.status_code==409

@pytest.mark.asyncio
async def test_hint_is_sequential_and_replay_safe(state):
    row,q,session,user=state
    op=uuid4()
    first=await practice.hint(session,user,row.id,op,"v1")
    assert first["hints"]==q["hints"][:1]
    assert await practice.hint(session,user,row.id,op,"v1")==first
    second=await practice.hint(session,user,row.id,uuid4(),"v1")
    assert second["hints"]==q["hints"]
    with pytest.raises(HTTPException) as exc:
        await practice.hint(session,user,row.id,uuid4(),"v1")
    assert exc.value.status_code==409

@pytest.mark.asyncio
async def test_stale_version_cannot_mutate(state):
    row,q,session,user=state
    with pytest.raises(HTTPException) as exc:
        await practice.answer(session,user,row.id,uuid4(),"0","old")
    assert exc.value.status_code==409
    session.flush.assert_not_awaited()

@pytest.mark.asyncio
async def test_missing_owner_row_does_not_fetch_grading_key(monkeypatch):
    lookup=AsyncMock()
    monkeypatch.setattr(practice,"get_grading_question",lookup)
    session=SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda:None)))
    with pytest.raises(HTTPException) as exc:
        await practice._owned(session,uuid4(),uuid4())
    assert exc.value.status_code==404
    lookup.assert_not_awaited()

@pytest.mark.asyncio
async def test_hint_operation_cannot_be_reused_as_answer(state):
    row,q,session,user=state
    op=uuid4()
    await practice.hint(session,user,row.id,op,"v1")
    with pytest.raises(HTTPException) as exc:
        await practice.answer(session,user,row.id,op,"0","v1")
    assert exc.value.status_code==409
    assert not row.completed

@pytest.mark.asyncio
async def test_revoked_release_is_not_returned(monkeypatch,state):
    row,q,session,user=state
    monkeypatch.undo()
    monkeypatch.setattr(practice,"get_grading_question",AsyncMock(return_value=None))
    session.execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda:row))
    with pytest.raises(HTTPException) as exc:
        await practice._owned(session,user,row.id)
    assert exc.value.status_code==404


def test_recovered_hint_guard_and_persisted_answer_visual_gate(state):
    row, q, _, _ = state
    q.update(assessment_only=False, trust_status="TRUSTED", serving_status="PUBLISHED")
    q["hints"] = ["2", "Check divisibility.", "Correct answer: A.", "Divide by two."]
    frames = [{"layout": "relation", "caption": f"Frame {i}",
               "cells": [{"label": "Step", "value": str(i)}]} for i in range(4)]
    q["practice_visuals"] = {"version": "practice-visual-v2", "review_status": "HUMAN_REVIEWED",
                             "neutral": [frames[0]], "hints": [[f] for f in frames],
                             "solution": None, "solution_sequence": [frames[0]]}
    row.hints_used = {"count": 1}
    row.step_results = {"verdict": {"status": "accepted", "correct": True}}
    view = practice._view(row, q)
    assert view["hints"] == ["Check divisibility."]
    assert view["hints_remaining"] == 1
    assert view["visuals"]["hints"] == [frames[1]]
    assert "solution_sequence" not in view["visuals"]
    row.completed = True
    row.step_results["submission"] = {"operation_id": "op", "option_id": "0"}
    assert practice._view(row, q)["visuals"]["solution_sequence"] == [frames[0]]
