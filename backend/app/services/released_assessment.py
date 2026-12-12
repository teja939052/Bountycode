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
from app.services.concept_assessment_scope import passed_scope, matches_scope, session_scope_valid, valid_scope
from app.data.discriminating_probes import PROBES, ALL_PROBES, MODELS, REPAIR_PROBES, RETENTION_PROBES
from app.services.released_diagnostic_evidence import observation_for_release, summarize, matched_probe
from app.services.discriminating_evidence import State, classify, can_resolve
from app.services.cognitive_evidence import record_exposure, observed_families, family_available
from app.services.cognitive_checks import reservation, priority, check_mapping
from app.services.cognitive_check_runtime import history as check_history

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
    return observed_families([r.simulation_states for r in assessment_rows] + list(practice_states))


async def cognitive_missions(session, uid):
    """Only owned, persisted repair protocols can claim an open mission."""
    rows = (await session.execute(select(LearningSession.lesson_id).where(
        LearningSession.user_id == uid, LearningSession.state == "cognitive_repair_protocol",
        LearningSession.completed.is_(False)
    ))).scalars().all()
    return {x.removeprefix("cognitive-repair:") for x in rows if x.startswith("cognitive-repair:")}


async def _due_retention_items(session, uid, rows, *, skill_id=None, lock=False):
    """Resolve due, previously unexposed retrieval items after verified transfer."""
    skills = (await session.execute(select(Skill.id, Skill.name).where(Skill.is_active.is_(True)))).all()
    by_uuid = {str(sid): name for sid, name in skills}
    cards = (await session.execute(select(ReviewCard).where(
        ReviewCard.user_id == uid, ReviewCard.next_review <= datetime.now(timezone.utc)
    ))).scalars().all()
    due = {by_uuid.get(card.problem_id) for card in cards}
    seen = await _seen(session, uid)
    items = []
    for row in rows:
        context = row.simulation_states or {}
        result = (row.step_results or {}).get("result") or {}
        skill, code = context.get("skill_id"), context.get("misconception_id")
        if (not row.completed or context.get("repair_phase") != "transfer"
                or result.get("repair_resolution_verified") is not True
                or skill not in due or (skill_id is not None and skill != skill_id)):
            continue
        probe = RETENTION_PROBES.get(code)
        if probe is None or probe.id in seen:
            continue
        transfer = await get_grading_question(row.lesson_id.removeprefix(PREFIX),
            session=session, version=row.content_version, lock=lock, allow_reserved=True)
        if transfer is None:
            continue
        source = matched_probe(transfer, skill)
        if source is None or source.purpose != "transfer" or source.id.rsplit(".v1.", 1)[0] != code:
            continue
        q = await get_grading_question(probe.id, session=session, version=probe.version,
                                       lock=lock, allow_reserved=True)
        if q is not None and matched_probe(q, skill) == probe:
            items.append(q)
    return items


async def catalog(session, uid, skill_id=None, *, lesson_id=None):
    scope = await passed_scope(session, uid, lesson_id, skill_id) if lesson_id is not None else None
    if lesson_id is not None and scope is None:
        return []
    rows = await _sessions(session, uid)
    seen = await _seen(session, uid)
    families = await _seen_families(session, uid, rows)
    active = {r.simulation_states.get("skill_id"): r for r in rows if not r.completed}
    repairing = {skill for skill, row in active.items() if row.simulation_states.get("repair_phase")}
    installed = set((await session.execute(select(Skill.name).where(Skill.is_active.is_(True)))).scalars().all())
    groups = {}
    items = await reserved_assessment_items(session, skill_id)
    history = await check_history(session, uid) if any("cognitive_check" in q for q in items) else []
    now = datetime.now(timezone.utc)

    def add(skill, rank):
        entry = groups.setdefault(skill, {"skill_id": skill, "available": 0, "_rank": 4, "next_kind": "ordinary"})
        entry["available"] += 1
        if rank < entry["_rank"]:
            entry["_rank"] = rank
            entry["next_kind"] = ("retention", "transfer", "acquisition", "ordinary")[rank]

    for q in items:
        skill = q["skill_id"]
        if not matches_scope(q, scope) or not _diagnostic_candidate(q) or skill in repairing or skill not in installed or not is_canonical(skill):
            continue
        current = active.get(skill)
        if current is not None:
            if current.lesson_id != PREFIX + q["id"] or current.content_version != q["version"] or not session_scope_valid(current, q):
                continue
            if "cognitive_check" in q and (current.simulation_states.get("cognitive_check_basis") or {}).get("mapping") != check_mapping(q):
                continue
        elif q["id"] in seen or not family_available(q, families) or (
                "cognitive_check" in q and reservation(q, history, families, now) is None):
            continue
        add(skill, priority(q))
    for q in (await _due_retention_items(session, uid, rows, skill_id=skill_id) if scope is None else []):
        skill = q["skill_id"]
        if skill not in installed or skill in active or not family_available(q, families):
            continue
        add(skill, 0)
    for row in rows:
        if scope is not None or row.completed or not row.simulation_states.get("retention_review"):
            continue
        skill = row.simulation_states.get("skill_id")
        if skill not in installed or (skill_id is not None and skill != skill_id):
            continue
        q = await get_grading_question(row.lesson_id.removeprefix(PREFIX), session=session,
                                       version=row.content_version, allow_reserved=True)
        if q is not None and matched_probe(q, skill) is not None:
            add(skill, 0)
    for entry in groups.values():
        entry.pop("_rank")
    return sorted(groups.values(), key=lambda x:x["skill_id"])


