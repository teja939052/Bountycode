"""Owned, resumable repair protocol; no new mastery or reward writer."""
from datetime import datetime, timezone
from uuid import UUID
from fastapi import HTTPException
from sqlalchemy import select
from app.models.learning import LearningSession, RepairMission, Skill, QuestionEncounter
from app.services.released_assessment import _lock_user, _seen
from app.services.question_store import cognitive_protocol_items, get_grading_question
from app.services.cognitive_protocol import PROTOCOL_VERSION, protocol_item, select_item, next_stage, diagnostic_state, reviewed_distractor, validate_history
from app.services.cognitive_evidence import observed_families, record_exposure
from app.services.released_practice import choice_verdict
from app.services.postgres_learning import PostgresLearningService

STATE="cognitive_repair_protocol"
PREFIX="cognitive-repair:"

async def _owned(session, uid, mission_id):
    await _lock_user(session,uid)
    record=(await session.execute(select(RepairMission,Skill.name).join(
        Skill,Skill.id==RepairMission.skill_id).where(RepairMission.id==mission_id,
        RepairMission.user_id==uid,Skill.is_active.is_(True)).with_for_update(of=RepairMission))).one_or_none()
    if record is None:
        raise HTTPException(404,"Repair mission not found")
    mission,skill=record
    row=(await session.execute(select(LearningSession).where(
        LearningSession.user_id==uid,LearningSession.lesson_id==PREFIX+str(mission_id),
        LearningSession.state==STATE).with_for_update())).scalar_one_or_none()
    return mission,skill,row

def _history(row):
    if row is None:
        return []
    results = row.step_results
    return results.get("history", []) if isinstance(results, dict) else None

def _dto(row,mission,skill,q=None):
    history=_history(row)
    if not valid_repair_history(history):
        return {"mission_id":str(mission.id),"skill_id":skill,"stage":"unavailable",
                "verified":False,"history_count":0,"message":"Repair history requires reconciliation."}
    stage,_=next_stage(history)
    current=(row.simulation_states or {}).get("current") if row else None
    result={"mission_id":str(mission.id),"skill_id":skill,"stage":stage,
            "verified":mission.status=="completed" and bool(row and row.completed),
            "history_count":len(history),"feedback":(history[-1].get("feedback") if history else None)}
    if q and current:
        meta=current["mapping"]
        if stage=="intervention" and meta.get("instruction"):
            result["instruction"]=meta["instruction"]
        if stage=="intervention" and meta.get("lab"):
            result["lab"]=meta["lab"]
        result["question"]={"id":q["id"],"version":q["version"],"encounter_id":current["encounter"],
            "prompt":q["question"],"format":"single",
            "options":[{"id":str(i),"text":v} for i,v in enumerate(q["options"])]}
    return result

def valid_repair_history(history):
    # Persisted sessions from older versions may not have a complete evidence shape.
    try:
        return isinstance(history, list) and validate_history(history)
    except (KeyError, TypeError, ValueError, AttributeError, IndexError):
        return False


def current_snapshot_valid(current):
    return (isinstance(current, dict) and all(isinstance(current.get(k), str) and current[k]
            for k in ("item", "version", "encounter")) and isinstance(current.get("mapping"), dict))


def current_stage_matches(history, mapping):
    """Use the same stage contract for a resumed repair and planner visibility."""
    if not isinstance(mapping, dict) or not valid_repair_history(history):
        return False
    role, target = next_stage(history)
    return role in {"diagnostic", "intervention", "retest"} and mapping.get("role") == role and (target is None or mapping.get("discriminator") == target)


async def _question(session,row,skill):
    current=(row.simulation_states or {}).get("current")
    if not current_snapshot_valid(current) or not current_stage_matches(_history(row), current["mapping"]):
        raise HTTPException(409,"Repair state requires reconciliation.")
    q=await get_grading_question(current["item"],session=session,version=current["version"],lock=True,
                                 allow_reserved=True,allow_protocol=True)
    if not q or q["skill_id"]!=skill or protocol_item(q)!=current["mapping"] or not current_stage_matches(_history(row), current["mapping"]):
        raise HTTPException(409,"The reviewed release or repair stage changed; this repair remains open.")
    return q

