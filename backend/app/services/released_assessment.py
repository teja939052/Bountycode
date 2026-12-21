"""Independent single-question concept checks using the existing session table.

No client-selected question, grading key, hint, score or transfer flag.
Reserved releases are reviewed separately from formative practice.
"""
from datetime import datetime, timezone
from uuid import UUID
from fastapi import HTTPException
from sqlalchemy import select
from app.models.identity import User
from app.models.learning import LearningSession, QuestionEncounter, Skill, RepairMission, LearningAttempt
from app.services.question_store import reserved_assessment_items, get_grading_question
from app.services.released_practice import choice_verdict
from app.services.postgres_learning import PostgresLearningService
from app.services.skill_taxonomy import is_canonical
from app.services.cognitive_evidence import record_exposure, observed_families, family_available, observed_choice_identities, exact_choice_available
from app.services.cognitive_checks import reservation, priority, check_mapping
from app.services.question_identity import unique_assessment_choices
from app.services.cognitive_check_runtime import history as check_history
from app.services.concept_assessment_scope import passed_scope, matches_scope, session_scope_valid, valid_scope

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

async def _seen_families(session, uid, assessment_rows):
    practice_states = (await session.execute(select(LearningSession.simulation_states).where(
        LearningSession.user_id == uid, LearningSession.state != STATE
    ))).scalars().all()
    states = [r.simulation_states for r in assessment_rows] + list(practice_states)
    return observed_families(states), observed_choice_identities(states)


async def catalog(session, uid, skill_id=None, *, lesson_id=None):
    scope = await passed_scope(session, uid, lesson_id, skill_id) if lesson_id is not None and skill_id else None
    if lesson_id is not None and scope is None:
        return []
    items = await reserved_assessment_items(session, skill_id)
    if not items:
        return []
    rows = await _sessions(session, uid)
    seen = await _seen(session, uid)
    used = {r.lesson_id.removeprefix(PREFIX) for r in rows}
    families, exact_choices = await _seen_families(session, uid, rows)
    active = {r.simulation_states.get("skill_id"): r
              for r in rows if not r.completed}
    installed = set((await session.execute(select(Skill.name).where(Skill.is_active.is_(True)))).scalars().all())
    groups = {}
    history = await check_history(session, uid) if any("cognitive_check" in q for q in items) else []
    now = datetime.now(timezone.utc)
    eligible = []
    for q in items:
        skill = q["skill_id"]
        if skill not in installed or not is_canonical(skill) or not _valid(q, skill) or not matches_scope(q, scope):
            continue
        current = active.get(skill)
        if current is not None:
            # An owned repair follow-up is resumed from its mission, not the ordinary catalog.
            if (current.simulation_states or {}).get("repair_mission_id") or (current.simulation_states or {}).get("lesson_scope") != scope:
                continue
            if current.lesson_id != PREFIX+q["id"] or current.content_version != q["version"]:
                continue
            if "cognitive_check" in q and (current.simulation_states.get("cognitive_check_basis") or {}).get("mapping") != check_mapping(q):
                continue
        elif q["id"] in seen or q["id"] in used or not family_available(q, families) or not exact_choice_available(q, exact_choices) or (
                "cognitive_check" in q and reservation(q, history, families, now) is None):
            continue
        eligible.append(q)
    # Existing sessions must remain resumable. Fresh pools count one literal choice,
    # not every source alias, respecting the same priority as start().
    active_items = [q for q in eligible if q["skill_id"] in active]
    fresh = sorted((q for q in eligible if q["skill_id"] not in active),
                   key=lambda q: (priority(q), q["id"]))
    for q in [*active_items, *unique_assessment_choices(fresh)]:
        skill = q["skill_id"]
        rank = priority(q)
        entry = groups.setdefault(skill, {"skill_id":skill,"available":0,"next_kind":"ordinary","_rank":4})
        entry["available"] += 1
        if rank < entry["_rank"]:
            entry["_rank"] = rank
            entry["next_kind"] = ("retention","transfer","acquisition","ordinary")[rank]
    for entry in groups.values():
        entry.pop("_rank")
    return sorted(groups.values(), key=lambda x:x["skill_id"])