def _diagnostic_candidate(q):
    probe = ALL_PROBES.get(q['id'])
    # Transfer candidates cannot be allocated as ordinary diagnostics.
    # A separate repair-owned release and verification workflow is required.
    return probe is None or probe.purpose == 'diagnostic'


def _valid(q, skill):
    return bool(q and q.get("assessment_only") is True and q.get("format") == "single" and q.get("skill_id") == skill
        and ("cognitive_check" not in q or check_mapping(q) is not None))

def _repair_context(row):
    if row.simulation_states.get("retention_review"):
        return {"retention_review": True}
    mission_id = row.simulation_states.get("repair_mission_id")
    if not mission_id:
        return {}
    return {"repair_mission_id": mission_id,
            "repair_phase": row.simulation_states.get("repair_phase"),
            "repair_resolution_verified": (row.step_results or {}).get("result", {}).get("repair_resolution_verified") is True}


def _check_context(row):
    basis = (row.simulation_states or {}).get("cognitive_check_basis")
    kind = (basis or {}).get("mapping", {}).get("kind")
    scope = (row.simulation_states or {}).get("lesson_scope")
    if valid_scope(scope):
        return {"concept_lesson_id": scope["slug"], "concept_lesson_version": scope["version"]}
    return {"check_kind":kind} if kind in {"acquisition","transfer","retention"} else {}


def _view(row, q):
    return {"session_id":str(row.id), "question":{
        "id":q["id"],"version":q["version"],"encounter_id":row.simulation_states["encounter_id"],
        "prompt":q["question"],"format":"single",
        "options":[{"id":str(i),"text":v} for i,v in enumerate(q["options"])]},
        "completed":row.completed,"result":(row.step_results or {}).get("result"),
        **({"repair_instruction": MODELS[row.simulation_states["misconception_id"]].explanation + " " + MODELS[row.simulation_states["misconception_id"]].repair} if row.simulation_states.get("repair_phase") == "guided" else {}),
        **_repair_context(row), **_check_context(row)}

async def _confirmed_diagnoses(session, uid, skill, rows, *, lock=True):
    """Recheck the exact released content and server-owned accepted answers."""
    observations = []
    for row in rows:
        if not row.completed or row.simulation_states.get("skill_id") != skill:
            continue
        result = row.step_results or {}
        if result.get("diagnostic_evidence_accepted") is not True:
            continue
        qid = row.lesson_id.removeprefix(PREFIX)
        if qid not in PROBES:
            continue
        q = await get_grading_question(qid, session=session, version=row.content_version,
                                       lock=lock, allow_reserved=True)
        if q is None:
            continue
        obs = observation_for_release(q, result.get("submission", {}).get("option_id"), uid, skill)
        if obs is not None and obs.purpose == "diagnostic":
            observations.append(obs)
    return {code: [o for o in observations if o.misconception_id == code]
            for code in sorted({o.misconception_id for o in observations})
            if classify(str(uid), skill, code, observations) == State.CONFIRMED}


