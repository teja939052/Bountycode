"""Read owned PostgreSQL repair obligations. Never accept click-only completion."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from pydantic import BaseModel, Field
from app.middleware.auth import get_current_user
from app.database import get_session
from app.models.learning import RepairMission, Skill

router = APIRouter(prefix="/api/v1/repair", tags=["repair"])


@router.get("/missions")
async def list_repair_missions(user=Depends(get_current_user), session=Depends(get_session)):
    uid = UUID(str(user["id"]))
    rows = (await session.execute(
        select(RepairMission, Skill.name).join(Skill, Skill.id == RepairMission.skill_id)
        .where(RepairMission.user_id == uid, RepairMission.status.in_(["open", "in_progress"]))
        .order_by(RepairMission.created_at, RepairMission.id)
    )).all()
    return {"missions": [
        {"mission_id": str(m.id), "skill_id": name, "title": m.title,
         "description": m.description, "status": m.status, "tier": m.tier,
         "estimated_minutes": m.estimated_minutes}
        for m, name in rows
    ], "verified_retest_enabled": False, "cognitive_protocol_supported": True}


@router.post("/missions/{mission_id}/follow-up")
async def start_repair_followup(mission_id: UUID, user=Depends(get_current_user), session=Depends(get_session)):
    """Start or resume a fresh independent check linked to an owned repair obligation.

    This is evidence of a follow-up, not a repair-specific misconception retest
    or authorization to close the mission.
    """
    from app.services import released_assessment
    uid = UUID(str(user["id"]))
    skill_name = (await session.execute(
        select(Skill.name).join(RepairMission, RepairMission.skill_id == Skill.id)
        .where(RepairMission.id == mission_id, RepairMission.user_id == uid,
               RepairMission.status.in_(["open", "in_progress"]))
    )).scalar_one_or_none()
    if skill_name is None:
        owned_mission = (await session.execute(
            select(RepairMission.id).where(
                RepairMission.id == mission_id,
                RepairMission.user_id == uid,
            )
        )).scalar_one_or_none()
        if owned_mission is not None:
            raise HTTPException(409, "Repair mission is no longer open")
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
