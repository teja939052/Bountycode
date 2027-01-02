"""Profile projections built from canonical skill and gamification records."""
from collections import defaultdict
from typing import Any, Dict
from uuid import UUID

from app.database import get_session_factory
from app.services.skill_assessment import get_user_skills
from app.services.postgres_gamification import PostgresGamificationService


async def get_profile_stats(user_id: str) -> Dict[str, Any]:
    """Return observed skill summaries; never synthesize absent scores."""
    uid = UUID(str(user_id))
    async with get_session_factory()() as session:
        skills = await get_user_skills(str(uid), session=session)
        gamification = await PostgresGamificationService(session).get_profile_dict(uid)

    groups = defaultdict(list)
    for skill in skills:
        domain = skill.get("domain") or "unclassified"
        if skill.get("status") in {"mastered", "developing"}:
            probability = skill.get("mastery_probability")
            if isinstance(probability, (int, float)) and not isinstance(probability, bool):
                groups[domain].append(float(probability) * 10)

    skill_projection = {
        domain: {
            "name": domain.replace("_", " ").title(),
            "score": round(sum(values) / len(values), 1),
            "assessed_skills": len(values),
        }
        for domain, values in groups.items()
    }
    observed = [value for values in groups.values() for value in values]
    return {
        "score": round(sum(observed) / len(observed), 1) if observed else None,
        "status": "assessed" if observed else "not_assessed",
        "skills": skill_projection,
        "level": gamification.get("level") if gamification else None,
        "xp": gamification.get("xp") if gamification else None,
        "gamification": gamification,
    }


async def update_integrations(user_id: str, platform: str, username: str) -> Dict[str, Any]:
    """External account verification and persistence are not connected."""
    raise ValueError("Platform integration persistence is unavailable")