async def _repair_target(session, uid, skill, rows, mission_id, *, lock=True):
    confirmed = await _confirmed_diagnoses(session, uid, skill, rows, lock=lock)
    for code in confirmed:
        scoped = [r for r in rows if r.simulation_states.get("repair_mission_id") == str(mission_id)
                  and r.simulation_states.get("misconception_id") == code]
        transfers = [r for r in scoped if r.simulation_states.get("repair_phase") == "transfer" and r.completed]
        if transfers:
            continue  # Never repeat an exposed independent transfer.
        guided = next((r for r in scoped if r.simulation_states.get("repair_phase") == "guided"), None)
        if guided and guided.completed and (guided.step_results or {}).get("result", {}).get("correct") is True:
            probe = next(p for p in MODELS[code].probes if p.purpose == "transfer")
            return code, "transfer", probe, guided
        return code, "guided", REPAIR_PROBES[code], guided
    return None


async def targeted_repair_catalog(session, uid):
    """Read-only inventory of actionable, reviewed repair phases for the planner."""
    rows = await _sessions(session, uid)
    seen = await _seen(session, uid)
    missions = (await session.execute(select(RepairMission, Skill.name).join(
        Skill, Skill.id == RepairMission.skill_id).where(
        RepairMission.user_id == uid, RepairMission.status.in_(["open", "in_progress"]),
        Skill.is_active.is_(True)))).all()
    items = []
    cognitive_owned = await cognitive_missions(session, uid)
    families = await _seen_families(session, uid, rows)
    for mission, skill in missions:
        if str(mission.id) in cognitive_owned:
            continue
        target = await _repair_target(session, uid, skill, rows, mission.id, lock=False)
        if target is None:
            continue
        code, phase, probe, guided = target
        active = next((r for r in rows if not r.completed and
                       r.simulation_states.get("skill_id") == skill), None)
        if active is not None and (active.simulation_states.get("repair_mission_id") != str(mission.id)
                                  or active.lesson_id != PREFIX + probe.id):
            continue
        if probe.id in seen and not (active is not None or (phase == "guided" and guided is not None)):
            continue
        q = await get_grading_question(probe.id, session=session, version=probe.version, allow_reserved=True)
        if q is None or matched_probe(q, skill) != probe:
            continue
        if active is None and not (phase == "guided" and guided is not None) and not family_available(q, families):
            continue
        items.append({"mission_id": str(mission.id), "skill_id": skill, "phase": phase,
                      "version": q["version"], "estimated_minutes": q["estimated_minutes"],
                      "misconception_id": code})
    return items


async def _repair_is_verified(session, uid, row, q, option_id):
    context = row.simulation_states
    skill, code = context.get("skill_id"), context.get("misconception_id")
    if context.get("repair_phase") != "transfer":
        return False
    mission = (await session.execute(select(RepairMission).join(Skill, Skill.id == RepairMission.skill_id).where(
        RepairMission.id == UUID(context["repair_mission_id"]), RepairMission.user_id == uid,
        Skill.name == skill, RepairMission.status.in_(["open", "in_progress"])
    ).with_for_update())).scalar_one_or_none()
    if mission is None:
        return False
    rows = await _sessions(session, uid)
    confirmed = await _confirmed_diagnoses(session, uid, skill, rows)
    if code not in confirmed:
        return False
    guided = next((r for r in rows if str(r.id) == context.get("guided_session_id")
                   and r.completed and r.simulation_states.get("repair_phase") == "guided"
                   and r.simulation_states.get("misconception_id") == code
                   and r.simulation_states.get("repair_mission_id") == context.get("repair_mission_id")
                   and (r.step_results or {}).get("result", {}).get("correct") is True), None)
    if guided is None:
        return False
    guided_q = await get_grading_question(guided.lesson_id.removeprefix(PREFIX), session=session,
                                          version=guided.content_version, lock=True, allow_reserved=True)
    if guided_q is None or matched_probe(guided_q, skill) != REPAIR_PROBES[code]:
        return False
    # The allocated encounter must be the only recorded exposure to this transfer.
    prior_encounters = (await session.execute(select(QuestionEncounter.id).where(
        QuestionEncounter.user_id == uid, QuestionEncounter.question_id == q["id"],
        QuestionEncounter.id != UUID(context["encounter_id"])
    ))).scalars().all()
    prior_practice = (await session.execute(select(LearningSession.id).where(
        LearningSession.user_id == uid, LearningSession.lesson_id == "released-practice:" + q["id"]
    ))).scalars().all()
    obs = observation_for_release(q, option_id, uid, skill)
    if obs is None or prior_encounters or prior_practice:
        return False
    return can_resolve(str(uid), skill, code, State.CONFIRMED,
                       {o.question_id for o in confirmed[code]}, set(), obs, repair_completed=True)


