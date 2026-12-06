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
    targets: list[StudyTarget] = Field(max_length=20)
    weekday_minutes: list[StrictInt] = Field(min_length=7, max_length=7)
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
        independent = independent_summary(await independent_rows(session, uid))["distinct_questions"]
        due = await ReviewCardRepository(session).count_due(uid)
        repair_rows = (await session.execute(select(RepairMission, Skill.name).join(Skill, Skill.id == RepairMission.skill_id).where(RepairMission.user_id == uid, RepairMission.status.in_(["open", "in_progress"])).order_by(RepairMission.created_at, RepairMission.id))).all()
        repairs = [{"mission_id": str(m.id), "skill_id": name, "title": m.title, "status": m.status, "estimated_minutes": m.estimated_minutes} for m, name in repair_rows if is_canonical(name)]
    return {"skills": skills, "reviews_due": due, "repairs": repairs,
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
    """Read-only activity calendar from owned server-recorded attempts."""
    from sqlalchemy import func
    from app.models.learning import LearningAttempt
    uid = UUID(str(user["id"]))
    tz = ZoneInfo("Asia/Kolkata")
    today = datetime.now(tz).date()
    day_expr = func.date(func.timezone("Asia/Kolkata", LearningAttempt.created_at))
    async with get_session_factory()() as session:
        rows = (await session.execute(select(day_expr, func.count(LearningAttempt.id))
            .where(LearningAttempt.user_id == uid).group_by(day_expr))).all()
    counts = {day: count for day, count in rows if day is not None and day <= today}
    cursor = today if today in counts else today - timedelta(days=1)
    streak = 0
    while cursor in counts:
        streak += 1
        cursor -= timedelta(days=1)
    return {"streak": streak, "active_days": len(counts), "attempts": sum(counts.values()),
            "calendar": [{"date": (today-timedelta(days=i)).isoformat(),
                          "attempts": counts.get(today-timedelta(days=i), 0)} for i in range(83,-1,-1)],
            "milestones": [label for threshold,label in [(1,"First active day"),(7,"Seven active days"),(30,"Thirty active days")] if len(counts)>=threshold]}


@router.get("/reviews")
async def list_due_reviews(user=Depends(get_current_user)):
    """Due canonical skill cards with actual released independent check availability."""
    from sqlalchemy import cast, String
    from datetime import timezone
    from app.models.learning import ReviewCard, Skill
    from app.services.released_assessment import catalog
    uid = UUID(str(user["id"]))
    async with get_session_factory()() as session:
        rows = (await session.execute(select(ReviewCard, Skill.name).join(
            Skill, ReviewCard.problem_id == cast(Skill.id, String)
        ).where(ReviewCard.user_id == uid, ReviewCard.next_review <= datetime.now(timezone.utc),
                Skill.is_active.is_(True)).order_by(ReviewCard.next_review, ReviewCard.id).limit(50))).all()
        available = {r["skill_id"]: r["available"] for r in await catalog(session, uid)}
        return {"reviews": [{"card_id": str(card.id), "skill_id": name,
                            "due_at": card.next_review.isoformat(), "available": available.get(name, 0)}
                            for card, name in rows]}


@router.post("/reviews/{card_id}/start")
async def start_due_review(card_id: UUID, user=Depends(get_current_user)):
    """Open the existing assessment runtime; never advance the SRS from a click."""
    from sqlalchemy import cast, String
    from app.models.learning import ReviewCard, Skill
    from app.services.released_assessment import start
    uid = UUID(str(user["id"]))
    async with get_session_factory()() as session:
        name = (await session.execute(select(Skill.name).join(
            ReviewCard, ReviewCard.problem_id == cast(Skill.id, String)
        ).where(ReviewCard.id == card_id, ReviewCard.user_id == uid,
                Skill.is_active.is_(True)))).scalar_one_or_none()
        if name is None:
            raise HTTPException(404, "Review card not found")
        result = await start(session, uid, name, review_card_id=card_id)
        await session.commit()
        return result


class ReservationStart(BaseModel):
    action_id: str = Field(min_length=1,max_length=300)
    version: str = Field(min_length=1,max_length=100)
    budget_minutes: StrictInt = Field(ge=0,le=720)

class ReservationBookmark(BaseModel):
    revision: StrictInt = Field(ge=0)
    step_index: StrictInt = Field(ge=0)
    phase: str = Field(pattern=r"^(learn|assessment)$")

@router.post("/missions/start")
async def start_reservation(req: ReservationStart,user=Depends(get_current_user)):
    from app.services import daily_reservations as reservations
    async with get_session_factory()() as session:
        result=await reservations.start(session,UUID(str(user["id"])),req.action_id,req.version,req.budget_minutes)
        await session.commit()
        return result

@router.get("/missions/{mission_id}")
async def get_reservation(mission_id: UUID,user=Depends(get_current_user)):
    from app.services import daily_reservations as reservations
    async with get_session_factory()() as session:
        row=await reservations.owned(session,UUID(str(user["id"])),mission_id)
        if (row.simulation_states or {}).get("date")!=reservations.today().isoformat() or (row.simulation_states or {}).get("status")!="in_progress":
            raise HTTPException(409,"Mission is no longer active today")
        reservations.steps(row)
        return reservations.view(row)

@router.put("/missions/{mission_id}/bookmark")
async def bookmark_reservation(mission_id: UUID,req: ReservationBookmark,user=Depends(get_current_user)):
    from app.services import daily_reservations as reservations
    async with get_session_factory()() as session:
        result=await reservations.bookmark(session,UUID(str(user["id"])),mission_id,req.revision,req.step_index,req.phase)
        await session.commit()
        return result

@router.post("/missions/{mission_id}/cancel")
async def cancel_reservation(mission_id: UUID,user=Depends(get_current_user)):
    from app.services import daily_reservations as reservations
    async with get_session_factory()() as session:
        result=await reservations.cancel(session,UUID(str(user["id"])),mission_id)
        await session.commit()
        return result


from datetime import date as CalendarDate

class DailyBudgetUpdate(BaseModel):
    date: CalendarDate
    revision: StrictInt = Field(ge=0)
    minutes: StrictInt = Field(ge=0,le=720)

@router.put("/today/budget")
async def save_daily_budget(req: DailyBudgetUpdate,user=Depends(get_current_user)):
    from app.services.daily_planner import daily_planner,serialize_daily_plan
    day=datetime.now(ZoneInfo("Asia/Kolkata")).date()
    if req.date != day:
        raise HTTPException(409,"Study day changed; reload")
    uid=UUID(str(user["id"]))
    async with get_session_factory()() as session:
        account=(await session.execute(select(User).where(User.id==uid).with_for_update())).scalar_one_or_none()
        if account is None:
            raise HTTPException(404,"User not found")
        prefs=dict((account.onboarding or {}).get(PREFERENCE_KEY) or {})
        old=prefs.get("daily_budget_override") or {}
        rev=old.get("revision",0) if old.get("date")==day.isoformat() else 0
        if rev==req.revision:
            prefs["daily_budget_override"]={"date":day.isoformat(),"minutes":req.minutes,"revision":rev+1}
            account.onboarding={**(account.onboarding or {}),PREFERENCE_KEY:prefs}
            await session.flush()
        elif not (rev==req.revision+1 and old.get("minutes")==req.minutes):
            raise HTTPException(409,"Budget changed on another device; reload")
        snapshot=await daily_planner.load_snapshot(str(uid),session=session)
        result=serialize_daily_plan(await daily_planner.generate_daily_plan(str(uid),target_date=day,snapshot=snapshot))
        await session.commit()
        return result
