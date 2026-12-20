"""Read-only handoff from formative teaching to authoritative learning services.

This service never creates evidence, schedules a next action, or closes repair
missions. All independent assessment attempts use released_assessment.
"""
from uuid import UUID
from sqlalchemy import select
from app.models.learning import Skill, LearnerSkillState, RepairMission
from app.services.skill_taxonomy import is_canonical
from app.services import released_assessment


async def read_context(session, uid: UUID, skill_id: str | None, *, released: bool, lesson_id: str | None = None):
    context = {"skill_id": skill_id, "status": "preview_only" if not released else "unmapped",
               "assessment_available": 0, "concept_assessment_available": 0, "mastery": None, "open_repair_count": 0}
    if not released or not isinstance(skill_id, str) or not is_canonical(skill_id):
        return context
    skill = (await session.execute(select(Skill).where(
        Skill.name == skill_id, Skill.is_active.is_(True)
    ))).scalar_one_or_none()
    if skill is None:
        context["status"] = "skill_not_installed"
        return context
    state = (await session.execute(select(LearnerSkillState).where(
        LearnerSkillState.user_id == uid, LearnerSkillState.skill_id == skill.id
    ))).scalar_one_or_none()
    repairs = (await session.execute(select(RepairMission.id).where(
        RepairMission.user_id == uid, RepairMission.skill_id == skill.id,
        RepairMission.status.in_(["open", "in_progress"])
    ))).scalars().all()
    available = await released_assessment.catalog(session, uid, skill_id=skill_id)
    count = next((entry["available"] for entry in available if entry["skill_id"] == skill_id), 0)
    exact = await released_assessment.catalog(session, uid, skill_id=skill_id, lesson_id=lesson_id) if lesson_id is not None else []
    concept_count = next((entry["available"] for entry in exact if entry["skill_id"] == skill_id), 0)
    context["concept_assessment_available"] = concept_count
    context.update(status="available" if count or concept_count else "no_released_check",
                   assessment_available=count, open_repair_count=len(repairs))
    if state is not None:
        context["mastery"] = {"level": state.mastery_level, "recorded_attempts": state.total_attempts}
    return context