async def start(session, uid, skill, *, repair_mission_id=None, lesson_id=None):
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
        if str(repair_mission_id) in await cognitive_missions(session, uid):
            raise HTTPException(409, "Resume the existing guided repair from its mission")
    scope = None
    if lesson_id is not None:
        if repair_mission_id is not None:
            raise HTTPException(422, "Concept checks and repair follow-ups are separate")
        scope = await passed_scope(session, uid, lesson_id, skill)
        if scope is None:
            raise HTTPException(409, "Complete the current released lesson check first")
    rows = await _sessions(session, uid)
    for row in rows:
        if row.completed or row.simulation_states.get("skill_id") != skill:
            continue
        if row.simulation_states.get("lesson_scope") != scope:
            raise HTTPException(409, "Finish the active assessment for this skill before starting a different check")
        if repair_mission_id is None and row.simulation_states.get("repair_phase"):
            raise HTTPException(409, "Resume the targeted repair from its mission")
        if repair_mission_id is not None and row.simulation_states.get("repair_mission_id") != str(repair_mission_id):
            raise HTTPException(409, "Finish the active independent check before starting a repair follow-up")
        q = await get_grading_question(row.lesson_id.removeprefix(PREFIX), session=session, version=row.content_version, lock=True, allow_reserved=True, allow_cognitive_check=True)
        if _valid(q, skill) and session_scope_valid(row, q):
            if row.simulation_states.get("repair_phase") and matched_probe(q, skill) is None:
                raise HTTPException(409, "Targeted repair release changed")
            if "cognitive_check" in q and (row.simulation_states.get("cognitive_check_basis") or {}).get("mapping") != check_mapping(q):
                raise HTTPException(409, "Context check reservation changed")
            row.simulation_states = record_exposure(row.simulation_states, q)
            await session.flush()
            return _view(row,q)
        raise HTTPException(409, "Active assessment release changed; operator reconciliation required")
    target = await _repair_target(session, uid, skill, rows, repair_mission_id) if repair_mission_id is not None else None
    if target:
        code, phase, probe, guided = target
        q = await get_grading_question(probe.id, session=session, version=probe.version, lock=True, allow_reserved=True)
        if q is None or matched_probe(q, skill) != probe:
            raise HTTPException(409, "Targeted repair content is awaiting release review")
        if phase == "guided" and guided is not None:
            # Formative retry only: never replay an independent transfer or award mastery.
            guided.completed = False
            guided.completed_at = None
            guided.step_results = {}
            await session.flush()
            return _view(guided, q)
        if not family_available(q, await _seen_families(session, uid, rows)) or probe.id in await _seen(session, uid) or any(r.lesson_id == PREFIX+probe.id for r in rows):
            raise HTTPException(409, "No unseen targeted repair item remains")
        row = LearningSession(user_id=uid, lesson_id=PREFIX+q["id"], content_version=q["version"],
            state=STATE, current_step_index=0, step_results={}, submissions=[], hints_used={},
            simulation_states={}, max_retries_per_step=1, completed=False)
        session.add(row)
        await session.flush()
        encounter = QuestionEncounter(user_id=uid, assessment_session_id=row.id, question_id=q["id"])
        session.add(encounter)
        await session.flush()
        row.simulation_states = {"skill_id":skill, "encounter_id":str(encounter.id),
            "repair_mission_id":str(repair_mission_id), "misconception_id":code, "repair_phase":phase,
            **({"guided_session_id":str(guided.id)} if phase == "transfer" else {})}
        row.simulation_states = record_exposure(row.simulation_states, q)
        await session.flush()
        return _view(row,q)
    seen = await _seen(session,uid)
    families = await _seen_families(session, uid, rows)
    retention = await _due_retention_items(session, uid, rows, skill_id=skill, lock=True) if repair_mission_id is None and scope is None else []
    retention_ids = {q["id"] for q in retention}
    reserved = retention + [q for q in await reserved_assessment_items(session, skill) if q["id"] not in retention_ids]
    used = {r.lesson_id.removeprefix(PREFIX) for r in rows}
    history = await check_history(session, uid, installed) if any("cognitive_check" in q for q in reserved) else []
    for candidate in sorted(reserved, key=lambda q:(-1 if q["id"] in retention_ids else priority(q), q["id"])):
        if not matches_scope(candidate, scope) or (not _diagnostic_candidate(candidate) and candidate["id"] not in retention_ids) or candidate["id"] in seen or candidate["id"] in used or not family_available(candidate, families):
            continue
        q = await get_grading_question(candidate["id"], session=session, version=candidate["version"], lock=True, allow_reserved=True, allow_cognitive_check=True)
        if not _valid(q,skill) or not matches_scope(q, scope) or not family_available(q, families):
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
                                 **({"repair_mission_id":str(repair_mission_id)} if repair_mission_id is not None else {}),
                                 **({"retention_review":True} if q["id"] in retention_ids else {})}
        if scope is not None:
            row.simulation_states = {**row.simulation_states, "lesson_scope":scope}
        if basis is not None:
            row.simulation_states = {**row.simulation_states, "cognitive_check_basis":basis}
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
    q = await get_grading_question(row.lesson_id.removeprefix(PREFIX), session=session,version=row.content_version,allow_reserved=True,allow_cognitive_check=True)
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
    phase = row.simulation_states.get("repair_phase")
    if phase == "guided":
        if (row.step_results or {}).get("submission"):
            raise HTTPException(409, "Guided repair already answered")
        probe = matched_probe(q, row.simulation_states["skill_id"])
        if probe is None or probe != REPAIR_PROBES.get(row.simulation_states.get("misconception_id")):
            raise HTTPException(409, "Guided repair release changed")
        outcome = {**verdict, "mastery_level": None, "attempt_id": None, "formative_only": True,
                   "repair_resolution_verified": False}
        row.step_results = {"submission":{"operation_id":str(operation_id),"option_id":option_id},"result":outcome}
        row.completed = True
        row.completed_at = datetime.now(timezone.utc)
        await session.flush()
        return {"session_id":str(row.id),"completed":True,"result":outcome, **_repair_context(row), **_check_context(row)}
    if phase == "transfer":
        probe = matched_probe(q, row.simulation_states["skill_id"])
        if probe is None or probe.purpose != "transfer" or probe.id.rsplit(".v1.",1)[0] != row.simulation_states.get("misconception_id"):
            raise HTTPException(409, "Transfer release changed")
    if row.simulation_states.get("retention_review"):
        probe = matched_probe(q, row.simulation_states["skill_id"])
        if probe is None or probe.purpose != "retention":
            raise HTTPException(409, "Retention release changed")
    result = await PostgresLearningService(session).record_activity(
        user_id=uid,activity_type="assessment",score=10 if verdict["correct"] else 0,
        activity_data={"skill_id":q["skill_id"],"question_id":q["id"],
            "content_version":version,"grading_version":"reserved-mcq-v1",
            "server_graded":True,"submitted_answer":option_id,"source":"released_assessment",
            "idempotency_key":"assessment:"+str(row.id),"hints_used":0,"attempt_number":1},
        award_reward=verdict["correct"] and q["id"] not in ALL_PROBES,assessment_session_id=row.id,encounter_id=UUID(row.simulation_states["encounter_id"]))
    if not result.get("bkt_updated"):
        raise HTTPException(409,"Independent evidence was not accepted")
    outcome = {"status":"accepted","correct":verdict["correct"],"can_retry":False,
        "feedback":verdict["feedback"],"mastery_level":result["mastery_after"],"attempt_id":result["event_id"],
        "xp_awarded":int(result.get("xp_awarded",0) or 0),
        "new_repair_mission_id":result.get("repair_id") if not verdict["correct"] else None}
    if result.get("reward_receipt") is not None:
        outcome["reward_receipt"] = result["reward_receipt"]
    if "cognitive_check" in q:
        outcome["check_kind"] = q["cognitive_check"]["kind"]
        outcome["context_check_verified"] = True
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
    if row.simulation_states.get("retention_review") and observation is not None:
        outcome["diagnostic"] = {"misconception_id": observation.misconception_id,
            "state": "retained" if verdict["correct"] else "retention_gap",
            "next_action": "schedule_retention" if verdict["correct"] else "additional_repair"}
    if phase == "transfer":
        verified = await _repair_is_verified(session, uid, row, q, option_id)
        outcome["repair_resolution_verified"] = verified
        outcome["diagnostic"] = {"misconception_id": row.simulation_states["misconception_id"],
                                 "state": "resolved" if verified else "retest_required",
                                 "next_action": "schedule_retention" if verified else "additional_repair"}
    row.simulation_states = record_exposure(row.simulation_states, q)
    row.step_results = {"submission":{"operation_id":str(operation_id),"option_id":option_id},"result":outcome,
                        "diagnostic_evidence_accepted": observation is not None and observation.purpose == "diagnostic"}
    row.completed = True
    row.completed_at = datetime.now(timezone.utc)
    await session.flush()
    return {"session_id":str(row.id),"completed":True,"result":outcome, **_repair_context(row), **_check_context(row)}
