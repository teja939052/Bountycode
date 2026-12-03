"""Study routes — today's plan and activity recording.

Provides the /api/v1/study/today endpoint used as the fallback today-plan
source by the frontend. Uses the real daily planner and skill assessment
services (Session 2 intelligence layer).

The /activity endpoint is server-authoritative: clients submit a reference
to a completed server-graded attempt plus their supported action. The server
resolves correctness, scores, and rewards from the authoritative attempt
record — never from client-supplied values.

For backward compatibility with existing frontend consumers, the endpoint
also accepts the legacy format (activity_type, score, activity_data,
award_reward) and forwards it through the canonical pipeline.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, StrictInt
from typing import Dict, Any, Optional
from uuid import UUID, uuid4
from datetime import date
from sqlalchemy import select
from app.database import get_session_factory
from app.models.identity import User
from app.repositories.identity import UserProfileRepository
from app.data.company_blueprints import company_blueprints

from app.middleware.auth import get_current_user
from app.services.daily_planner import get_daily_plan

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
    return {"sessions": []}


@router.post("/sessions")
async def create_study_session(
    subject: str,
    duration_minutes: int,
    user=Depends(get_current_user),
):
    """Create a new study session."""
    return {
        "session_id": str(user["id"]) + "-study-1",
        "subject": subject,
        "duration_minutes": duration_minutes,
        "started_at": None,
    }


@router.get("/today")
async def get_study_today(user=Depends(get_current_user), budget_minutes: Optional[int] = None):
    """Get today's personalized study plan.

    Returns tasks from the daily planner (new learning, practice, DSA,
    aptitude, revision, reviews, repairs) with a clear next action.
    """
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    if budget_minutes is not None and not 0 <= budget_minutes <= 720:
        raise HTTPException(status_code=422, detail="Study budget must be between 0 and 720 minutes")
    plan = await get_daily_plan(str(uid), study_budget_minutes=budget_minutes)
    return {
        "success": True,
        "data": plan,
        "source": "daily_planner",
    }


@router.post("/activity")
async def record_study_activity(activity: ActivityRecord, user=Depends(get_current_user)):
    """Record a learning activity through the canonical pipeline.

    Server-authoritative when attempt_id is provided: resolves score and
    correctness from the referenced attempt record.

    Legacy mode (no attempt_id): forwards activity_type, score, and
    metadata through record_learning_activity for downstream validation.
    Clients cannot set mastery outcomes or fabricate rewards.
    """
    from app.services.adaptive_learning import record_learning_activity

    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    event: Dict[str, Any] = {
        "activity_type": activity.activity_type,
        "action": activity.action,
        "activity_data": {**activity.activity_data, **activity.metadata},
        # award_reward is resolved server-side from attempt evidence
    }

    if activity.attempt_id:
        # Validate attempt_id is a valid UUID
        try:
            UUID(activity.attempt_id)
        except (ValueError, AttributeError):
            raise HTTPException(status_code=400, detail="Invalid attempt_id")
        event["attempt_id"] = activity.attempt_id
    elif activity.score is not None:
        # Legacy: score provided but not authoritative — downstream validates
        event["score"] = activity.score
        event["award_reward"] = activity.award_reward

    result = await record_learning_activity(str(uid), event)
    return {"success": True, "result": result}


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
        payload = req.model_dump(mode="json", exclude={"revision"})
        revision = current.get("revision", 0)
        # A replay of the same saved payload is safe even if the response was lost.
        if revision == req.revision + 1 and all(current.get(k) == v for k, v in payload.items()):
            return _preferences_view(account)
        if revision != req.revision:
            raise HTTPException(409, "Preferences changed; reload before saving")
        account.onboarding = {**(account.onboarding or {}), PREFERENCE_KEY: {**payload, "revision": revision + 1}}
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
    from datetime import datetime, timezone
    from app.services.skill_assessment import get_user_skills
    uid = str(user["id"])
    skills = await get_user_skills(uid)
    return {"skills": skills, "reviews_due": None,
            "completed_missions": None, "independent_attempts": None,
            "as_of": datetime.now(timezone.utc).isoformat()}
