"""Independent single-question concept checks using the existing session table.

No client-selected question, grading key, hint, score or transfer flag.
Reserved releases are reviewed separately from formative practice.
"""
from datetime import datetime, timezone
from uuid import UUID
from fastapi import HTTPException
from sqlalchemy import select
from app.models.identity import User
from app.models.learning import LearningSession, QuestionEncounter, Skill, RepairMission
from app.services.question_store import reserved_assessment_items, get_grading_question
from app.services.released_practice import choice_verdict
from app.services.postgres_learning import PostgresLearningService
from app.services.skill_taxonomy import is_canonical
from app.data.discriminating_probes import PROBES
from app.services.released_diagnostic_evidence import observation_for_release, summarize

PREFIX = "released-assessment:"
STATE = "independent_assessment"

async def _lock_user(session, uid):
    if (await session.execute(select(User.id).where(User.id == uid).with_for_update())).scalar_one_or_none() is None:
        raise HTTPException(404, "User not found")

async def _sessions(session, uid):
    return (await session.execute(select(LearningSession).where(
        LearningSession.user_id == uid, LearningSession.state == STATE
    ).order_by(LearningSession.created_at))).scalars().all()

async def _seen(session, uid):
    encounters = (await session.execute(select(QuestionEncounter.question_id).where(
        QuestionEncounter.user_id == uid
    ))).scalars().all()
    practice = (await session.execute(select(LearningSession.lesson_id).where(
        LearningSession.user_id == uid, LearningSession.lesson_id.startswith("released-practice:")
    ))).scalars().all()
    return set(encounters) | {p.removeprefix("released-practice:") for p in practice}

async def catalog(session, uid, skill_id=None):
    rows = await _sessions(session, uid)
    seen = await _seen(session, uid)
    active = {r.simulation_states.get("skill_id"): r.lesson_id.removeprefix(PREFIX)
              for r in rows if not r.completed}
    installed = set((await session.execute(select(Skill.name).where(Skill.is_active.is_(True)))).scalars().all())
    groups = {}
    for q in await reserved_assessment_items(session, skill_id):
        skill = q["skill_id"]
        if not _diagnostic_candidate(q):
            continue
        if skill not in installed or not is_canonical(skill):
            continue
        if q["id"] not in seen or active.get(skill) == q["id"]:
            entry = groups.setdefault(skill, {"skill_id":skill,"available":0})
            entry["available"] += 1
    return sorted(groups.values(), key=lambda x:x["skill_id"])

def _diagnostic_candidate(q):
    probe = PROBES.get(q['id'])
    # Transfer candidates cannot be allocated as ordinary diagnostics.
    # A separate repair-owned release and verification workflow is required.
    return probe is None or probe.purpose == 'diagnostic'


def _valid(q, skill):
    return bool(q and q.get("assessment_only") is True and q.get("format") == "single" and q.get("skill_id") == skill)

def _repair_context(row):
    mission_id = row.simulation_states.get("repair_mission_id")
    return {"repair_mission_id": mission_id, "repair_resolution_verified": False} if mission_id else {}


def _view(row, q):
    return {"session_id":str(row.id), "question":{
        "id":q["id"],"version":q["version"],"encounter_id":row.simulation_states["encounter_id"],
        "prompt":q["question"],"format":"single",
        "options":[{"id":str(i),"text":v} for i,v in enumerate(q["options"])]},
        "completed":row.completed,"result":(row.step_results or {}).get("result"),
        **_repair_context(row)}

async def start(session, uid, skill, *, repair_mission_id=None):
    if not is_canonical(skill):
        raise HTTPException(422, "Unknown skill")
    await _lock_user(session, uid)
    installed = (await session.execute(select(Skill.id).where(Skill.name == skill, Skill.is_active.is_(True)))).scalar_one_or_none()
    if installed is None:
        raise HTTPException(409, "Skill is not installed")
    if repair_mission_id is not None:
        mission = (await session.execute(select(RepairMission).where(
            RepairMission.id == repair_mission_id, RepairMission.user_id == uid,
            RepairMission.skill_id == installed, RepairMission.status.in_(["open", "in_progress"])
        ).with_for_update())).scalar_one_or_none()
        if mission is None:
            raise HTTPException(404, "Open repair mission not found for this skill")
    rows = await _sessions(session, uid)
    for row in rows:
        if row.completed or row.simulation_states.get("skill_id") != skill:
            continue
        if repair_mission_id is not None and row.simulation_states.get("repair_mission_id") != str(repair_mission_id):
            raise HTTPException(409, "Finish the active independent check before starting a repair follow-up")
        q = await get_grading_question(row.lesson_id.removeprefix(PREFIX), session=session, version=row.content_version, lock=True, allow_reserved=True)
        if _valid(q, skill):
            return _view(row,q)
        raise HTTPException(409, "Active assessment release changed; operator reconciliation required")
    seen = await _seen(session,uid)
    reserved = await reserved_assessment_items(session, skill)
    used = {r.lesson_id.removeprefix(PREFIX) for r in rows}
    for candidate in reserved:
        if not _diagnostic_candidate(candidate) or candidate["id"] in seen or candidate["id"] in used:
            continue
        q = await get_grading_question(candidate["id"], session=session, version=candidate["version"], lock=True, allow_reserved=True)
        if not _valid(q,skill):
            continue
        row = LearningSession(user_id=uid,lesson_id=PREFIX+q["id"],content_version=q["version"],
            state=STATE,current_step_index=0,step_results={},submissions=[],hints_used={},
            simulation_states={},max_retries_per_step=1,completed=False)
        session.add(row)
        await session.flush()
        encounter = QuestionEncounter(user_id=uid,assessment_session_id=row.id,question_id=q["id"])
        session.add(encounter)
        await session.flush()
        row.simulation_states = {"skill_id":skill,"encounter_id":str(encounter.id),
                                 **({"repair_mission_id":str(repair_mission_id)} if repair_mission_id is not None else {})}
        await session.flush()
        return _view(row,q)
    raise HTTPException(409, "No unused released assessment question for this skill")

