"""Study routes — today's plan and activity recording.

Provides the /api/v1/study/today endpoint used as the fallback today-plan
source by the frontend. Uses the real daily planner and skill assessment
services (Session 2 intelligence layer).

The /activity endpoint is server-authoritative: clients submit a reference
to a completed server-graded attempt plus their supported action. The server
resolves correctness, scores, and rewards from the authoritative attempt
record — never from client-supplied values.

Legacy score fields are ignored. An owned server-graded attempt is mandatory.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, StrictInt
from typing import Dict, Any, Optional
from uuid import UUID, uuid4
from datetime import date, timedelta, datetime
from zoneinfo import ZoneInfo
from sqlalchemy import select
from app.database import get_session_factory
from app.models.identity import User
from app.repositories.identity import UserProfileRepository
from app.data.company_blueprints import company_blueprints

from app.middleware.auth import get_current_user
from app.services.daily_planner import get_daily_plan, get_weekly_plan

router = APIRouter(prefix="/api/v1/study", tags=["study"])


class ActivityRecord(BaseModel):
    """Client submits a reference to a completed server-graded attempt.

    The server resolves score, correctness, and rewards from the attempt
    record — the client cannot fabricate them.

    Legacy fields (activity_type, score, activity_data, award_reward) are
    accepted for backward compatibility but are not authoritative.
    """
    attempt_id: Optional[str] = None
    activity_type: str = "practice"
    action: str = "submit"
    score: Optional[float] = None
    activity_data: Dict[str, Any] = {}
    award_reward: bool = True
    metadata: Dict[str, Any] = {}


@router.get("/sessions")
async def list_study_sessions(user=Depends(get_current_user)):
    """List user's study sessions."""
    raise HTTPException(503, "Durable study session listing is not connected")


@router.post("/sessions")
async def create_study_session(
    subject: str,
    duration_minutes: int,
    user=Depends(get_current_user),
):
    """Create a new study session."""
    raise HTTPException(503, "Durable study session creation is not connected")


from datetime import date as CalendarDate

class DailyBudgetUpdate(BaseModel):
    date: CalendarDate
    revision: StrictInt = Field(ge=0)
    minutes: StrictInt = Field(ge=0, le=720)

@router.put("/today/budget")
async def save_daily_budget(req: DailyBudgetUpdate, user=Depends(get_current_user)):
    from app.services.daily_budget import budget_update
    day = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    if req.date != day:
        raise HTTPException(409, "Study day changed; reload")
    uid = UUID(str(user["id"]))
    async with get_session_factory()() as session:
        account = (await session.execute(select(User).where(User.id == uid).with_for_update())).scalar_one_or_none()
        if account is None:
            raise HTTPException(404, "User not found")
        try:
            updated = budget_update(account.onboarding, day, req.minutes, req.revision)
        except ValueError as exc:
            raise HTTPException(409, str(exc))
        if updated is not None:
            account.onboarding = updated
        await session.commit()
    # Re-read the canonical plan after commit; no nested session or competing writer.
    return await get_daily_plan(str(uid), target_date=day)

@router.get("/today")
async def get_study_today(user=Depends(get_current_user), budget_minutes: Optional[int] = Query(None, ge=0, le=720)):
    """Get today's personalized study plan.

    Returns tasks from the daily planner (new learning, practice, DSA,
    aptitude, revision, reviews, repairs) with a clear next action.
    """
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    if budget_minutes is not None and not 0 <= budget_minutes <= 720:
        raise HTTPException(status_code=422, detail="Study budget must be between 0 and 720 minutes")
    plan = await get_daily_plan(str(uid), study_budget_minutes=budget_minutes, target_date=datetime.now(ZoneInfo("Asia/Kolkata")).date())
    return {
        "success": True,
        "data": plan,
        "source": "daily_planner",
    }


