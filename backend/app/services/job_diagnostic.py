"""Deterministic onboarding diagnostic backed by PostgreSQL user state.

This module is a compatibility adapter for the onboarding diagnostic routes.
Question definitions and grading remain owned by the canonical onboarding
intelligence service; no question content is written to the database.
"""

from datetime import datetime, timezone
from typing import Any, Dict
from uuid import UUID

from app.database import get_session
from app.repositories.identity import UserRepository
from app.services.onboarding_intelligence import onboarding_intelligence


def get_diagnostic_questions(role: str) -> dict:
    """Return the reviewed deterministic diagnostic for a target role."""
    profile = onboarding_intelligence.select_profile("placement_focused")
    return {
        "role": role,
        "diagnostic_version": "onboarding-v1",
        "questions": onboarding_intelligence.select_diagnostic_questions(profile),
    }


async def run_job_diagnostic(
    user_id: str,
    role: str,
    answers: Dict[str, Any],
) -> dict:
    """Grade and persist diagnostic evidence without claiming mastery."""
    diagnostic = onboarding_intelligence.grade_diagnostic(answers or {})
    profile = onboarding_intelligence.select_profile("placement_focused")
    first_lesson = onboarding_intelligence.recommend_first_lesson(profile, diagnostic)

    try:
        user_uuid = UUID(str(user_id))
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid user id") from exc

    now = datetime.now(timezone.utc).isoformat()
    async with get_session() as session:
        repo = UserRepository(session)
        user = await repo.get_by_id(user_uuid)
        if user is None:
            raise ValueError("User not found")

        onboarding = dict(user.onboarding or {})
        onboarding.update(
            {
                "target_role": role,
                "diagnostic_result": diagnostic,
                "diagnostic_completed_at": now,
                "diagnostic_version": "onboarding-v1",
                "diagnostic_evidence_only": True,
            }
        )
        await repo.update(user_uuid, {"onboarding": onboarding})

    return {
        "user_id": str(user_id),
        "role": role,
        "diagnostic": diagnostic,
        "evidence_type": "onboarding_diagnostic",
        "mastery_established": False,
        "recommended_first_lesson": first_lesson,
    }


async def get_job_diagnostic(user_id: str) -> dict:
    """Read the learner's persisted diagnostic state."""
    try:
        user_uuid = UUID(str(user_id))
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid user id") from exc

    async with get_session() as session:
        user = await UserRepository(session).get_by_id(user_uuid)
        if user is None:
            raise ValueError("User not found")
        onboarding = dict(user.onboarding or {})

    return {
        "user_id": str(user_id),
        "role": onboarding.get("target_role"),
        "diagnostic": onboarding.get("diagnostic_result"),
        "diagnostic_completed_at": onboarding.get("diagnostic_completed_at"),
        "mastery_established": False,
    }


async def submit_job_diagnostic(user_id: str, answers: dict, role: str = "sde") -> dict:
    """Compatibility name for callers that still submit a job diagnostic."""
    return await run_job_diagnostic(user_id, role, answers)
