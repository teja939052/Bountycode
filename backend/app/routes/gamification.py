"""Gamification routes — PostgreSQL-backed, no MongoDB."""
from fastapi import APIRouter, Depends, HTTPException, Query
from app.middleware.auth import get_current_user
from app.database import get_session
from sqlalchemy import select
from uuid import UUID
from app.models.gamification import Badge, GamificationProfile
from app.models.identity import User
from app.services.gamification_core import normalize_badge_ids
from app.services.skill_assessment import (
    get_readiness_score,
    get_skill_graph,
    get_weak_areas,
)

router = APIRouter(prefix="/api/v1/gamification", tags=["gamification"])


@router.get("/profile")
async def get_gamification_profile(user=Depends(get_current_user), session=Depends(get_session)):
    """Get user's gamification profile."""
    profile = await session.get(GamificationProfile, UUID(user["id"]))
    if profile is None:
        return {"user_id": user["id"], "xp": 0, "level": 1, "coins": 0, "stars": 0, "streak": 0, "badges": [], "has_profile": False}
    return {"user_id":user["id"],"xp":profile.xp,"level":profile.level,"coins":profile.coins,
            "stars":profile.stars,"streak":profile.streak,"badges":normalize_badge_ids(profile.badges),"has_profile":True}


@router.get("/leaderboard")
async def get_leaderboard(user=Depends(get_current_user), session=Depends(get_session)):
    """Read the server-authoritative XP leaderboard without exposing PII."""
    rows = (
        await session.execute(
            select(GamificationProfile, User.name)
            .join(User, User.id == GamificationProfile.user_id)
            .order_by(GamificationProfile.xp.desc(), GamificationProfile.updated_at.asc())
            .limit(50)
        )
    ).all()
    leaderboard = [
        {
            "rank": index,
            "user_id": str(profile.user_id),
            "name": name or "Learner",
            "xp": profile.xp,
            "level": profile.level,
            "streak": profile.streak,
        }
        for index, (profile, name) in enumerate(rows, start=1)
    ]
    return {"leaderboard": leaderboard, "total": len(leaderboard)}

@router.get("/badges")
async def get_badges(user=Depends(get_current_user), session=Depends(get_session)):
    """Read the active catalogue and the canonical profile's earned badge IDs."""
    profile = await session.get(GamificationProfile, UUID(user["id"]))
    earned = set(normalize_badge_ids(profile.badges)) if profile else set()
    rows = (await session.execute(select(Badge).where(Badge.is_active.is_(True)).order_by(Badge.badge_id))).scalars().all()
    badges = [{"id": row.badge_id, "name": row.name, "description": row.description,
               "earned": row.badge_id in earned} for row in rows]
    known = {row.badge_id for row in rows}
    badges.extend({"id": badge_id, "name": badge_id.replace("_", " ").title(),
                   "description": None, "earned": True} for badge_id in sorted(earned - known))
    return {"badges": badges}


def _skill_graph_projection(graph: dict) -> dict:
    """Adapt the canonical skill graph to the existing frontend contract."""
    categories: dict[str, dict] = {}
    for skill in graph.get("skills", []):
        category_id = str(skill.get("topic") or skill.get("domain") or "general").lower().replace(" ", "_")
        category = categories.setdefault(
            category_id,
            {"name": skill.get("topic") or skill.get("domain") or "General", "score": 0.0, "skills": {}},
        )
        probability = float(skill.get("mastery_probability", 0) or 0)
        category["skills"][str(skill.get("name") or skill.get("skill_id"))] = {
            "score": probability,
            "attempts": int(skill.get("total_attempts", 0) or 0),
            "last_practiced": skill.get("last_practiced"),
        }

    for category in categories.values():
        values = [item["score"] for item in category["skills"].values()]
        category["score"] = sum(values) / len(values) if values else 0.0

    return {
        "user_id": graph.get("user_id"),
        "categories": categories,
        "overall_score": (
            sum(item["mastery_probability"] for item in graph.get("skills", []))
            / len(graph["skills"])
            if graph.get("skills")
            else 0.0
        ),
        "skills": graph.get("skills", []),
        "mastered": graph.get("mastered", 0),
        "developing": graph.get("developing", 0),
        "not_assessed": graph.get("not_assessed", 0),
    }


@router.get("/skills")
async def get_skill_graph_route(user=Depends(get_current_user)):
    """Return the canonical learner skill graph for legacy UI consumers."""
    return _skill_graph_projection(await get_skill_graph(user["id"]))


@router.get("/skills/weak")
async def get_weak_skill_areas(
    top_n: int = Query(5, ge=1, le=20),
    user=Depends(get_current_user),
):
    """Return weak skills from the canonical evidence-backed graph."""
    result = await get_weak_areas(user["id"])
    return result.get("weak_areas", [])[:top_n]


@router.get("/skills/readiness")
async def get_skill_readiness(user=Depends(get_current_user)):
    """Expose the canonical readiness projection at the legacy UI path."""
    result = await get_readiness_score(user["id"])
    category_values: dict[str, list[float]] = {}
    for skill in result.get("skills", []):
        topic = str(skill.get("topic") or skill.get("name") or "general").lower().replace(" ", "_")
        category_values.setdefault(topic, []).append(float(skill.get("score", 0) or 0))
    category_scores = {
        topic: round(sum(values) / len(values), 1)
        for topic, values in category_values.items()
        if values
    }
    recommendations = [
        {
            "category": item.get("name", "skill"),
            "current_score": item.get("score", 0),
            "priority": "high" if item.get("status") == "insufficient_evidence" else "medium",
            "message": "Complete an independent check for this skill." if item.get("status") == "insufficient_evidence" else "Use the next repair or retrieval activity for this skill.",
        }
        for item in result.get("weak_skills", [])[:5]
    ]
    return {
        **result,
        "score": result.get("overall_readiness", 0),
        "category_scores": category_scores,
        "categories": {
            topic: {"score": score, "weight": 0.0}
            for topic, score in category_scores.items()
        },
        "weak_areas_count": len(result.get("weak_skills", [])),
        "strong_domains_count": len(result.get("strong_skills", [])),
        "recommendations": recommendations,
    }
