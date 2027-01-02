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
        step_results={},hints_used={},completed=False,completed_at=None)
    q={"id":"reserved-1","version":"1","skill_id":"python.variables","format":"single",
        "assessment_only":True,"question":"Which choice is correct?","options":["A","B"],
        "correct_index":1,"explanation":"B is correct.","hints":["Private hint"],
        "_release_source":{"bank":"fixture","sha256":"a"*64}}
    row.simulation_states["assessment_release_binding"]=assessment.reservation_binding(q)
    session=SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda:row, scalars=lambda:SimpleNamespace(all=lambda:[]))),flush=AsyncMock())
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
async def test_same_version_source_hash_change_rejects_resume_and_grade(context):
    uid, row, q, session, writer = context
    q["_release_source"] = {"bank": "fixture", "sha256": "b"*64}
    with pytest.raises(HTTPException) as exc:
        await assessment.view(session, uid, row.id)
    assert exc.value.status_code == 409
    with pytest.raises(HTTPException) as exc:
        await assessment.answer(session, uid, row.id, uuid4(), "1", "1")
    assert exc.value.status_code == 409
    writer.assert_not_awaited()
    assert not row.completed


@pytest.mark.asyncio
async def test_legacy_active_session_without_bound_source_cannot_upgrade_on_read(context):
    uid, row, q, session, writer = context
    row.simulation_states.pop("assessment_release_binding")
    with pytest.raises(HTTPException) as exc:
        await assessment.answer(session, uid, row.id, uuid4(), "1", "1")
    assert exc.value.status_code == 409
    writer.assert_not_awaited()
    assert "assessment_release_binding" not in row.simulation_states


def test_writer_requires_exact_owned_reservation_grade_and_assistance(context):
    _, row, q, _, _ = context
    encounter = row.simulation_states["encounter_id"]
    kwargs = {"encounter_id": encounter, "option_id": "1", "score": 10,
              "grading_version": assessment.GRADING_VERSION}
    expected = assessment.reservation_binding(q)
    assert assessment.verified_submission(row, q, **kwargs) == expected
    for patch in ({"score": 0}, {"score": 9}, {"option_id": "0"}, {"option_id": "99"},
                  {"encounter_id": str(uuid4())}, {"grading_version": "future"}):
        assert assessment.verified_submission(row, q, **{**kwargs, **patch}) is None
    row.hints_used = {"count": 1}
    assert assessment.verified_submission(row, q, **kwargs) is None
    row.hints_used = {}
    row.completed = True
    assert assessment.verified_submission(row, q, **kwargs) is None


@pytest.mark.asyncio
async def test_reviewed_family_exposure_after_reservation_blocks_grade(context):
    uid, row, q, session, writer = context
    q["cognitive_mapping"] = {"review_status": "HUMAN_REVIEWED", "version": "fixture-v1",
        "family": "test-only-family", "components": ["python.variables.assignment"]}
    row.simulation_states["assessment_release_binding"] = assessment.reservation_binding(q)
    row.simulation_states = assessment.record_exposure(row.simulation_states, q)
    # The owned-session lookup and exposure lookup are distinct SQL queries.
    session.execute.side_effect = [SimpleNamespace(scalar_one_or_none=lambda: row),
        SimpleNamespace(scalars=lambda: SimpleNamespace(all=lambda: [{"seen_cognitive_families": ["test-only-family"]}]))]
    with pytest.raises(HTTPException) as exc:
        await assessment.answer(session, uid, row.id, uuid4(), "1", "1")
    assert exc.value.status_code == 409
    writer.assert_not_awaited()


def test_repair_requires_reviewed_family_and_wrong_mapping_is_blocked(context):
    _, row, q, _, _ = context
    row.simulation_states["repair_mission_id"] = str(uuid4())
    assert not assessment.reservation_matches(row, q)
    q["cognitive_mapping"] = {"review_status": "UNREVIEWED", "version": "fixture-v1",
        "family": "test-only", "components": ["python.variables.assignment"]}
    assert assessment.reservation_binding(q) is None
    q["cognitive_mapping"]["review_status"] = "HUMAN_REVIEWED"
    row.simulation_states["assessment_release_binding"] = assessment.reservation_binding(q)
    row.simulation_states = assessment.record_exposure(row.simulation_states, q)
    assert assessment.reservation_matches(row, q)
    q["cognitive_mapping"]["family"] = "changed-family"
    assert not assessment.reservation_matches(row, q)