async def completed_concept_checks(session, uid, scopes):
    """Project accepted first-attempt outcomes for current, exact lesson scopes.

    An exhausted question catalogue does not erase already demonstrated
    understanding. Neither a formative pass nor an unverified session is
    independent evidence. No new score, diagnosis, or reward is computed.
    """
    if not scopes:
        return {}
    rows = (await session.execute(
        select(LearningSession, LearningAttempt, Skill.name)
        .join(LearningAttempt, LearningAttempt.assessment_session_id == LearningSession.id)
        .join(Skill, Skill.id == LearningAttempt.skill_id)
        .where(LearningSession.user_id == uid, LearningAttempt.user_id == uid,
               LearningSession.state == STATE, LearningSession.completed.is_(True),
               LearningSession.lesson_id.startswith(PREFIX),
               LearningAttempt.activity_type == "assessment",
               LearningAttempt.evidence_type == "independent",
               LearningAttempt.attempt_number == 1,
               LearningAttempt.encounter_id.is_not(None),
               Skill.is_active.is_(True),
               LearningSession.simulation_states["lesson_scope"]["slug"].astext.in_(list(scopes)))
    )).all()
    completed = {}
    for row, attempt, skill in rows:
        states = row.simulation_states or {}
        scope = states.get("lesson_scope")
        if not valid_scope(scope):
            continue
        slug = scope.get("slug")
        if not isinstance(slug, str) or scopes.get(slug) != scope or scope.get("skill_id") != skill:
            continue
        result = (row.step_results or {}).get("result") or {}
        metadata = attempt.attempt_metadata or {}
        if (result.get("status") != "accepted" or result.get("attempt_id") != str(attempt.id)
                or type(result.get("correct")) is not bool or result["correct"] != attempt.passed
                or not attempt.encounter_id or states.get("encounter_id") != str(attempt.encounter_id)
                or attempt.question_id != row.lesson_id.removeprefix(PREFIX)
                or metadata.get("content_version") != row.content_version
                or metadata.get("source") != "released_assessment"
                or metadata.get("server_graded") is not True
                or metadata.get("trust_status") != "TRUSTED"):
            continue
        if result["correct"]:
            completed[slug] = "passed"
        elif slug not in completed:
            completed[slug] = "attempted"
    return completed


def _valid(q, skill):
    return bool(q and q.get("assessment_only") is True and q.get("format") == "single" and q.get("skill_id") == skill
        and ("cognitive_check" not in q or check_mapping(q) is not None))

def _repair_context(row):
    mission_id = row.simulation_states.get("repair_mission_id")
    return {"repair_mission_id": mission_id, "repair_resolution_verified": False} if mission_id else {}


def _check_context(row):
    basis = (row.simulation_states or {}).get("cognitive_check_basis")
    kind = (basis or {}).get("mapping", {}).get("kind")
    result = {"check_kind":kind} if kind in {"acquisition","transfer","retention"} else {}
    scope = (row.simulation_states or {}).get("lesson_scope")
    if isinstance(scope, dict) and isinstance(scope.get("slug"), str) and isinstance(scope.get("version"), str):
        result.update(concept_lesson_id=scope["slug"], concept_lesson_version=scope["version"])
    return result


def _view(row, q):
    return {"session_id":str(row.id), "question":{
        "id":q["id"],"version":q["version"],"encounter_id":row.simulation_states["encounter_id"],
        "prompt":q["question"],"format":"single",
        "options":[{"id":str(i),"text":v} for i,v in enumerate(q["options"])]},
        "completed":row.completed,"result":(row.step_results or {}).get("result"),
        **_repair_context(row), **_check_context(row)}

