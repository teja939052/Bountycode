"""Diagnostic routes — adaptive skill assessment using curriculum manifest."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

from app.middleware.auth import get_current_user
from app.content.curriculum_manifest import CURRICULUM_MANIFEST


router = APIRouter(prefix="/api/v1/diagnostic", tags=["diagnostic"])


class DiagnosticAnswer(BaseModel):
    question_id: str
    skill_id: str
    correct: bool
    confidence: float = 0.5
    time_spent_seconds: int = 0


class DiagnosticSubmit(BaseModel):
    results: List[DiagnosticAnswer]


@router.get("/skills")
async def get_skill_assessment(user=Depends(get_current_user)):
    """Get comprehensive skill assessment across all domains."""
    # Build skills from curriculum manifest
    skills = {}
    for domain in CURRICULUM_MANIFEST.domains:
        for topic in domain.topics:
            for skill in topic.atomic_skills:
                skills[skill.id] = {
                    "id": skill.id,
                    "name": skill.atomic_skill,
                    "domain": skill.domain,
                    "topic": skill.topic,
                    "concept": skill.concept,
                    "score": 0,
                    "mastery_level": "not_assessed",
                    "status": skill.status,
                }
    return {"user_id": user["id"], "skills": skills, "total": len(skills)}


@router.get("/weak-areas")
async def get_weak_areas(user=Depends(get_current_user)):
    """Detect weakest skill domains with recommendations."""
    skills_result = await get_skill_assessment(user)
    skills = skills_result.get("skills", {})
    weak = [
        {
            "skill_id": sid,
            "name": s.get("name", sid),
            "domain": s.get("domain", ""),
            "score": s.get("score", 0),
            "priority": "high" if s.get("score", 0) < 40 else "medium" if s.get("score", 0) < 70 else "low",
        }
        for sid, s in skills.items()
        if s.get("score", 0) < 70
    ]
    weak.sort(key=lambda x: x["score"])
    return {"user_id": user["id"], "weak_areas": weak, "count": len(weak)}


@router.get("/daily-plan")
async def get_daily_plan(force: bool = False, user=Depends(get_current_user)):
    """Get personalized daily learning plan."""
    skills_result = await get_skill_assessment(user)
    skills = skills_result.get("skills", {})

    # Build daily plan from weak areas
    weak_skills = [
        (sid, s) for sid, s in skills.items()
        if s.get("score", 0) < 70
    ]
    weak_skills.sort(key=lambda x: x[1].get("score", 0))

    missions = []
    for sid, skill in weak_skills[:5]:
        missions.append({
            "id": f"mission_{sid}",
            "type": "lesson",
            "title": f"Master {skill.get('name', sid)}",
            "description": f"Improve your {skill.get('concept', 'skill')} understanding",
            "reason": f"Current score: {skill.get('score', 0)}% - needs improvement",
            "estimated_minutes": 25,
            "skill_id": sid,
            "question_id": sid,
            "to": f"/lab/{sid}",
        })

    if not missions:
        missions.append({
            "id": "mission_review",
            "type": "review",
            "title": "Review strong skills",
            "description": "Maintain your mastery through spaced repetition",
            "reason": "All core skills are above 70% - time for review",
            "estimated_minutes": 15,
            "skill_id": None,
            "to": "/academy",
        })

    return {
        "user_id": user["id"],
        "date": "2026-11-30",
        "missions": missions,
        "total_estimated_minutes": sum(m["estimated_minutes"] for m in missions),
    }


@router.get("/learning-path")
async def get_learning_path(company: Optional[str] = None, user=Depends(get_current_user)):
    """Generate a multi-week structured learning path."""
    skills_result = await get_skill_assessment(user)
    skills = skills_result.get("skills", {})

    path = []
    for domain in CURRICULUM_MANIFEST.domains:
        domain_skills = [
            s for s in domain.topics
            for atomic in s.atomic_skills
        ]
        for topic in domain.topics:
            for skill in topic.atomic_skills:
                current_score = skills.get(skill.id, {}).get("score", 0)
                path.append({
                    "skill_id": skill.id,
                    "skill_name": skill.atomic_skill,
                    "domain": domain.id,
                    "topic": topic.id,
                    "concept": skill.concept,
                    "current_score": current_score,
                    "target_score": 70,
                    "estimated_minutes": skill.estimated_minutes,
                    "prerequisites": skill.prerequisite_skills,
                    "status": "completed" if current_score >= 70 else ("in_progress" if current_score > 0 else "not_started"),
                    "pattern_family": skill.pattern_family,
                    "misconceptions": skill.misconceptions,
                })

    return {
        "user_id": user["id"],
        "company": company,
        "total_skills": len(path),
        "completed": sum(1 for s in path if s["status"] == "completed"),
        "in_progress": sum(1 for s in path if s["status"] == "in_progress"),
        "not_started": sum(1 for s in path if s["status"] == "not_started"),
        "path": path,
    }


@router.get("/readiness")
async def get_readiness(company: Optional[str] = None, user=Depends(get_current_user)):
    """Calculate interview readiness score."""
    skills_result = await get_skill_assessment(user)
    skills = skills_result.get("skills", {})

    if not skills:
        return {
            "user_id": user["id"],
            "overall_readiness": 0,
            "readiness_level": "not_assessed",
            "company": company,
            "skills": [],
        }

    scores = [s.get("score", 0) for s in skills.values()]
    overall = sum(scores) / len(scores) if scores else 0

    if overall >= 75:
        level = "ready"
    elif overall >= 50:
        level = "developing"
    elif overall >= 25:
        level = "beginner"
    else:
        level = "not_assessed"

    return {
        "user_id": user["id"],
        "overall_readiness": round(overall, 1),
        "readiness_level": level,
        "company": company,
        "skills": [
            {"skill_id": sid, "score": s.get("score", 0), "mastery_level": s.get("mastery_level", "not_assessed")}
            for sid, s in skills.items()
        ],
    }


@router.post("/activity")
async def record_activity(activity: dict, user=Depends(get_current_user)):
    """Record a learning activity event."""
    return {
        "user_id": user["id"],
        "activity": activity,
        "recorded": True,
        "evidence_id": f"ev_{user['id']}_{activity.get('activity_type', 'unknown')}",
    }