async def view(session, uid, session_id):
    row = (await session.execute(select(LearningSession).where(
        LearningSession.id == session_id, LearningSession.user_id == uid, LearningSession.state == STATE
    ))).scalar_one_or_none()
    if row is None:
        raise HTTPException(404, "Assessment not found")
    if row.completed:
        return {"session_id":str(row.id),"completed":True,"result":row.step_results["result"], **_repair_context(row)}
    q = await get_grading_question(row.lesson_id.removeprefix(PREFIX), session=session,version=row.content_version,allow_reserved=True)
    if not _valid(q,row.simulation_states["skill_id"]):
        raise HTTPException(409, "Assessment release no longer available")
    return _view(row,q)

async def answer(session, uid, session_id, operation_id, option_id, version):
    await _lock_user(session, uid)
    row = (await session.execute(select(LearningSession).where(
        LearningSession.id == session_id,LearningSession.user_id == uid,LearningSession.state == STATE
    ).with_for_update())).scalar_one_or_none()
    if row is None:
        raise HTTPException(404,"Assessment not found")
    if row.content_version != version:
        raise HTTPException(409,"Assessment version changed")
    prior = (row.step_results or {}).get("submission")
    if prior:
        if prior != {"operation_id":str(operation_id),"option_id":option_id}:
            raise HTTPException(409,"Assessment already answered")
        return {"session_id":str(row.id),"completed":True,"result":row.step_results["result"], **_repair_context(row)}
    q = await get_grading_question(row.lesson_id.removeprefix(PREFIX), session=session,version=version,lock=True, allow_reserved=True)
    if not _valid(q,row.simulation_states["skill_id"]):
        raise HTTPException(409,"Assessment release no longer available")
    verdict = choice_verdict(q,option_id)
    result = await PostgresLearningService(session).record_activity(
        user_id=uid,activity_type="assessment",score=10 if verdict["correct"] else 0,
        activity_data={"skill_id":q["skill_id"],"question_id":q["id"],
            "content_version":version,"grading_version":"reserved-mcq-v1",
            "server_graded":True,"submitted_answer":option_id,"source":"released_assessment",
            "idempotency_key":"assessment:"+str(row.id),"hints_used":0,"attempt_number":1},
        award_reward=False,assessment_session_id=row.id,encounter_id=UUID(row.simulation_states["encounter_id"]))
    if not result.get("bkt_updated"):
        raise HTTPException(409,"Independent evidence was not accepted")
    outcome = {"status":"accepted","correct":verdict["correct"],"can_retry":False,
        "feedback":verdict["feedback"],"mastery_level":result["mastery_after"],"attempt_id":result["event_id"]}
    # A successful canonical BKT update above establishes a bound, graded,
    # independent encounter. Never accept a misconception flag from the client.
    observation = observation_for_release(q, option_id, uid, q["skill_id"])
    if observation is not None and observation.purpose == "diagnostic":
        observations = [observation]
        for prior_row in await _sessions(session, uid):
            if prior_row.id == row.id or not prior_row.completed:
                continue
            if prior_row.simulation_states.get("skill_id") != q["skill_id"]:
                continue
            prior_results = prior_row.step_results or {}
            if not prior_results.get("diagnostic_evidence_accepted"):
                continue
            prior_id = prior_row.lesson_id.removeprefix(PREFIX)
            if prior_id not in PROBES:
                continue
            prior_q = await get_grading_question(
                prior_id, session=session, version=prior_row.content_version,
                lock=True, allow_reserved=True)
            if prior_q is None:
                continue
            prior_observation = observation_for_release(
                prior_q, prior_results.get("submission", {}).get("option_id"),
                uid, q["skill_id"])
            if prior_observation is not None:
                observations.append(prior_observation)
        outcome["diagnostic"] = summarize(
            uid, q["skill_id"], observation.misconception_id, observations)
    row.step_results = {"submission":{"operation_id":str(operation_id),"option_id":option_id},"result":outcome,
                        "diagnostic_evidence_accepted": observation is not None and observation.purpose == "diagnostic"}
    row.completed = True
    row.completed_at = datetime.now(timezone.utc)
    await session.flush()
    return {"session_id":str(row.id),"completed":True,"result":outcome, **_repair_context(row)}
