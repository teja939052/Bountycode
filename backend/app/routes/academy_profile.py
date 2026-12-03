"""Learner onboarding profile for the personalized Bountycode Academy.

The profile is learner-owned configuration, not a score or a placement guarantee.
Only authenticated users can read or update their own profile.
"""
from datetime import date, datetime, timezone
from typing import List, Optional
from uuid import UUID
from sqlalchemy.dialects.postgresql import insert
from app.models.academy import AcademyLearnerProfile

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from app.database import get_session
from app.middleware.auth import get_current_user
from app.repositories.learning import AcademyLearnerProfileRepository

router = APIRouter(prefix="/api/v1/academy/profile", tags=["academy-profile"])


def _get_profile_repo(session):
    from app.repositories.learning import AcademyLearnerProfileRepository
    return AcademyLearnerProfileRepository(session)

class LearnerProfileInput(BaseModel):
    target_role: str = "undecided"
    target_companies: List[str] = Field(default_factory=list, max_length=8)
    assessment_track: str = "service_company_core"
    assessment_date: Optional[date] = None
    experience_level: str = "absolute_beginner"
    preferred_language: str = "cpp"
    daily_minutes: int = Field(default=60, ge=15, le=480)
    weekly_days: int = Field(default=5, ge=1, le=7)
    device_type: str = "laptop"
    local_runtime_available: bool = True
    accessibility_needs: str = Field(default="", max_length=240)
    placement_date: Optional[date] = None
    learning_preference: str = "mixed"
    timezone: str = "Asia/Kolkata"

    @field_validator("target_role")
    @classmethod
    def validate_role(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in ALLOWED_ROLES:
            raise ValueError("Choose a supported target role.")
        return value

    @field_validator("experience_level")
    @classmethod
    def validate_level(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in ALLOWED_LEVELS:
            raise ValueError("Choose a supported experience level.")
        return value

    @field_validator("preferred_language")
    @classmethod
    def validate_language(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in ALLOWED_LANGUAGES:
            raise ValueError("Choose a supported programming language.")
        return value

    @field_validator("learning_preference")
    @classmethod
    def validate_preference(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in ALLOWED_PREFERENCES:
            raise ValueError("Choose a supported learning preference.")
        return value

    @field_validator("assessment_track")
    @classmethod
    def validate_assessment_track(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in ALLOWED_ASSESSMENT_TRACKS:
            raise ValueError("Choose a supported assessment preparation track.")
        return value

    @field_validator("device_type")
    @classmethod
    def validate_device_type(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in ALLOWED_DEVICES:
            raise ValueError("Choose a supported study device.")
        return value

    @field_validator("target_companies")
    @classmethod
    def normalize_companies(cls, values: List[str]) -> List[str]:
        normalized = []
        for item in values:
            company = item.strip().lower().replace(" ", "_")
            if not company or len(company) > 40:
                raise ValueError("Company identifiers must be 1–40 characters.")
            if company not in normalized:
                normalized.append(company)
        return normalized

    @field_validator("placement_date")
    @classmethod
    def validate_placement_date(cls, value: Optional[date]) -> Optional[date]:
        if value and value < date.today():
            raise ValueError("Placement date must be today or in the future.")
        return value

    @field_validator("assessment_date")
    @classmethod
    def validate_assessment_date(cls, value: Optional[date]) -> Optional[date]:
        if value and value < date.today():
            raise ValueError("Assessment date must be today or in the future.")
        return value


ALLOWED_ROLES = {
    "software_engineer", "full_stack_developer", "backend_developer",
    "frontend_developer", "qa_engineer", "data_analyst", "devops_engineer",
    "support_engineer", "undecided",
}
ALLOWED_LEVELS = {"absolute_beginner", "beginner", "intermediate", "advanced"}
ALLOWED_LANGUAGES = {"c", "cpp", "java", "python", "javascript"}
ALLOWED_PREFERENCES = {"visual", "reading", "hands_on", "examples_first", "mixed"}
ALLOWED_ASSESSMENT_TRACKS = {
    "service_company_core", "tcs_foundation", "tcs_advanced", "infosys_infytq",
    "hackwithinfy", "wipro", "accenture", "cognizant",
}
ALLOWED_DEVICES = {"laptop", "desktop", "mobile_only"}


def _serialize(row: AcademyLearnerProfile) -> dict:
    values = {key: getattr(row, key) for key in LearnerProfileInput.model_fields}
    return {"profile": {**values, "updated_at": row.updated_at},
            "onboarding_complete": row.onboarding_complete}


@router.get("")
async def get_learner_profile(user=Depends(get_current_user)):
    async with get_session() as session:
        profile = await _get_profile_repo(session).get_by_user(UUID(str(user["id"])))
        if not profile:
            return {"success": True, "data": {"profile": None, "onboarding_complete": False}}
        return {"success": True, "data": _serialize(profile)}


@router.put("")
async def save_learner_profile(payload: LearnerProfileInput, user=Depends(get_current_user)):
    uid = UUID(str(user["id"]))
    now = datetime.now(timezone.utc)
    values = {**payload.model_dump(mode="python"), "onboarding_complete": True, "updated_at": now}
    async with get_session() as session:
        statement = insert(AcademyLearnerProfile).values(user_id=uid, **values)
        statement = statement.on_conflict_do_update(index_elements=["user_id"], set_=values)
        result = await session.execute(statement.returning(AcademyLearnerProfile))
        return {"success": True, "data": _serialize(result.scalar_one())}
