"""Repair obligations backed by PostgreSQL learning evidence."""

from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID

from sqlalchemy import select

from app.database import get_session_factory
from app.models.learning import RepairMission, Skill
from app.repositories.learning import RepairMissionRepository


async def get_repair_missions(user_id: str) -> list:
    async with get_session_factory()() as session:
        missions = await RepairMissionRepository(session).get_by_user(UUID(str(user_id)))
        return [
            {
                "mission_id": str(mission.id),
                "skill_id": str(mission.skill_id),
                "title": mission.title,
                "description": mission.description,
                "status": mission.status,
                "tier": mission.tier,
                "estimated_minutes": mission.estimated_minutes,
            }
            for mission in missions
        ]


async def complete_repair_mission(user_id: str, mission_id: str) -> dict:
    """Do not allow click-only completion; verified retests own this transition."""
    async with get_session_factory()() as session:
        mission = await RepairMissionRepository(session).get_by_id(UUID(str(mission_id)))
        if mission is None or mission.user_id != UUID(str(user_id)):
            return {"user_id": user_id, "mission_id": mission_id, "completed": False}
        return {
            "user_id": user_id,
            "mission_id": mission_id,
            "completed": mission.status == "completed",
            "status": mission.status,
        }


async def create_repair_mission(
    user_id: str,
    skills: Optional[List[str]] = None,
    *,
    source: str = "learning",
) -> Optional[RepairMission]:
    """Create or reuse an owned repair mission for the first canonical skill.

    Unknown labels are quarantined by returning ``None``; they are never turned
    into a fake skill row or a click-only mission.
    """
    requested = [str(skill).strip() for skill in (skills or []) if str(skill).strip()]
    if not requested:
        return None

    async with get_session_factory()() as session:
        skill = None
        for label in requested:
            skill = (
                await session.execute(select(Skill).where(Skill.name == label))
            ).scalar_one_or_none()
            if skill is None:
                skill = (
                    await session.execute(select(Skill).where(Skill.topic == label).limit(1))
                ).scalar_one_or_none()
            if skill is not None:
                break
        if skill is None:
            return None

        uid = UUID(str(user_id))
        repo = RepairMissionRepository(session)
        existing = await repo.get_open_by_user_and_skill(uid, skill.id)
        if existing is not None:
            return existing

        mission = await repo.create({
            "user_id": uid,
            "skill_id": skill.id,
            "title": f"Repair {skill.name}",
            "description": (
                f"Rebuild {skill.name} through guided practice and an independent retest. "
                f"Opened from {source}."
            ),
            "status": "open",
            "tier": "repair",
            "estimated_minutes": 15,
        })
        await session.commit()
        return mission


def _find_quizzes_for_skills(skills: List[str]) -> List[dict]:
    """Content lookup is asynchronous and release-gated; callers use the route API."""
    return []
