"""Read-only handoff from formative teaching to authoritative learning services.

This service never creates evidence, schedules a next action, or closes repair
missions. All independent assessment attempts use released_assessment.  The
``next_action`` value is only a projection of already-persisted obligations;
it does not replace the daily planner or make a mastery decision.
"""
from datetime import datetime, timezone
from uuid import UUID
from sqlalchemy import select
from app.models.learning import ReviewCard, Skill, LearnerSkillState, RepairMission
from app.services.skill_taxonomy import is_canonical
from app.services import released_assessment


async def read_context(session, uid: UUID, skill_id: str | None, *, released: bool):
    context = {"skill_id": skill_id, "status": "preview_only" if not released else "unmapped",
               "assessment_available": 0, "mastery": None, "open_repair_count": 0,
               "revision": None, "next_action": None}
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
    repairs = (await session.execute(select(RepairMission).where(
        RepairMission.user_id == uid, RepairMission.skill_id == skill.id,
        RepairMission.status.in_(["open", "in_progress"])
    ).order_by(RepairMission.created_at, RepairMission.id))).scalars().all()
    revision = (await session.execute(select(ReviewCard).where(
        ReviewCard.user_id == uid, ReviewCard.problem_id == str(skill.id)
    ).order_by(ReviewCard.next_review, ReviewCard.id))).scalars().first()
    available = await released_assessment.catalog(session, uid, skill_id=skill_id)
    count = next((entry["available"] for entry in available if entry["skill_id"] == skill_id), 0)
    context.update(status="available" if count else "no_released_check",
                   assessment_available=count, open_repair_count=len(repairs))
    if state is not None:
        context["mastery"] = {"level": state.mastery_level, "recorded_attempts": state.total_attempts}
    if revision is not None:
        due = revision.next_review <= datetime.now(timezone.utc)
        context["revision"] = {
            "scheduled": True,
            "due": due,
            "next_review": revision.next_review.isoformat(),
            "repetitions": revision.repetitions,
        }
    if repairs:
        context["next_action"] = {
            "type": "repair",
            "skill_id": skill_id,
            "mission_id": str(repairs[0].id),
            "reason": "Complete the targeted repair before another independent assessment.",
        }
    elif count:
        context["next_action"] = {
            "type": "prove",
            "skill_id": skill_id,
            "reason": "Complete a fresh independent assessment to add evidence.",
        }
    elif revision is not None:
        context["next_action"] = {
            "type": "retain",
            "skill_id": skill_id,
            "reason": "Review this skill on its persisted spaced-repetition schedule.",
        }
    return context
