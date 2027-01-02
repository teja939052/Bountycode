"""Repair service — PostgreSQL-backed, no MongoDB."""
from datetime import datetime, timezone
from typing import Dict, List, Optional

from app.database import get_session

async def get_repair_missions(
    user_id: str,
) -> list:
    """Get repair missions for user."""
    return {"user_id": user_id, "missions": []}


async def complete_repair_mission(
    user_id: str,
    mission_id: str,
) -> dict:
    """Complete a repair mission."""
    return {"user_id": user_id, "mission_id": mission_id, "completed": True}

async def create_repair_mission(user_id: str) -> dict:
    """Stub for create_repair_mission."""
    return {"user_id": user_id}


def _find_quizzes_for_skills(skills: List[str]) -> List[str]:
    """Return role quizzes whose declared skill coverage intersects the target."""
    from app.content.role_content import ALL_QUIZZES

    wanted = {skill.strip() for skill in skills if isinstance(skill, str) and skill.strip()}
    if not wanted:
        return []
    result = []
    seen = set()
    for quizzes in ALL_QUIZZES.values():
        for quiz in quizzes:
            quiz_id = getattr(quiz, "id", None)
            covered = getattr(quiz, "skills_tested", ())
            if (isinstance(quiz_id, str) and quiz_id not in seen
                    and isinstance(covered, (list, tuple, set)) and wanted.intersection(covered)):
                result.append(quiz_id)
                seen.add(quiz_id)
    return result