async def _preferred_discriminator(session,uid,mission_id,skill):
    """Find the triggering accepted assessment, and re-read its exact release."""
    rows=(await session.execute(select(LearningSession).where(
        LearningSession.user_id==uid,LearningSession.state=="independent_assessment",
        LearningSession.completed.is_(True),
        LearningSession.step_results["result"]["new_repair_mission_id"].astext==str(mission_id)
    ).order_by(LearningSession.completed_at.desc(),LearningSession.id.desc()).limit(8))).scalars().all()
    for row in rows:
        result=(row.step_results or {}).get("result") or {}
        submission=(row.step_results or {}).get("submission") or {}
        if (result.get("status")!="accepted" or result.get("correct") is not False
            or not result.get("attempt_id") or not row.lesson_id.startswith("released-assessment:")
            or (row.simulation_states or {}).get("skill_id")!=skill):
            continue
        q=await get_grading_question(row.lesson_id.removeprefix("released-assessment:"),
            session=session,version=row.content_version,allow_reserved=True,allow_cognitive_check=True)
        if q and q["skill_id"]==skill:
            target=reviewed_distractor(q,submission.get("option_id"))
            if target:
                return target
    return None

async def advance(session,uid,mission_id):
    mission,skill,row=await _owned(session,uid,mission_id)
    if mission.status not in {"open","in_progress"}:
        return _dto(row,mission,skill)
    if row is None:
        from app.services.released_assessment import targeted_repair_catalog, _sessions
        active = any(not r.completed and r.simulation_states.get("repair_mission_id") == str(mission_id) for r in await _sessions(session, uid))
        targeted = any(x["mission_id"] == str(mission_id) for x in await targeted_repair_catalog(session, uid))
        if active or targeted:
            raise HTTPException(409, "Resume the available repair follow-up from this mission")
    if row and (row.simulation_states or {}).get("current"):
        return _dto(row,mission,skill,await _question(session,row,skill))
    history=_history(row)
    if not valid_repair_history(history):
        raise HTTPException(409,"Repair evidence history requires reconciliation.")
    stage,_=next_stage(history)
    if stage in {"uncertain","complete"}:
        return _dto(row,mission,skill)
    if len(history)>=32:
        return {**_dto(row,mission,skill),"stage":"unavailable","message":"Repair session limit reached; review with a tutor."}
    states=(await session.execute(select(LearningSession.simulation_states).where(
        LearningSession.user_id==uid))).scalars().all()
    seen=await _seen(session,uid)
    families=observed_families(states)
    preferred=await _preferred_discriminator(session,uid,mission_id,skill) if not history else None
    q=select_item(await cognitive_protocol_items(session,skill),history,seen,families,preferred=preferred)
    if not q:
        if stage=="diagnostic" and diagnostic_state(history)[1] and not diagnostic_state(history)[3]:
            return {**_dto(row,mission,skill),"stage":"uncertain","message":"The available probes did not establish a specific gap. Your mission stays open."}
        return {**_dto(row,mission,skill),"stage":"unavailable","message":"Not enough reviewed, unused repair material. Your mission stays open."}
    q=await get_grading_question(q["id"],session=session,version=q["version"],lock=True,
                                 allow_reserved=True,allow_protocol=True)
    if not q or q["skill_id"]!=skill or not current_stage_matches(history, protocol_item(q)):
        raise HTTPException(409,"Repair release unavailable")
    if row is None:
        row=LearningSession(user_id=uid,lesson_id=PREFIX+str(mission.id),content_version=PROTOCOL_VERSION,
            state=STATE,current_step_index=0,step_results={"history":[]},submissions=[],hints_used={},
            simulation_states={"skill_id":skill},max_retries_per_step=1,completed=False)
        session.add(row)
        await session.flush()
    encounter=QuestionEncounter(user_id=uid,assessment_session_id=row.id,question_id=q["id"])
    session.add(encounter)
    await session.flush()
    row.simulation_states={**record_exposure(row.simulation_states,q),
        "current":{"item":q["id"],"version":q["version"],"encounter":str(encounter.id),"mapping":protocol_item(q)}}
    await session.flush()
    return _dto(row,mission,skill,q)

