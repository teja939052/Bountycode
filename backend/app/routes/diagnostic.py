"""Read-only compatibility projections of the canonical Study journey.

The old manifest-derived zero scores and invented learning paths are not
evidence. Both diagnostic and adaptive URLs share these handlers.
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from app.middleware.auth import get_current_user
from app.routes import study

router = APIRouter(prefix="/api/v1/diagnostic", tags=["diagnostic"])


async def _tracker(user):
    horizon = await study.get_study_horizon(user=user)
    return horizon["tracker"]


def _skill_rows(tracker):
    return [dict(row, domain=group["domain"]) for group in tracker["domains"]
            for row in group["skills"]]


def _envelope(user, data):
    # Preserve legacy top-level fields as well as the legacy UI's data envelope.
    return {"success": True, "user_id": user["id"], **data, "data": data,
            "source": "canonical_study"}


@router.get("/skills")
async def get_skill_assessment(user=Depends(get_current_user)):
    tracker = await _tracker(user)
    skills = {row["skill_id"]: {**row, "id": row["skill_id"],
              "name": row["skill_id"], "score": None} for row in _skill_rows(tracker)}
    return _envelope(user, {"skills": skills, "total": len(skills),
                          "summary": tracker["summary"], "scope": "selected_study_scope"})


@router.get("/weak-areas")
async def get_weak_areas(user=Depends(get_current_user)):
    tracker = await _tracker(user)
    # Do not turn missing coverage or a new learner into a low skill score.
    weak = [{"skill_id": row["skill_id"], "name": row["skill_id"],
             "domain": row["domain"], "score": None, "status": row["status"],
             "repair_open": row["repair_open"], "review_due": row["review_due"]}
            for row in _skill_rows(tracker)
            if row["status"] == "developing" or row["repair_open"] or row["review_due"]]
    return {"success": True, "user_id": user["id"], "weak_areas": weak,
            "count": len(weak), "data": weak, "source": "canonical_study"}


@router.get("/daily-plan")
async def get_daily_plan(force: bool = False, user=Depends(get_current_user)):
    # Recompute via the same canonical planner; force never bypasses eligibility.
    plan = (await study.get_study_today(user=user, budget_minutes=None))["data"]
    return _envelope(user, plan)


@router.get("/recommendations")
async def get_recommendations(user=Depends(get_current_user)):
    plan = (await study.get_study_today(user=user, budget_minutes=None))["data"]
    return _envelope(user, {"recommendations": plan["missions"],
                          "status": plan["status"], "next_action_id": plan["next_action_id"]})


@router.get("/learning-path")
async def get_learning_path(company: Optional[str] = None, user=Depends(get_current_user)):
    if company:
        raise HTTPException(422, detail="Select a configured company and role in company preparation")
    horizon = await study.get_study_horizon(user=user)
    return _envelope(user, {"horizon": horizon, "path": _skill_rows(horizon["tracker"]),
                          "scope": "selected_study_scope"})


@router.get("/readiness")
async def get_readiness(company: Optional[str] = None, user=Depends(get_current_user)):
    if company:
        # The legacy endpoint cannot specify a role, so it must not silently
        # substitute general evidence as company-specific readiness.
        raise HTTPException(422, detail="Select a configured company and role in company preparation")
    tracker = await _tracker(user)
    payload = {
        "company": None, "overall_readiness": None, "score": None,
        "readiness_level": "not_assessed", "coverage": tracker["summary"],
        "skills": _skill_rows(tracker),
        "note": "Learning evidence coverage is not interview readiness or a hiring prediction.",
    }
    return {**_envelope(user, payload), "data": None}


@router.post("/activity")
async def record_activity(activity: study.ActivityRecord, user=Depends(get_current_user)):
    # Canonical route checks the owned stored attempt; no duplicate evidence.
    return await study.record_study_activity(activity, user=user)
