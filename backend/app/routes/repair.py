"""Read owned PostgreSQL repair obligations. Never accept click-only completion."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from pydantic import BaseModel, Field
from app.middleware.auth import get_current_user
from app.database import get_session
from app.models.learning import RepairMission, Skill, LearningSession

router = APIRouter(prefix="/api/v1/repair", tags=["repair"])


@router.get("/missions")
async def list_repair_missions(user=Depends(get_current_user), session=Depends(get_session)):
    uid = UUID(str(user["id"]))
    rows = (await session.execute(
        select(RepairMission, Skill.name).join(Skill, Skill.id == RepairMission.skill_id)
        .where(RepairMission.user_id == uid, RepairMission.status.in_(["open", "in_progress"]))
        .order_by(RepairMission.created_at, RepairMission.id)
    )).all()
    from app.services.released_assessment import targeted_repair_catalog, cognitive_missions, STATE
    available = {item["mission_id"]: item for item in await targeted_repair_catalog(session, uid)}
    cognitive_owned = await cognitive_missions(session, uid)
    completed = (await session.execute(select(LearningSession).where(
        LearningSession.user_id == uid, LearningSession.state == STATE,
        LearningSession.completed.is_(True)))).scalars().all()
    resolutions = {}
    for row in completed:
        context = row.simulation_states or {}
        result = (row.step_results or {}).get("result") or {}
        if context.get("repair_phase") == "transfer" and context.get("repair_mission_id"):
            resolutions.setdefault(context["repair_mission_id"], []).append({
                "misconception_id": context.get("misconception_id"),
                "verified": result.get("repair_resolution_verified") is True,
            })
    return {"missions": [
        {"mission_id": str(m.id), "skill_id": name, "title": m.title,
         "description": m.description, "status": m.status, "tier": m.tier,
         "estimated_minutes": m.estimated_minutes,
         "targeted_phase": available.get(str(m.id), {}).get("phase"),
         "cognitive_active": str(m.id) in cognitive_owned,
         "targeted_resolutions": resolutions.get(str(m.id), [])}
        for m, name in rows
    ], "verified_retest_enabled": any(item["phase"] == "transfer" for item in available.values()), "cognitive_protocol_supported": True}


@router.post("/missions/{mission_id}/follow-up")
async def start_repair_followup(mission_id: UUID, user=Depends(get_current_user), session=Depends(get_session)):
    """Start or resume a fresh independent check linked to an owned repair obligation.

    If a confirmed misconception has released targeted content, start its guided
    repair or unseen transfer. A generic check never closes a broad repair mission.
    """
    from app.services import released_assessment
    uid = UUID(str(user["id"]))
    skill_name = (await session.execute(
        select(Skill.name).join(RepairMission, RepairMission.skill_id == Skill.id)
        .where(RepairMission.id == mission_id, RepairMission.user_id == uid,
               RepairMission.status.in_(["open", "in_progress"]))
    )).scalar_one_or_none()
    if skill_name is None:
        raise HTTPException(404, "Open repair mission not found")
    return await released_assessment.start(session, uid, skill_name, repair_mission_id=mission_id)


@router.post("/missions/{mission_id}/complete")
async def complete_repair_mission(mission_id: UUID, user=Depends(get_current_user), session=Depends(get_session)):
    mission = (await session.execute(select(RepairMission).where(
        RepairMission.id == mission_id, RepairMission.user_id == UUID(str(user["id"]))
    ))).scalar_one_or_none()
    if mission is None:
        raise HTTPException(404, "Repair mission not found")
    # Canonical learning evidence owns verified repair transitions.
    raise HTTPException(409, "Repair completion requires a verified retest; direct completion is disabled")


class CognitiveRepairAnswer(BaseModel):
    operation_id: UUID
    encounter_id: UUID
    option_id: str = Field(min_length=1,max_length=2)
    version: str = Field(min_length=1,max_length=100)


@router.post("/missions/{mission_id}/cognitive/advance")
async def advance_cognitive_repair(mission_id: UUID,user=Depends(get_current_user),session=Depends(get_session)):
    from app.services.cognitive_repair_runtime import advance
    return await advance(session,UUID(str(user["id"])),mission_id)


@router.post("/missions/{mission_id}/cognitive/answer")
async def answer_cognitive_repair(mission_id: UUID,body:CognitiveRepairAnswer,user=Depends(get_current_user),session=Depends(get_session)):
    from app.services.cognitive_repair_runtime import answer
    return await answer(session,UUID(str(user["id"])),mission_id,body.operation_id,body.encounter_id,body.option_id,body.version)
