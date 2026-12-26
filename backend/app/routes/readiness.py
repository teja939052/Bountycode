from fastapi import APIRouter, Depends, HTTPException

from app.middleware.auth import get_current_user
from app.services.skill_assessment import get_readiness_score
from app.services.observability import record_event

router = APIRouter(prefix="/api/v1/readiness", tags=["readiness"])


@router.get("/score")
async def score(user=Depends(get_current_user)):
    """Return the learner's readiness score with components, drivers, and
    evidence-backed blockers + next action from the deterministic readiness
    engine."""
    result = await get_readiness_score(user["id"])
    result["readiness_score"] = result.get("overall_readiness", 0)

    # Record readiness view for funnel observability.
    try:
        await record_event(user["id"], "readiness_viewed", {"overall_readiness": result.get("readiness_score") or result.get("overall_readiness")})
    except Exception:
        pass
    return result
