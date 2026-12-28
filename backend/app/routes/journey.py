"""Journey routes — today's plan and personalized roadmap.

Uses Session 2 intelligence services: daily planner, skill assessment,
and adaptive learning. Session 1 owns the curriculum content; Session 2
owns the personalized sequencing and presentation.
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any

from app.middleware.auth import get_current_user
from app.services.daily_planner import get_daily_plan
from app.services.skill_assessment import get_user_skills, get_readiness_score
from app.services.adaptive_learning import get_next_action as select_next_action

router = APIRouter(prefix="/api/v1/journey", tags=["journey"])


@router.get("/state")
async def get_journey_state(user=Depends(get_current_user)):
    """Get the complete journey state for a user.

    Includes today's plan, skill assessment, readiness, and next action.
    This is the single entry point for the Journey page.
    """
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    # Today's plan
    today = await get_daily_plan(str(uid))

    # Skill assessment
    skills = await get_user_skills(str(uid))

    # Readiness
    readiness = await get_readiness_score(str(uid))

    # Determine next action from today's plan
    next_action = today.get("next_action")

    return {
        "user_id": str(uid),
        "today": today,
        "skills": skills,
        "readiness": readiness,
        "next_action": next_action,
        "next_action_contract": today.get("next_action_contract"),
        "total_skills": len(skills),
        "mastered_skills": sum(1 for s in skills if s.get("mastery_probability", 0) >= 0.80),
        "assessed_skills": sum(1 for s in skills if s.get("status") != "insufficient_evidence"),
    }


@router.get("/today")
async def get_journey_today(user=Depends(get_current_user)):
    """Get today's personalized learning plan (alias for /api/v1/study/today)."""
    from app.routes.study import get_study_today
    return await get_study_today(user)


@router.get("/roadmap")
async def get_roadmap(company: Optional[str] = None, user=Depends(get_current_user)):
    """Get personalized learning roadmap based on BKT mastery.

    Uses real skill data from the learner state, not stubbed scores.
    """
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    skills = await get_user_skills(str(uid))

    roadmap = []
    for s in skills:
        roadmap.append({
            "skill_id": s["skill_id"],
            "skill_name": s["name"],
            "domain": s.get("topic", ""),
            "topic": s.get("topic", ""),
            "current_score": round(s.get("mastery_probability", 0) * 100, 1),
            "target_score": 80,
            "status": "mastered" if s.get("mastery_probability", 0) >= 0.80
                       else ("developing" if s.get("mastery_probability", 0) >= 0.30
                            else ("assessed" if s.get("status") != "insufficient_evidence"
                                 else "not_started")),
            "mastery_probability": s.get("mastery_probability", 0),
            "distinct_questions": s.get("distinct_questions", 0),
            "total_attempts": s.get("total_attempts", 0),
        })

    roadmap.sort(key=lambda x: x["current_score"])

    return {
        "user_id": str(uid),
        "company": company,
        "total_skills": len(roadmap),
        "mastered": sum(1 for s in roadmap if s["status"] == "mastered"),
        "developing": sum(1 for s in roadmap if s["status"] == "developing"),
        "not_started": sum(1 for s in roadmap if s["status"] == "not_started"),
        "roadmap": roadmap,
    }


@router.get("/next-action")
async def get_next_action(
    target_skill_id: Optional[str] = None,
    time_budget_minutes: float = 30.0,
    user=Depends(get_current_user),
):
    """Get the canonical next action for the student journey.

    With no target skill, this returns the same planner-owned contract used by
    ``/state`` and ``/study/today``.  The target-skill form remains compatible
    with the older BKT/prerequisite response and adds that same contract as a
    projection, so callers have one stable action shape.
    """
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    today = await get_daily_plan(str(uid))
    contract = today.get("next_action_contract")
    if not target_skill_id:
        return {
            "success": True,
            "user_id": str(uid),
            "next_action": contract,
            "source": "daily_planner",
            "date": today.get("date"),
        }

    result = await select_next_action(str(uid), target_skill_id, time_budget_minutes)
    return {
        **result,
        "next_action_contract": contract,
        "contract_source": "daily_planner",
    }