@pytest.mark.asyncio
async def test_accepted_result_exact_replay_stays_fixed_after_release_changes(context):
    uid, row, q, session, writer = context
    op = uuid4()
    original = await assessment.answer(session, uid, row.id, op, "1", "1")
    q["_release_source"]["sha256"] = "b"*64
    q["correct_index"] = 0
    assert await assessment.answer(session, uid, row.id, op, "1", "1") == original
    writer.assert_awaited_once()


@pytest.mark.asyncio
async def test_catalog_counts_family_variants_once_and_flags_unmapped_ordinary(context, monkeypatch):
    uid, _, q, session, _ = context
    q["cognitive_mapping"] = {"review_status": "HUMAN_REVIEWED", "version": "fixture-v1",
        "family": "test-only-family", "components": ["python.variables.assignment"]}
    variant = {**q, "id": "variant-2", "_release_source": {"bank": "fixture", "sha256": "b"*64}}
    ordinary = {k: v for k, v in q.items() if k != "cognitive_mapping"}
    ordinary["id"] = "legacy-ordinary"
    monkeypatch.setattr(assessment, "reserved_assessment_items", AsyncMock(return_value=[q, variant, ordinary]))
    monkeypatch.setattr(assessment, "_sessions", AsyncMock(return_value=[]))
    monkeypatch.setattr(assessment, "_languages", AsyncMock(return_value=["python"]))
    monkeypatch.setattr(assessment, "_seen", AsyncMock(return_value=set()))
    monkeypatch.setattr(assessment, "_seen_families", AsyncMock(return_value=set()))
    session.execute.return_value = SimpleNamespace(scalars=lambda: SimpleNamespace(all=lambda: ["python.variables"]))
    assert await assessment.catalog(session, uid) == [{
        "skill_id": "python.variables", "available": 2, "next_kind": "ordinary", "unmapped_family_count": 1}]

@pytest.mark.asyncio
async def test_catalog_passes_persisted_exposures_into_reserved_inventory(context, monkeypatch):
    uid, _, q, session, _ = context
    q["cognitive_mapping"] = {"review_status": "HUMAN_REVIEWED", "version": "fixture-v1",
        "family": "test-only-family", "components": ["python.variables.assignment"]}
    inventory = AsyncMock(return_value=[q])
    monkeypatch.setattr(assessment, "reserved_assessment_items", inventory)
    monkeypatch.setattr(assessment, "_sessions", AsyncMock(return_value=[]))
    monkeypatch.setattr(assessment, "_languages", AsyncMock(return_value=["python"]))
    monkeypatch.setattr(assessment, "_seen", AsyncMock(return_value=set()))
    monkeypatch.setattr(assessment, "_seen_families", AsyncMock(return_value={"persisted-choice-fingerprint"}))
    session.execute.return_value = SimpleNamespace(scalars=lambda: SimpleNamespace(all=lambda: ["python.variables"]))
    await assessment.catalog(session, uid)
    inventory.assert_awaited_once_with(session, None, seen_families={"persisted-choice-fingerprint"})

@pytest.mark.asyncio
async def test_catalog_keeps_own_active_reservation_visible_after_exposure_filter(context, monkeypatch):
    uid, row, q, session, _ = context
    row.simulation_states = assessment.record_exposure(row.simulation_states, q)
    monkeypatch.setattr(assessment, "reserved_assessment_items", AsyncMock(return_value=[]))
    monkeypatch.setattr(assessment, "_sessions", AsyncMock(return_value=[row]))
    monkeypatch.setattr(assessment, "_languages", AsyncMock(return_value=["python"]))
    monkeypatch.setattr(assessment, "_seen", AsyncMock(return_value=set()))
    own_keys = assessment.exposure_keys(q)
    monkeypatch.setattr(assessment, "_seen_families", AsyncMock(return_value=own_keys))
    monkeypatch.setattr(assessment, "family_conflict", AsyncMock(return_value=False))
    monkeypatch.setattr(assessment, "get_grading_question", AsyncMock(return_value=q))
    session.execute.return_value = SimpleNamespace(scalars=lambda: SimpleNamespace(all=lambda: ["python.variables"]))
    result = await assessment.catalog(session, uid)
    assert result[0]["active_session_id"] == str(row.id)
    assert result[0]["available"] == 1