@router.post("/activity")
async def record_study_activity(activity: ActivityRecord, user=Depends(get_current_user)):
    """Acknowledge an owned, already recorded attempt. Never write duplicate evidence."""
    from app.repositories.learning import LearningAttemptRepository
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(401, "Unauthenticated")
    if not activity.attempt_id:
        raise HTTPException(422, "A server-graded attempt reference is required")
    try:
        attempt_id = UUID(activity.attempt_id)
        user_id = UUID(str(uid))
    except (ValueError, TypeError):
        raise HTTPException(422, "Invalid attempt reference")
    async with get_session_factory()() as session:
        attempt = await LearningAttemptRepository(session).get_by_id(attempt_id)
        if attempt is None or attempt.user_id != user_id:
            raise HTTPException(404, "Attempt not found")
        return {"success": True, "result": {"attempt_id": str(attempt.id),
                "score": attempt.score, "passed": attempt.passed,
                "evidence_type": attempt.evidence_type, "already_recorded": True}}


# Study preferences use a namespaced key in the existing onboarding JSONB
# document. Other onboarding fields are preserved; no new database table.
PREFERENCE_KEY = "preparation_preferences_v1"
STUDY_LANGUAGES = ("c", "cpp", "python", "java")


def _company_options():
    options = []
    for key, bp in company_blueprints.get("company_blueprints", {}).items():
        roles = bp.get("hiring_tracks") or [bp.get("role") or "general"]
        options.append({"id": key, "name": bp.get("name", key),
                        "roles": [{"id": str(role), "name": str(role)} for role in roles]})
    return options


class StudyTarget(BaseModel):
    company_id: str
    role_id: str
    deadline: Optional[date] = None


class StudyPreferencesUpdate(BaseModel):
    revision: StrictInt = Field(ge=0)
    language: str
    additional_languages: Optional[list[str]] = Field(default=None, max_length=3)
    targets: list[StudyTarget] = Field(max_length=20)
    weekday_minutes: list[StrictInt] = Field(min_length=7, max_length=7)
    preparation_deadline: Optional[date] = None
    preparation_goal: Optional[str] = Field(default=None, pattern=r"^(foundations|internships|placements)$")
    academic_year: Optional[StrictInt] = Field(default=None, ge=1, le=4)
    experience_level: Optional[str] = Field(default=None, pattern=r"^(beginner|intermediate)$")


def _preferences_view(account, legacy_profile=None):
    saved = (account.onboarding or {}).get(PREFERENCE_KEY) or {}
    from app.services.study_horizon import selected_languages
    options = _company_options()
    targets = saved.get("targets", [])
    if not saved and legacy_profile and legacy_profile.target_company:
        company = next((c for c in options if c["id"] == legacy_profile.target_company), None)
        if company and any(r["id"] == legacy_profile.target_role for r in company["roles"]):
            targets = [{"company_id": company["id"], "role_id": legacy_profile.target_role, "deadline": None}]
    return {"revision": saved.get("revision", 0),
            "language": saved.get("language", "python"),
            "additional_languages": list(selected_languages(saved)[1:]),
            "academic_year": saved.get("academic_year"),
            "preparation_deadline": saved.get("preparation_deadline"),
            "preparation_goal": saved.get("preparation_goal", "placements"),
            "experience_level": saved.get("experience_level"),
            "languages": list(STUDY_LANGUAGES), "targets": targets,
            "options": options,
            "weekday_minutes": saved.get("weekday_minutes", [30, 30, 30, 30, 30, 0, 0])}


@router.get("/preferences")
async def get_study_preferences(user=Depends(get_current_user)):
    uid = UUID(str(user["id"]))
    async with get_session_factory()() as session:
        account = await session.get(User, uid)
        if account is None:
            raise HTTPException(404, "User not found")
        profile = await UserProfileRepository(session).get_by_user_id(uid)
        return _preferences_view(account, profile)


