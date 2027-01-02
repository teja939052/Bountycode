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
from app.services.question_release import release_identity
from app.services.released_practice import choice_verdict
from app.services.postgres_learning import PostgresLearningService
from app.services.skill_taxonomy import is_canonical
from app.services.cognitive_evidence import record_exposure, observed_exposure_keys, exposure_keys, family_available, mapping_snapshot
from app.services.cognitive_checks import reservation, priority, check_mapping
from app.services.cognitive_check_runtime import history as check_history
from app.services.study_horizon import selected_languages

PREFIX = "released-assessment:"
STATE = "independent_assessment"
GRADING_VERSION = "reserved-mcq-v1"

async def _languages(session, uid):
    user = await session.get(User, uid)
    preferences = ((user.onboarding or {}).get("preparation_preferences_v1") or {}) if user else {}
    return selected_languages(preferences)

def _language_matches(question, languages):
    language = question.get("language")
    return language is None or language in languages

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
    return observed_exposure_keys([r.simulation_states for r in assessment_rows] + list(practice_states))


def reservation_binding(q):
    """Pin a resolved private release, not just a client-supplied version."""
    identity = release_identity(q)
    if not identity or q.get("assessment_only") is not True or q.get("format") != "single":
        return None
    mapping = mapping_snapshot(q)
    if "cognitive_mapping" in q and mapping is None:
        return None  # Malformed claimed family metadata must not become ordinary.
    return {**identity, "grading_version": GRADING_VERSION, "family_mapping": mapping}


def reservation_matches(row, q):
    state = row.simulation_states or {}
    expected = reservation_binding(q)
    return bool(expected and state.get("assessment_release_binding") == expected
                and state.get("skill_id") == expected["skill_id"]
                and row.content_version == expected["version"]
                and row.lesson_id == PREFIX + expected["question_id"]
                and state.get("cognitive_mapping") == expected["family_mapping"]
                and ("cognitive_check" not in q or
                     (state.get("cognitive_check_basis") or {}).get("mapping") == check_mapping(q))
                and (not state.get("repair_mission_id") or expected["family_mapping"] is not None))


async def family_conflict(session, uid, row, q):
    if not exposure_keys(q):
        return False
    states = (await session.execute(select(LearningSession.simulation_states).where(
        LearningSession.user_id == uid, LearningSession.id != row.id
    ))).scalars().all()
    return not family_available(q, observed_exposure_keys(states))


def verified_submission(row, q, *, encounter_id, option_id, score, grading_version):
    """Recheck the official result at the canonical evidence writer boundary."""
    if (not reservation_matches(row, q) or row.completed is not False
            or row.state != STATE or str(encounter_id) != (row.simulation_states or {}).get("encounter_id")
            or grading_version != GRADING_VERSION or (row.hints_used or {}).get("count", 0) != 0):
        return None
    try:
        verdict = choice_verdict(q, option_id)
    except HTTPException:
        return None
    if score != (10 if verdict["correct"] else 0):
        return None
    return reservation_binding(q)


async def catalog(session, uid, skill_id=None):
    rows = await _sessions(session, uid)
    families = await _seen_families(session, uid, rows)
    items = await reserved_assessment_items(session, skill_id, seen_families=families)
    active = {r.simulation_states.get("skill_id"): r
              for r in rows if not r.completed and (skill_id is None or r.simulation_states.get("skill_id") == skill_id)}
    item_ids = {q.get("id") for q in items}
    for current in active.values():
        question_id = current.lesson_id.removeprefix(PREFIX)
        if question_id in item_ids:
            continue
        q = await get_grading_question(question_id, session=session, version=current.content_version,
                                       allow_reserved=True, allow_cognitive_check=True)
        if q is not None:
            items.append(q)
            item_ids.add(q.get("id"))
    if not items:
        return []
    languages = await _languages(session, uid)
    seen = await _seen(session, uid)
    installed = set((await session.execute(select(Skill.name).where(Skill.is_active.is_(True)))).scalars().all())
    groups = {}
    eligible_families = {}
    history = await check_history(session, uid) if any("cognitive_check" in q for q in items) else []
    now = datetime.now(timezone.utc)
    for q in items:
        skill = q["skill_id"]
        if skill not in installed or not is_canonical(skill) or not _valid(q, skill):
            continue
        current = active.get(skill)
        if current is not None:
            if not reservation_matches(current, q) or await family_conflict(session, uid, current, q):
                continue
            if "cognitive_check" in q and (current.simulation_states.get("cognitive_check_basis") or {}).get("mapping") != check_mapping(q):
                continue
        elif not _language_matches(q, languages):
            continue
        elif q["id"] in seen or not family_available(q, families) or (
                "cognitive_check" in q and reservation(q, history, families, now) is None):
            continue
        # Count a reviewed family once, even if multiple reserved variants exist.
        # Familyless ordinary legacy checks are not fresh-family certifications.
        mapping = mapping_snapshot(q)
        family_key = ("family", mapping["family"]) if mapping else ("legacy_item", q["id"])
        group_keys = eligible_families.setdefault(skill, set())
        new_family = family_key not in group_keys
        group_keys.add(family_key)
        rank = priority(q)
        entry = groups.setdefault(skill, {"skill_id":skill,"available":0,"next_kind":"ordinary","_rank":4})
        if current is not None:
            entry["active_session_id"] = str(current.id)
        if new_family:
            entry["available"] += 1
            if mapping is None:
                entry["unmapped_family_count"] = entry.get("unmapped_family_count", 0) + 1
        if rank < entry["_rank"]:
            entry["_rank"] = rank
            entry["next_kind"] = ("retention","transfer","acquisition","ordinary")[rank]
    for entry in groups.values():
        entry.pop("_rank")
    return sorted(groups.values(), key=lambda x:x["skill_id"])