async def start(session, uid, skill, *, repair_mission_id=None, lesson_id=None):
    if not is_canonical(skill):
        raise HTTPException(422, "Unknown skill")
    await _lock_user(session, uid)
    if repair_mission_id is not None and lesson_id is not None:
        raise HTTPException(422, "Choose a lesson check or a repair follow-up")
    scope = await passed_scope(session, uid, lesson_id, skill) if lesson_id is not None else None
    if lesson_id is not None and scope is None:
        raise HTTPException(409, "Complete the current released lesson check first")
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
        active_mission = (row.simulation_states or {}).get("repair_mission_id")
        requested_mission = str(repair_mission_id) if repair_mission_id is not None else None
        if active_mission != requested_mission or (row.simulation_states or {}).get("lesson_scope") != scope:
            raise HTTPException(409, "Resume the active check from its original learning or repair route")
        q = await get_grading_question(row.lesson_id.removeprefix(PREFIX), session=session, version=row.content_version, lock=True, allow_reserved=True, allow_cognitive_check=True)
        if _valid(q, skill) and session_scope_valid(row, q):
            row.simulation_states = record_exposure(row.simulation_states, q)
            await session.flush()
            return _view(row,q)
        raise HTTPException(409, "Active assessment release changed; operator reconciliation required")
    seen = await _seen(session,uid)
    families, exact_choices = await _seen_families(session, uid, rows)
    reserved = await reserved_assessment_items(session, skill)
    history = await check_history(session, uid, installed) if any("cognitive_check" in q for q in reserved) else []
    used = {r.lesson_id.removeprefix(PREFIX) for r in rows}
    now = datetime.now(timezone.utc)
    eligible = sorted((q for q in reserved if _valid(q, skill) and matches_scope(q, scope)
        and q["id"] not in seen and q["id"] not in used and family_available(q, families)
        and exact_choice_available(q, exact_choices)
        and ("cognitive_check" not in q or (repair_mission_id is None
             and reservation(q, history, families, now) is not None))),
        key=lambda q: (priority(q), q["id"]))
    for candidate in unique_assessment_choices(eligible):
        q = await get_grading_question(candidate["id"], session=session, version=candidate["version"], lock=True, allow_reserved=True, allow_cognitive_check=True)
        if not _valid(q,skill) or not family_available(q, families) or not exact_choice_available(q, exact_choices) or not matches_scope(q, scope):
            continue
        basis = None
        if "cognitive_check" in q:
            if repair_mission_id is not None:
                continue
            basis = reservation(q, history, families, datetime.now(timezone.utc))
            if basis is None:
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
        if scope is not None:
            row.simulation_states = {**row.simulation_states, "lesson_scope": scope}
        if basis is not None:
            row.simulation_states = {**row.simulation_states,"cognitive_check_basis":basis}
        row.simulation_states = record_exposure(row.simulation_states, q)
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
        return {"session_id":str(row.id),"completed":True,"result":row.step_results["result"], **_repair_context(row), **_check_context(row)}
    q = await get_grading_question(row.lesson_id.removeprefix(PREFIX), session=session,version=row.content_version,allow_reserved=True, allow_cognitive_check=True)
    if not _valid(q,row.simulation_states["skill_id"]) or not session_scope_valid(row, q):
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
        return {"session_id":str(row.id),"completed":True,"result":row.step_results["result"], **_repair_context(row), **_check_context(row)}
    q = await get_grading_question(row.lesson_id.removeprefix(PREFIX), session=session,version=version,lock=True, allow_reserved=True, allow_cognitive_check=True)
    if not _valid(q,row.simulation_states["skill_id"]) or not session_scope_valid(row, q):
        raise HTTPException(409,"Assessment release no longer available")
    verdict = choice_verdict(q,option_id)
    result = await PostgresLearningService(session).record_activity(
        user_id=uid,activity_type="assessment",score=10 if verdict["correct"] else 0,
        activity_data={"skill_id":q["skill_id"],"question_id":q["id"],
            "content_version":version,"grading_version":"reserved-mcq-v1",
            "server_graded":True,"submitted_answer":option_id,"source":"released_assessment",
            "idempotency_key":"assessment:"+str(row.id),"hints_used":0,"attempt_number":1},
        award_reward=verdict["correct"],assessment_session_id=row.id,encounter_id=UUID(row.simulation_states["encounter_id"]))
    if not result.get("bkt_updated"):
        raise HTTPException(409,"Independent evidence was not accepted")
    outcome = {"status":"accepted","correct":verdict["correct"],"can_retry":False,
        "feedback":verdict["feedback"],"mastery_level":result["mastery_after"],"attempt_id":result["event_id"],"xp_awarded":int(result.get("xp_awarded",0) or 0),
        "new_repair_mission_id":result.get("repair_id") if not verdict["correct"] else None}
    if "cognitive_check" in q:
        outcome["check_kind"] = q["cognitive_check"]["kind"]
        outcome["context_check_verified"] = True
    row.simulation_states = record_exposure(row.simulation_states, q)
    row.step_results = {"submission":{"operation_id":str(operation_id),"option_id":option_id},"result":outcome}
    row.completed = True
    row.completed_at = datetime.now(timezone.utc)
    await session.flush()
    return {"session_id":str(row.id),"completed":True,"result":outcome, **_repair_context(row), **_check_context(row)}