@router.put("/preferences")
async def save_study_preferences(req: StudyPreferencesUpdate, user=Depends(get_current_user)):
    if req.language not in STUDY_LANGUAGES or any(not 0 <= m <= 720 for m in req.weekday_minutes):
        raise HTTPException(422, "Invalid language or study minutes")
    extra = req.additional_languages
    if extra is not None and (len(extra) != len(set(extra)) or req.language in extra or any(l not in STUDY_LANGUAGES for l in extra)):
        raise HTTPException(422, "Choose distinct supported additional languages")
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    if req.preparation_deadline and not today <= req.preparation_deadline <= today + timedelta(days=3650):
        raise HTTPException(422, "Choose a preparation deadline within the next ten years")
    valid = {(c["id"], r["id"]) for c in _company_options() for r in c["roles"]}
    pairs = [(t.company_id, t.role_id) for t in req.targets]
    if len(pairs) != len(set(pairs)) or any(pair not in valid for pair in pairs):
        raise HTTPException(422, "Invalid or duplicate company role")
    uid = UUID(str(user["id"]))
    async with get_session_factory()() as session:
        account = (await session.execute(select(User).where(User.id == uid).with_for_update())).scalar_one_or_none()
        if account is None:
            raise HTTPException(404, "User not found")
        current = (account.onboarding or {}).get(PREFERENCE_KEY) or {}
        payload = req.model_dump(mode="json", exclude={"revision"}, exclude_none=True)
        if "preparation_deadline" in req.model_fields_set:
            payload["preparation_deadline"] = req.preparation_deadline.isoformat() if req.preparation_deadline else None
        if extra is None and "additional_languages" in current:
            payload["additional_languages"] = [l for l in (current["additional_languages"] or []) if l != req.language]
        revision = current.get("revision", 0)
        # A replay of the same saved payload is safe even if the response was lost.
        if revision == req.revision + 1 and all(current.get(k) == v for k, v in payload.items()):
            return _preferences_view(account)
        if revision != req.revision:
            raise HTTPException(409, "Preferences changed; reload before saving")
        account.onboarding = {**(account.onboarding or {}), PREFERENCE_KEY: {**current, **payload, "revision": revision + 1}}
        first = req.targets[0] if req.targets else None
        await UserProfileRepository(session).create_or_update(uid, {
            "target_company": first.company_id if first else None,
            "target_role": first.role_id if first else None,
        })
        response = _preferences_view(account)
        await session.commit()
        return response


@router.get("/evidence")
async def get_study_evidence(user=Depends(get_current_user)):
    """Return recorded learner evidence without substituting readiness estimates."""
    from datetime import timezone
    from app.services.skill_assessment import get_user_skills
    from app.services.skill_taxonomy import is_canonical
    from app.services.evidence_aggregate import independent_rows, independent_summary
    from app.repositories.learning import ReviewCardRepository
    from app.models.learning import RepairMission, Skill
    uid = UUID(str(user["id"]))
    skills = await get_user_skills(str(uid))
    skills = [{**s, "skill_id": s["name"], "domain": s["name"].split(".",1)[0]}
              for s in skills if is_canonical(s.get("name",""))]
    async with get_session_factory()() as session:
        independent_attempts = independent_summary(await independent_rows(session, uid))["distinct_questions"]
        reviews_due = await ReviewCardRepository(session).count_due(uid)
        repair_rows = (await session.execute(
            select(RepairMission, Skill.name).join(Skill, Skill.id == RepairMission.skill_id)
            .where(RepairMission.user_id == uid, RepairMission.status.in_(["open", "in_progress"]))
            .order_by(RepairMission.created_at, RepairMission.id)
        )).all()
        repairs = [{"mission_id": str(m.id), "skill_id": name, "title": m.title,
                    "status": m.status, "estimated_minutes": m.estimated_minutes}
                   for m, name in repair_rows if is_canonical(name)]
    return {"skills": skills, "reviews_due": reviews_due, "repairs": repairs,
            "completed_missions": None, "independent_attempts": independent_attempts,
            "as_of": datetime.now(timezone.utc).isoformat()}


@router.get("/week")
async def get_study_week(user=Depends(get_current_user)):
    """Seven independent daily forecasts, not reserved or completed missions."""
    uid = str(user["id"])
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    days = await get_weekly_plan(uid, today)
    return {"days": days, "status": "forecast", "timezone": "Asia/Kolkata"}


@router.get("/activity-summary")
async def get_activity_summary(user=Depends(get_current_user)):
    """Calendar-day consistency from authenticated, server-recorded learning."""
    from sqlalchemy import func
    from app.models.learning import LearningAttempt, LearningSession
    from app.services.consistency import project_consistency
    uid = UUID(str(user["id"]))
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    attempt_day = func.date(func.timezone("Asia/Kolkata", LearningAttempt.created_at))
    session_day = func.date(func.timezone("Asia/Kolkata", LearningSession.completed_at))
    async with get_session_factory()() as session:
        attempts = (await session.execute(select(attempt_day, func.count(LearningAttempt.id))
            .where(LearningAttempt.user_id == uid).group_by(attempt_day))).all()
        formative = (await session.execute(select(session_day, func.count(LearningSession.id))
            .where(LearningSession.user_id == uid, LearningSession.completed.is_(True),
                   LearningSession.completed_at.is_not(None),
                   LearningSession.state.in_(["formative_lesson_check", "formative_practice"]))
            .group_by(session_day))).all()
    return project_consistency(today, attempts, formative)