async def answer(session,uid,mission_id,operation_id,encounter_id,option_id,version):
    mission,skill,row=await _owned(session,uid,mission_id)
    if row is None:
        raise HTTPException(404,"Repair session not found")
    history=_history(row)
    if not valid_repair_history(history):
        raise HTTPException(409,"Repair evidence history requires reconciliation.")
    for h in history:
        if h["operation_id"]==str(operation_id):
            if (h["encounter"],h.get("option"),h["version"])!=(str(encounter_id),option_id,version):
                raise HTTPException(409,"Operation already used")
            # A replay must not submit or expose another question.
            return _dto(row,mission,skill)
    current=(row.simulation_states or {}).get("current")
    if mission.status not in {"open","in_progress"} or not current_snapshot_valid(current) or current["encounter"]!=str(encounter_id) or current["version"]!=version:
        raise HTTPException(409,"Reload the current repair step")
    q=await _question(session,row,skill)
    meta=current["mapping"]
    stage,target=next_stage(history)
    if meta["role"]!=stage or (target and meta["discriminator"]!=target):
        raise HTTPException(409,"Repair stage changed")
    verdict=choice_verdict(q,option_id)
    writer=PostgresLearningService(session)
    attempt_id=None
    if stage=="retest":
        outcome=await writer.record_activity(user_id=uid,activity_type="assessment",
            score=10 if verdict["correct"] else 0,award_reward=False,
            assessment_session_id=row.id,encounter_id=encounter_id,activity_data={
                "skill_id":skill,"question_id":q["id"],"content_version":version,
                "grading_version":PROTOCOL_VERSION,"source":"cognitive_repair_retest",
                "server_graded":True,"submitted_answer":option_id,"hints_used":0,"attempt_number":1,
                "idempotency_key":"cognitive-retest:"+str(encounter_id)})
        if not outcome.get("bkt_updated"):
            raise HTTPException(409,"Independent evidence was not accepted")
        attempt_id=outcome["event_id"]
    # Diagnostics and interventions are formative. Do not leak discriminator labels.
    feedback=("Response recorded." if stage=="diagnostic" else
              q["explanation"] if stage=="intervention" else verdict["feedback"])
    entry={"role":stage,"discriminator":meta["discriminator"],"family":meta["family"],
           "item":q["id"],"version":version,"encounter":str(encounter_id),"operation_id":str(operation_id),
           "option":option_id,"correct":verdict["correct"],"signal":meta["signals"].get(option_id),
           "attempt_id":attempt_id,"at":datetime.now(timezone.utc).isoformat(),"feedback":feedback,
           "estimated_minutes":q["estimated_minutes"]}
    row.step_results={"history":history+[entry]}
    row.simulation_states={k:v for k,v in row.simulation_states.items() if k!="current"}
    row.current_step_index=len(history)+1
    await session.flush()
    if next_stage(history+[entry])[0]=="complete":
        await writer.close_cognitive_repair(uid,mission.id,row.id)
        row.completed=True
        row.completed_at=datetime.now(timezone.utc)
        await session.flush()
    return _dto(row,mission,skill)


async def available_repair_steps(session,uid):
    """Read-only planning projection. Never reserves an item or writes evidence."""
    pairs=(await session.execute(select(RepairMission,Skill.name).join(
        Skill,Skill.id==RepairMission.skill_id).where(
        RepairMission.user_id==uid,RepairMission.status.in_(["open","in_progress"]),
        Skill.is_active.is_(True)).order_by(RepairMission.created_at,RepairMission.id))).all()
    if not pairs:
        return []
    rows=(await session.execute(select(LearningSession).where(
        LearningSession.user_id==uid,LearningSession.state==STATE))).scalars().all()
    by_mission={row.lesson_id:row for row in rows}
    states=(await session.execute(select(LearningSession.simulation_states).where(
        LearningSession.user_id==uid))).scalars().all()
    seen=await _seen(session,uid)
    families=observed_families(states)
    inventory={}
    result=[]
    for mission,skill in pairs:
        row=by_mission.get(PREFIX+str(mission.id))
        if row and row.completed:
            continue
        history=_history(row)
        if not valid_repair_history(history):
            continue
        stage,_=next_stage(history)
        if stage not in {"diagnostic","intervention","retest"} or len(history)>=32:
            continue
        current=(row.simulation_states or {}).get("current") if row else None
        if current:
            if not current_snapshot_valid(current) or not current_stage_matches(history, current["mapping"]):
                continue
            q=await get_grading_question(current["item"],session=session,version=current["version"],
                allow_reserved=True,allow_protocol=True)
            if not q or q["skill_id"]!=skill or protocol_item(q)!=current["mapping"] or not current_stage_matches(history, current["mapping"]):
                continue
        else:
            if skill not in inventory:
                inventory[skill]=await cognitive_protocol_items(session,skill)
            preferred=await _preferred_discriminator(session,uid,mission.id,skill) if not history else None
            q=select_item(inventory[skill],history,seen,families,preferred=preferred)
        if q and q["skill_id"]==skill:
            result.append({"mission_id":str(mission.id),"skill_id":skill,"stage":stage,
                "question_id":q["id"],"version":q["version"],"minutes":q["estimated_minutes"]})
    return result
