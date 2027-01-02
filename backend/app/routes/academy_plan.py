"""Academy roadmap adapter over the canonical study horizon."""
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException

from app.middleware.auth import get_current_user


router = APIRouter(prefix="/api/v1/academy/plan", tags=["academy-plan"])


def _academy_horizon_view(horizon: Dict[str, Any]) -> Dict[str, Any]:
    """Adapt the canonical study horizon for the Academy roadmap card."""
    tracker = horizon.get("tracker") or {}
    curriculum = []
    status_labels = {
        "mastered": "strong",
        "developing": "developing",
        "learning": "beginner",
        "unmeasured": "not_assessed",
    }
    for domain in tracker.get("domains", []):
        for skill in domain.get("skills", []):
            blockers = skill.get("unmet_prerequisites") or []
            reasons = []
            if skill.get("status") == "unmeasured":
                reasons.append("No independent skill evidence has been recorded yet.")
            if blockers:
                reasons.append("Prerequisites to revisit: " + ", ".join(blockers))
            if skill.get("review_due"):
                reasons.append("A spaced retrieval review is due.")
            if skill.get("repair_open"):
                reasons.append("An evidence-linked repair is open.")
            inventory = skill.get("inventory_status")
            if inventory == "no_release":
                reasons.append("No released activity is currently available for this skill.")
            curriculum.append({
                "domain": skill.get("skill_id"),
                "title": str(skill.get("skill_id", "Skill")).replace(".", " · ").replace("_", " ").title(),
                "skill_level": status_labels.get(skill.get("status"), "not_assessed"),
                "reason": " ".join(reasons) or "Tracked from canonical mastery evidence and released activity inventory.",
                "prerequisite_status": "needs_foundation" if blockers else None,
                "independent_count": skill.get("independent_count", 0),
                "inventory_status": inventory,
            })

    pathway = horizon.get("pathway") or {}
    return {
        "target_role": pathway.get("goal", "learning"),
        "target_company_count": int(pathway.get("target_count", 0) or 0),
        "weekly_minutes": int(pathway.get("weekly_minutes", 0) or 0),
        "curriculum": curriculum,
        "curriculum_summary": tracker.get("summary") or {},
        "personalization_note": (
            "Priorities use saved study preferences, canonical evidence, prerequisites, and released activity inventory. "
            "This view is a progress projection, not a completion record."
        ),
        "as_of": horizon.get("as_of"),
    }


@router.get("")
async def get_personalized_plan(user=Depends(get_current_user)):
    """Return the canonical study horizon in the Academy roadmap view."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")
    from app.routes.study import get_study_horizon

    horizon = await get_study_horizon({"id": str(uid)})
    return {"success": True, "plan": _academy_horizon_view(horizon), "source": "study_horizon"}
