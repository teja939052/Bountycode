"""Profile statistics assembled from canonical PostgreSQL evidence."""

from __future__ import annotations

from typing import Any, Dict
from uuid import UUID

from sqlalchemy import func, select

from app.database import get_session
from app.models.assessments import InterviewSession
from app.models.career import ResumeMetadata
from app.models.gamification import GamificationProfile
from app.models.identity import User
from app.models.learning import LearnerSkillState, Skill
from app.repositories.identity import UserProfileRepository


def _category(topic: str) -> str | None:
    value = (topic or "").lower()
    if any(token in value for token in ("dsa", "algorithm", "data_structure", "coding", "programming")):
        return "dsa"
    if any(token in value for token in ("aptitude", "quant", "reason", "verbal")):
        return "aptitude"
    if any(token in value for token in ("behavior", "communication", "hr")):
        return "behavioral"
    if any(token in value for token in ("system_design", "system design", "architecture")):
        return "interview"
    return None


async def get_profile_stats(user_id: str) -> Dict[str, Any]:
    """Return evidence-backed profile metrics with explicit coverage."""
    try:
        user_uuid = UUID(str(user_id))
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid user id") from exc

    async with get_session() as session:
        user = await session.get(User, user_uuid)
        if user is None:
            raise ValueError("User not found")

        skill_rows = await session.execute(
            select(Skill.topic, LearnerSkillState.score)
            .join(LearnerSkillState, LearnerSkillState.skill_id == Skill.id)
            .where(LearnerSkillState.user_id == user_uuid)
        )
        by_category: dict[str, list[float]] = {
            "dsa": [],
            "aptitude": [],
            "behavioral": [],
            "interview": [],
        }
        for topic, score in skill_rows.all():
            category = _category(topic)
            if category:
                by_category[category].append(float(score or 0))

        skill_scores = {
            key: round(sum(values) / len(values), 1) if values else 0
            for key, values in by_category.items()
        }

        interview_row = await session.execute(
            select(func.avg(InterviewSession.score), func.count(InterviewSession.id)).where(
                InterviewSession.user_id == user_uuid,
                InterviewSession.status == "completed",
                InterviewSession.score.is_not(None),
            )
        )
        interview_average, interview_count = interview_row.one()
        interview_score = round(float(interview_average), 1) if interview_average is not None else skill_scores["interview"]

        resume_row = await session.execute(
            select(ResumeMetadata.ats_score)
            .where(ResumeMetadata.user_id == user_uuid, ResumeMetadata.ats_score.is_not(None))
            .order_by(ResumeMetadata.created_at.desc())
            .limit(1)
        )
        resume_score = float(resume_row.scalar_one_or_none() or 0)

        gamification = await session.get(GamificationProfile, user_uuid)

    components = {
        "dsa_score": skill_scores["dsa"],
        "aptitude_score": skill_scores["aptitude"],
        "behavioral_score": skill_scores["behavioral"],
        "resume_score": round(resume_score, 1),
        "interview_score": interview_score,
    }
    weights = {
        "dsa_score": 0.35,
        "aptitude_score": 0.20,
        "behavioral_score": 0.15,
        "resume_score": 0.10,
        "interview_score": 0.20,
    }
    observed = [key for key, value in components.items() if value > 0]
    total_weight = sum(weights[key] for key in observed)
    overall = round(
        sum(components[key] * weights[key] for key in observed) / total_weight, 1
    ) if total_weight else 0

    return {
        "score": overall,
        **components,
        "interview_count": int(interview_count or 0),
        "coverage": {
            "observed_components": len(observed),
            "total_components": len(components),
            "status": "measured" if observed else "insufficient_evidence",
        },
        "gamification": {
            "overall_score": overall,
            "xp": gamification.xp if gamification else 0,
            "level": gamification.level if gamification else 1,
            "diamonds": gamification.diamonds if gamification else 0,
            "coins": gamification.coins if gamification else 0,
            "stars": gamification.stars if gamification else 0,
            "streak": gamification.streak if gamification else 0,
            "badges": list(gamification.badges or []) if gamification else [],
        },
    }


async def update_integrations(user_id: str, platform: str, username: str) -> Dict[str, Any]:
    """Persist a supported external handle in the canonical user profile."""
    try:
        user_uuid = UUID(str(user_id))
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid user id") from exc
    username = (username or "").strip()
    if not username or len(username) > 255:
        raise ValueError("A valid username is required")

    field = "github_username" if platform == "github" else "leetcode_username"
    async with get_session() as session:
        profile = await UserProfileRepository(session).create_or_update(
            user_uuid, {field: username}
        )
    return {
        "success": True,
        "platform": platform,
        "username": username,
        "profile_id": str(profile.id),
    }
