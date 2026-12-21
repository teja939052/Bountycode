from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4
import pytest
from fastapi import HTTPException
from app.services import released_assessment as assessment

@pytest.fixture
def context(monkeypatch):
    uid,encounter_id=uuid4(),uuid4()
    row=SimpleNamespace(id=uuid4(),lesson_id=assessment.PREFIX+"reserved-1",content_version="1",
        state=assessment.STATE,simulation_states={"skill_id":"python.variables","encounter_id":str(encounter_id)},
        step_results={},completed=False,completed_at=None)
    q={"id":"reserved-1","version":"1","skill_id":"python.variables","format":"single",
        "assessment_only":True,"question":"Which choice is correct?","options":["A","B"],
        "correct_index":1,"explanation":"B is correct.","hints":["Private hint"]}
    session=SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda:row)),flush=AsyncMock())
    monkeypatch.setattr(assessment,"_lock_user",AsyncMock())
    monkeypatch.setattr(assessment,"get_grading_question",AsyncMock(return_value=q))
    writer=AsyncMock(return_value={"bkt_updated":True,"mastery_after":"level_1","event_id":str(uuid4()),"xp_awarded":15})
    monkeypatch.setattr(assessment,"PostgresLearningService",lambda _:SimpleNamespace(record_activity=writer))
    return uid,row,q,session,writer

def test_assessment_projection_never_exposes_keys_or_hints(context):
    _,row,q,_,_=context
    dto=assessment._view(row,q)
    assert set(dto["question"])=={"id","version","encounter_id","prompt","format","options"}
    assert dto["result"] is None

@pytest.mark.asyncio
async def test_first_answer_and_exact_replay(context):
    uid,row,q,session,writer=context
    op=uuid4()
    result=await assessment.answer(session,uid,row.id,op,"1","1")
    assert result["result"]["correct"] is True
    assert result["result"]["mastery_level"]=="level_1"
    assert row.completed
    assert writer.call_args.kwargs["score"]==10
    assert writer.call_args.kwargs["award_reward"] is True
    assert result["result"]["xp_awarded"]==15
    assert writer.call_args.kwargs["activity_data"]["hints_used"]==0
    assert writer.call_args.kwargs["assessment_session_id"]==row.id
    assert await assessment.answer(session,uid,row.id,op,"1","1")==result
    writer.assert_awaited_once()
    with pytest.raises(HTTPException) as exc:
        await assessment.answer(session,uid,row.id,op,"0","1")
    assert exc.value.status_code==409

@pytest.mark.asyncio
async def test_invalid_version_or_missing_release_rejected(context):
    uid,row,q,session,writer=context
    with pytest.raises(HTTPException):
        await assessment.answer(session,uid,row.id,uuid4(),"1","old")
    q["assessment_only"]=False
    with pytest.raises(HTTPException):
        await assessment.answer(session,uid,row.id,uuid4(),"1","1")
    writer.assert_not_awaited()
    assert not row.completed

@pytest.mark.asyncio
async def test_unaccepted_evidence_does_not_mark_complete(context):
    uid,row,q,session,writer=context
    writer.return_value={"bkt_updated":False}
    with pytest.raises(HTTPException):
        await assessment.answer(session,uid,row.id,uuid4(),"0","1")
    assert not row.completed

@pytest.mark.asyncio
async def test_unknown_owned_session_rejected(context):
    uid,row,q,session,writer=context
    session.execute.return_value=SimpleNamespace(scalar_one_or_none=lambda:None)
    with pytest.raises(HTTPException) as exc:
        await assessment.answer(session,uid,row.id,uuid4(),"1","1")
    assert exc.value.status_code==404
    writer.assert_not_awaited()


@pytest.mark.asyncio
async def test_incorrect_assessment_does_not_award_reward(context):
    uid,row,q,session,writer=context
    writer.return_value={"bkt_updated":True,"mastery_after":"level_1","event_id":str(uuid4()),"xp_awarded":0}
    result=await assessment.answer(session,uid,row.id,uuid4(),"0","1")
    assert writer.call_args.kwargs["award_reward"] is False
    assert result["result"]["xp_awarded"]==0

@pytest.mark.asyncio
@pytest.mark.parametrize("mutation, expected", [
    (None, {"module": "passed"}),
    ("wrong", {"module": "attempted"}),
    ("stale_scope", {}),
    ("unaccepted", {}),
    ("mismatched_attempt", {}),
    ("mismatched_encounter", {}),
    ("mismatched_skill", {}),
    ("untrusted", {}),
    ("stale_question_version", {}),
])
async def test_completed_concept_checks_only_projects_accepted_exact_scope(mutation, expected):
    uid = uuid4()
    scope = {"slug":"module", "version":"2", "planning_id":"plan", "skill_id":"coding.variables"}
    attempt = SimpleNamespace(id=uuid4(), encounter_id=uuid4(), passed=True, question_id="reserved",
        attempt_metadata={"source":"released_assessment", "server_graded":True,
                          "trust_status":"TRUSTED", "content_version":"1"})
    row = SimpleNamespace(lesson_id=assessment.PREFIX+"reserved", content_version="1",
        simulation_states={"lesson_scope":dict(scope),"encounter_id":str(attempt.encounter_id)},
        step_results={"result":{"status":"accepted","attempt_id":str(attempt.id),"correct":True}})
    skill = scope["skill_id"]
    result = row.step_results["result"]
    if mutation == "wrong":
        attempt.passed = result["correct"] = False
    if mutation == "stale_scope":
        row.simulation_states["lesson_scope"]["version"] = "1"
    if mutation == "unaccepted":
        result["status"] = "pending"
    if mutation == "mismatched_attempt":
        result["attempt_id"] = str(uuid4())
    if mutation == "mismatched_encounter":
        row.simulation_states["encounter_id"] = str(uuid4())
    if mutation == "mismatched_skill":
        skill = "coding.types"
    if mutation == "untrusted":
        attempt.attempt_metadata["server_graded"] = False
    if mutation == "stale_question_version":
        attempt.attempt_metadata["content_version"] = "0"
    session = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(all=lambda:[(row,attempt,skill)])))
    assert await assessment.completed_concept_checks(session, uid, {"module":scope}) == expected
    from sqlalchemy.dialects.postgresql import dialect
    stmt = session.execute.call_args.args[0].compile(dialect=dialect())
    sql = str(stmt)
    assert "learning_sessions.user_id =" in sql and "learning_attempts.user_id =" in sql
    assert "learning_attempts.evidence_type =" in sql and "learning_attempts.attempt_number =" in sql
    assert "independent" in stmt.params.values() and uid in stmt.params.values()

@pytest.mark.asyncio
async def test_no_released_scope_never_queries_history():
    session = AsyncMock()
    assert await assessment.completed_concept_checks(session, uuid4(), {}) == {}
    session.execute.assert_not_awaited()
