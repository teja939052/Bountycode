"""Journey routes — today's plan and personalized roadmap."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

from app.middleware.auth import get_current_user
from app.content.curriculum_manifest import CURRICULUM_MANIFEST


router = APIRouter(prefix="/api/v1/journey", tags=["journey"])


@router.get("/today")
async def get_today(user=Depends(get_current_user)):
    """Get today's personalized learning plan."""
    skills = {}
    for domain in CURRICULUM_MANIFEST.domains:
        for topic in domain.topics:
            for skill in topic.atomic_skills:
                skills[skill.id] = {
                    "id": skill.id,
                    "name": skill.atomic_skill,
                    "domain": skill.domain,
                    "topic": topic.id,
                    "concept": skill.concept,
                    "score": 0,
                    "mastery_level": "not_assessed",
                    "status": skill.status,
                }

    # Build today's plan from weak skills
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
            "question_id": None,
            "to": "/academy",
        })

    return {
        "user_id": user["id"],
        "date": "2026-11-30",
        "missions": missions,
        "total_estimated_minutes": sum(m["estimated_minutes"] for m in missions),
        "total_skills": len(skills),
        "completed_skills": sum(1 for s in skills.values() if s.get("score", 0) >= 70),
    }


@router.get("/roadmap")
async def get_roadmap(company: str = None, user=Depends(get_current_user)):
    """Get personalized learning roadmap."""
    skills = {}
    for domain in CURRICULUM_MANIFEST.domains:
        for topic in domain.topics:
            for skill in topic.atomic_skills:
                skills[skill.id] = {
                    "id": skill.id,
                    "name": skill.atomic_skill,
                    "domain": skill.domain,
                    "topic": topic.id,
                    "concept": skill.concept,
                    "score": 0,
                    "mastery_level": "not_assessed",
                    "status": skill.status,
                }

    path = []
    for domain in CURRICULUM_MANIFEST.domains:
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