@pytest.mark.asyncio
async def test_seen_families_carries_formative_exposure_into_assessment(context):
    uid, row, q, session, _ = context
    practice_q = {**q, "id": "practice-source"}
    practice_state = assessment.record_exposure({}, practice_q)
    session.execute.return_value = SimpleNamespace(scalars=lambda: SimpleNamespace(all=lambda: [practice_state]))
    keys = await assessment._seen_families(session, uid, [row])
    assert assessment.exposure_keys(practice_q) <= keys

@pytest.mark.asyncio
async def test_start_rejects_exact_choice_alias_before_reserving(context, monkeypatch):
    uid, prior, q, session, _ = context
    prior.completed = True
    prior.simulation_states = assessment.record_exposure(prior.simulation_states, q)
    alias = {**q, "id": "different-id-same-choice"}
    keys = assessment.exposure_keys(q)
    monkeypatch.setattr(assessment, "_sessions", AsyncMock(return_value=[prior]))
    monkeypatch.setattr(assessment, "_seen", AsyncMock(return_value={q["id"]}))
    monkeypatch.setattr(assessment, "_seen_families", AsyncMock(return_value=keys))
    monkeypatch.setattr(assessment, "reserved_assessment_items", AsyncMock(return_value=[alias]))
    monkeypatch.setattr(assessment, "_languages", AsyncMock(return_value=["python"]))
    session.execute.return_value = SimpleNamespace(scalar_one_or_none=lambda: uuid4())
    with pytest.raises(HTTPException) as exc:
        await assessment.start(session, uid, q["skill_id"])
    assert exc.value.status_code == 409
    assessment.reserved_assessment_items.assert_awaited_once_with(session, q["skill_id"], seen_families=keys)
    assessment.get_grading_question.assert_not_awaited()

@pytest.mark.asyncio
async def test_exact_exposure_alias_with_different_family_blocks_grade(context):
    uid, row, q, session, writer = context
    q["cognitive_mapping"] = {"review_status": "HUMAN_REVIEWED", "version": "fixture-v1",
        "family": "test-only-family", "components": ["python.variables.assignment"]}
    row.simulation_states["assessment_release_binding"] = assessment.reservation_binding(q)
    row.simulation_states = assessment.record_exposure(row.simulation_states, q)
    prior = {**q, "id": "different-id", "options": list(reversed(q["options"])),
             "cognitive_mapping": {**q["cognitive_mapping"], "family": "different-reviewed-label"}}
    exposed = assessment.record_exposure({}, prior)
    session.execute.side_effect = [SimpleNamespace(scalar_one_or_none=lambda: row),
        SimpleNamespace(scalars=lambda: SimpleNamespace(all=lambda: [exposed]))]
    with pytest.raises(HTTPException) as exc:
        await assessment.answer(session, uid, row.id, uuid4(), "1", "1")
    assert exc.value.status_code == 409
    writer.assert_not_awaited()
    assert not row.completed

@pytest.mark.asyncio
async def test_start_rejects_exact_choice_alias_before_reserving(context, monkeypatch):
    uid, prior, q, session, _ = context
    prior.completed = True
    prior.simulation_states = assessment.record_exposure(prior.simulation_states, q)
    alias = {**q, "id": "different-id-same-choice"}
    keys = assessment.exposure_keys(q)
    monkeypatch.setattr(assessment, "_sessions", AsyncMock(return_value=[prior]))
    monkeypatch.setattr(assessment, "_seen", AsyncMock(return_value={q["id"]}))
    monkeypatch.setattr(assessment, "_seen_families", AsyncMock(return_value=keys))
    monkeypatch.setattr(assessment, "reserved_assessment_items", AsyncMock(return_value=[alias]))
    monkeypatch.setattr(assessment, "_languages", AsyncMock(return_value=["python"]))
    session.execute.return_value = SimpleNamespace(scalar_one_or_none=lambda: uuid4())
    with pytest.raises(HTTPException) as exc:
        await assessment.start(session, uid, q["skill_id"])
    assert exc.value.status_code == 409
    assessment.reserved_assessment_items.assert_awaited_once_with(session, q["skill_id"], seen_families=keys)
    assessment.get_grading_question.assert_not_awaited()