@router.get("/horizon")
async def get_study_horizon(user=Depends(get_current_user)):
    from app.services.daily_planner import daily_planner
    from app.services.study_horizon import curriculum_horizon, curriculum_tracker, scope_skills, selected_languages
    from app.services.formative_progress import project_history
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    snapshot = await daily_planner.load_snapshot(str(user["id"]))
    prefs = snapshot["preferences"]
    history = project_history(snapshot.get("history", ()), snapshot["records"], day=today)
    raw = prefs.get("preparation_deadline")
    deadline = date.fromisoformat(raw) if raw else None
    from app.services.prerequisite_graph import SKILL_PREREQUISITES
    from app.services.learning_continuity import retention_priority
    language, *additional_languages = selected_languages(prefs)
    required = scope_skills(prefs)
    levels = daily_planner._mastery_levels(snapshot["skills"])
    horizon = curriculum_horizon(today=today, deadline=deadline,
        weekly=prefs.get("weekday_minutes", [30,30,30,30,30,0,0]),
        language=language, required=required, records=snapshot["records"],
        completed=history["completed_content"], mastery_levels=levels, additional_languages=additional_languages)
    from app.services.curriculum_sequence import BASIS, VERSION, sequence_for_inventory
    sequence = snapshot.get("curriculum_sequence") or sequence_for_inventory(snapshot.get("reference_inventory", {}))
    horizon["curriculum"] = {"version": VERSION, "basis": BASIS}
    horizon["tracker"] = curriculum_tracker(
        language=language, required=required, records=snapshot["records"],
        completed=history["completed_content"], mastery_levels=levels,
        skills=snapshot["skills"], taught=history["taught_skills"],
        practiced=history["practiced_skills"], prerequisites=SKILL_PREREQUISITES,
        due_skills={s for s, due in snapshot.get("due_by_skill", {}).items()
                    if retention_priority(due, today) > 0},
        repair_skills=snapshot.get("repair_skills", set()), additional_languages=additional_languages, curriculum=sequence)
    horizon["as_of"] = today.isoformat()
    horizon["pathway"] = {"goal": prefs.get("preparation_goal", "placements"), "languages": [language, *additional_languages], "weekly_minutes": sum(prefs.get("weekday_minutes", [30,30,30,30,30,0,0])), "target_count": len(prefs.get("targets") or [])}
    return horizon


@router.get("/evidence-coverage")
async def get_evidence_coverage(user=Depends(get_current_user)):
    """Owned descriptive coverage; no private answers or experimental scores."""
    from app.models.learning import LearningSession
    from app.services.cognitive_evidence import from_sessions, evidence_coverage
    uid = UUID(str(user["id"]))
    async with get_session_factory()() as session:
        rows = (await session.execute(select(LearningSession).where(
            LearningSession.user_id == uid, LearningSession.state.in_(["independent_assessment","cognitive_repair_protocol"])
        ).order_by(LearningSession.updated_at.desc(), LearningSession.id.desc()).limit(2001))).scalars().all()
        coverage = evidence_coverage(from_sessions(rows[:2000], uid), history_truncated=len(rows)>2000)
        context = {k: {"recorded":0,"passed":0} for k in ("acquisition","transfer","retention")}
        for row in rows[:2000]:
            result = (row.step_results or {}).get("result") or {}
            kind = result.get("check_kind")
            if (row.state=="independent_assessment" and row.completed is True
                and result.get("status")=="accepted" and result.get("context_check_verified") is True
                and type(result.get("correct")) is bool and result.get("attempt_id") and kind in context):
                context[kind]["recorded"]+=1
                context[kind]["passed"]+=int(result["correct"])
        coverage["context_checks"] = context
        coverage["limitations"].append("Context-check counts describe specific independent tasks, not total mastery or a guarantee of long-term memory.")
        return coverage
