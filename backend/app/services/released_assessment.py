"""Independent single-question concept checks using the existing session table.

No client-selected question, grading key, hint, score or transfer flag.
Reserved releases are reviewed separately from formative practice.
"""
from datetime import datetime, timezone
from uuid import UUID
from fastapi import HTTPException
from sqlalchemy import select
from app.models.identity import User
from app.models.learning import LearningSession, QuestionEncounter, Skill, RepairMission, ReviewCard
from app.services.question_store import reserved_assessment_items, get_grading_question
from app.services.released_practice import choice_verdict
from app.services.postgres_learning import PostgresLearningService
from app.services.skill_taxonomy import is_canonical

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
    active = {r.simulation_states.get("skill_id"): (r.lesson_id.removeprefix(PREFIX),r.content_version)
              for r in rows if not r.completed and not (r.simulation_states or {}).get("withdrawn")}
    installed = set((await session.execute(select(Skill.name).where(Skill.is_active.is_(True)))).scalars().all())
    groups = {}
    for q in await reserved_assessment_items(session, skill_id):
        skill = q["skill_id"]
        if skill not in installed or not is_canonical(skill):
            continue
        if q["id"] not in seen or active.get(skill) == (q["id"],q["version"]):
            entry = groups.setdefault(skill, {"skill_id":skill,"available":0})
            entry["available"] += 1
    return sorted(groups.values(), key=lambda x:x["skill_id"])

def _valid(q, skill):
    return bool(q and q.get("assessment_only") is True and q.get("format") == "single" and q.get("skill_id") == skill)

def _repair_context(row):
    mission_id = row.simulation_states.get("repair_mission_id")
    review_id = row.simulation_states.get("review_card_id")
    return {**({"repair_mission_id": mission_id, "repair_resolution_verified": bool((row.step_results or {}).get("result", {}).get("repair_resolution_verified", False))} if mission_id else {}),
            **({"review_card_id": review_id} if review_id else {})}


def _view(row, q):
    return {"session_id":str(row.id), "question":{
        "id":q["id"],"version":q["version"],"encounter_id":row.simulation_states["encounter_id"],
        "prompt":q["question"],"format":"single",
        "options":[{"id":str(i),"text":v} for i,v in enumerate(q["options"])]},
        "completed":row.completed,"result":(row.step_results or {}).get("result"),
        **_repair_context(row)}

async def start(session, uid, skill, *, repair_mission_id=None, review_card_id=None):
    if not is_canonical(skill):
        raise HTTPException(422, "Unknown skill")
    await _lock_user(session, uid)
    installed = (await session.execute(select(Skill.id).where(Skill.name == skill, Skill.is_active.is_(True)))).scalar_one_or_none()
    if installed is None:
        raise HTTPException(409, "Skill is not installed")
    mission = None
    if repair_mission_id is not None:
        mission = (await session.execute(select(RepairMission).where(
            RepairMission.id == repair_mission_id, RepairMission.user_id == uid,
            RepairMission.skill_id == installed, RepairMission.status.in_(["open", "in_progress"])
        ).with_for_update())).scalar_one_or_none()
        if mission is None:
            raise HTTPException(404, "Open repair mission not found for this skill")
    if repair_mission_id is not None and review_card_id is not None:
        raise HTTPException(422, "Choose one follow-up context")
    card = None
    if review_card_id is not None:
        card = (await session.execute(select(ReviewCard).where(
            ReviewCard.id == review_card_id, ReviewCard.user_id == uid,
            ReviewCard.problem_id == str(installed)
        ).with_for_update())).scalar_one_or_none()
        if card is None:
            raise HTTPException(404, "Review card not found for this skill")
        if card.next_review > datetime.now(timezone.utc):
            raise HTTPException(409, "Review is not due yet")
    rows = await _sessions(session, uid)
    for row in rows:
        if row.completed or row.simulation_states.get("skill_id") != skill or row.simulation_states.get("withdrawn"):
            continue
        q = await get_grading_question(row.lesson_id.removeprefix(PREFIX), session=session, version=row.content_version, lock=True, allow_reserved=True)
        if not _valid(q, skill):
            row.simulation_states = {**row.simulation_states,"withdrawn":True}
            continue
        if repair_mission_id is not None and row.simulation_states.get("repair_mission_id") != str(repair_mission_id):
            raise HTTPException(409, "Finish the active independent check before starting a repair follow-up")
        if review_card_id is not None and row.simulation_states.get("review_card_id") != str(review_card_id):
            raise HTTPException(409, "Finish the active independent check before starting a due review")
        return _view(row,q)
    seen = await _seen(session,uid)
    reserved = await reserved_assessment_items(session, skill)
    used = {r.lesson_id.removeprefix(PREFIX) for r in rows}
    if mission is not None:
        from app.services.evidence_aggregate import independent_rows
        from app.services.retrieval_policy import linked_failures, targeted_retest_eligible
        prior = await independent_rows(session, uid, installed)
        failures = await linked_failures(session, uid, mission)
        reserved = sorted(reserved, key=lambda q: (not targeted_retest_eligible(q, failures, prior), q["id"]))
    if card is not None:
        from app.services.evidence_aggregate import independent_rows
        from app.services.retrieval_policy import delayed_eligible
        prior = await independent_rows(session, uid, installed)
        now = datetime.now(timezone.utc)
        reserved = sorted(reserved, key=lambda q: (not delayed_eligible(q, prior, card.next_review, now), q["id"]))
    for candidate in reserved:
        if candidate["id"] in seen or candidate["id"] in used:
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
                                 **({"repair_mission_id":str(repair_mission_id)} if repair_mission_id is not None else {}),
                                 **({"review_card_id":str(review_card_id)} if review_card_id is not None else {})}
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
    if (row.simulation_states or {}).get("withdrawn"):
        raise HTTPException(409, "Assessment was withdrawn; start a new check")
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
    if (row.simulation_states or {}).get("withdrawn"):
        raise HTTPException(409,"Assessment was withdrawn; start a new check")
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
        "feedback":verdict["feedback"],"mastery_level":result["mastery_after"],"attempt_id":result["event_id"],
        "retention_verified":result.get("retention_verified", False),
        "repair_resolution_verified":result.get("repair_resolution_verified", False),
        "misconception_candidate":result.get("misconception_candidate"),
        "open_repair_id":result.get("repair_id")}
    row.step_results = {"submission":{"operation_id":str(operation_id),"option_id":option_id},"result":outcome}
    row.completed = True
    row.completed_at = datetime.now(timezone.utc)
    await session.flush()
    return {"session_id":str(row.id),"completed":True,"result":outcome, **_repair_context(row)}
