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
from app.repositories.learning import LearningSessionRepository
from app.services.lesson_runtime import LESSON_RUNTIME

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


def _study_session_dto(row) -> dict:
    return {
        "session_id": str(row.id),
        "lesson_id": row.lesson_id,
        "version": row.content_version,
        "state": row.state,
        "current_step_index": row.current_step_index,
        "completed": row.completed,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


@router.get("/sessions")
async def list_study_sessions(
    limit: int = Query(50, ge=1, le=100),
    user=Depends(get_current_user),
):
    """List owned durable lesson sessions without exposing grading state."""
    uid = UUID(str(user["id"]))
    async with get_session_factory()() as session:
        rows = await LearningSessionRepository(session).get_by_user(uid, limit=limit)
        return {"sessions": [_study_session_dto(row) for row in rows], "limit": limit}


@router.post("/sessions")
async def create_study_session(
    subject: str,
    duration_minutes: int,
    user=Depends(get_current_user),
):
    """Start an owned lesson session through the canonical lesson runtime.

    ``subject`` is retained as the compatibility query name; it must be a
    released lesson id. Duration is a client planning hint and never controls
    grading or completion.
    """
    if not 1 <= duration_minutes <= 720:
        raise HTTPException(422, "Duration must be between 1 and 720 minutes")
    try:
        session = await LESSON_RUNTIME.start_session(
            student_id=str(user["id"]),
            lesson_id=subject,
        )
    except ValueError:
        raise HTTPException(404, "Released lesson not available")
    return {
        "session_id": session["session_id"],
        "lesson_id": session["lesson_id"],
        "version": session["version"],
        "state": session["state"],
        "current_step_index": session["current_step_index"],
        "completed": session["completed"],
        "duration_minutes": duration_minutes,
    }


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
    from app.services.company_lens import directory
    return [{"id": row["id"], "name": row["name"], "blueprint_status": row["status"],
             "roles": [{"id": role, "name": role} for role in row["roles"]] or
                      [{"id": "general", "name": "Shared preparation (no verified role blueprint)"}]}
            for row in directory()]


class StudyTarget(BaseModel):
    company_id: str
    role_id: str
    deadline: Optional[date] = None


class StudyPreferencesUpdate(BaseModel):
    revision: StrictInt = Field(ge=0)
    language: str
    targets: list[StudyTarget] = Field(max_length=20)
    weekday_minutes: list[StrictInt] = Field(min_length=7, max_length=7)
    preparation_deadline: Optional[date] = None
    preparation_goal: Optional[str] = Field(default=None, pattern=r"^(foundations|internships|placements)$")
    academic_year: Optional[StrictInt] = Field(default=None, ge=1, le=4)
    experience_level: Optional[str] = Field(default=None, pattern=r"^(beginner|intermediate)$")


def _preferences_view(account, legacy_profile=None):
    saved = (account.onboarding or {}).get(PREFERENCE_KEY) or {}
    options = _company_options()
    targets = saved.get("targets", [])
    if not saved and legacy_profile and legacy_profile.target_company:
        company = next((c for c in options if c["id"] == legacy_profile.target_company), None)
        if company and any(r["id"] == legacy_profile.target_role for r in company["roles"]):
            targets = [{"company_id": company["id"], "role_id": legacy_profile.target_role, "deadline": None}]
    return {"revision": saved.get("revision", 0),
            "language": saved.get("language", "python"),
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
    uid = UUID(str(user["id"]))
    skills = await get_user_skills(str(uid))
    skills = [{**s, "skill_id": s["name"], "domain": s["name"].split(".",1)[0]}
              for s in skills if is_canonical(s.get("name",""))]
    async with get_session_factory()() as session:
        independent = independent_summary(await independent_rows(session, uid))["distinct_questions"]
        due = await ReviewCardRepository(session).count_due(uid)
    return {"skills": skills, "reviews_due": due,
            "completed_missions": None, "independent_attempts": independent,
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
    from app.services.study_horizon import curriculum_horizon, scope_skills
    from app.services.formative_progress import project_history
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    snapshot = await daily_planner.load_snapshot(str(user["id"]))
    prefs = snapshot["preferences"]
    history = project_history(snapshot.get("history", ()), snapshot["records"], day=today)
    raw = prefs.get("preparation_deadline")
    deadline = date.fromisoformat(raw) if raw else None
    return curriculum_horizon(today=today, deadline=deadline,
        weekly=prefs.get("weekday_minutes", [30,30,30,30,30,0,0]),
        language=prefs.get("language", "python"), required=scope_skills(prefs),
        records=snapshot["records"], completed=history["completed_content"],
        mastery_levels=daily_planner._mastery_levels(snapshot["skills"]))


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