def _valid(q, skill):
    return bool(q and q.get("assessment_only") is True and q.get("format") == "single" and q.get("skill_id") == skill
        and reservation_binding(q) is not None
        and ("cognitive_check" not in q or check_mapping(q) is not None))

def _repair_context(row):
    mission_id = row.simulation_states.get("repair_mission_id")
    return {"repair_mission_id": mission_id, "repair_resolution_verified": False} if mission_id else {}


def _check_context(row):
    basis = (row.simulation_states or {}).get("cognitive_check_basis")
    kind = (basis or {}).get("mapping", {}).get("kind")
    return {"check_kind":kind} if kind in {"acquisition","transfer","retention"} else {}


def _view(row, q):
    return {"session_id":str(row.id), "question":{
        "id":q["id"],"version":q["version"],"encounter_id":row.simulation_states["encounter_id"],
        "prompt":q["question"],"format":"single",
        "options":[{"id":str(i),"text":v} for i,v in enumerate(q["options"])]},
        "completed":row.completed,"result":(row.step_results or {}).get("result"),
        **_repair_context(row), **_check_context(row)}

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
        q = await get_grading_question(row.lesson_id.removeprefix(PREFIX), session=session, version=row.content_version, lock=True, allow_reserved=True, allow_cognitive_check=True)
        if _valid(q, skill) and reservation_matches(row, q) and not await family_conflict(session, uid, row, q):
            row.simulation_states = record_exposure(row.simulation_states, q)
            await session.flush()
            return _view(row,q)
        raise HTTPException(409, "Active assessment release changed; operator reconciliation required")
    seen = await _seen(session,uid)
    families = await _seen_families(session, uid, rows)
    reserved = await reserved_assessment_items(session, skill, seen_families=families)
    languages = await _languages(session, uid)
    history = await check_history(session, uid, installed) if any("cognitive_check" in q for q in reserved) else []
    used = {r.lesson_id.removeprefix(PREFIX) for r in rows}
    for candidate in sorted(reserved,key=lambda q:(priority(q),q["id"])):
        if not _language_matches(candidate, languages) or candidate["id"] in seen or candidate["id"] in used or not family_available(candidate, families):
            continue
        q = await get_grading_question(candidate["id"], session=session, version=candidate["version"], lock=True, allow_reserved=True, allow_cognitive_check=True)
        if not _valid(q,skill) or reservation_binding(candidate) != reservation_binding(q) or not _language_matches(q, languages) or not family_available(q, families):
            continue
        if repair_mission_id is not None and mapping_snapshot(q) is None:
            continue  # A repair follow-up must have reviewed independent family identity.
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
                                 "assessment_release_binding":reservation_binding(q),
                                 **({"repair_mission_id":str(repair_mission_id)} if repair_mission_id is not None else {})}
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
    if not _valid(q,row.simulation_states["skill_id"]) or not reservation_matches(row, q) or await family_conflict(session, uid, row, q):
        raise HTTPException(409, "Assessment release or family eligibility changed")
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
    if not _valid(q,row.simulation_states["skill_id"]) or not reservation_matches(row, q) or await family_conflict(session, uid, row, q):
        raise HTTPException(409,"Assessment release or family eligibility changed")
    verdict = choice_verdict(q,option_id)
    result = await PostgresLearningService(session).record_activity(
        user_id=uid,activity_type="assessment",score=10 if verdict["correct"] else 0,
        activity_data={"skill_id":q["skill_id"],"question_id":q["id"],
            "content_version":version,"grading_version":GRADING_VERSION,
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
