"""Compatibility views over the canonical learner-state and planning services."""
from fastapi import APIRouter, Depends
from app.middleware.auth import get_current_user
from app.content.curriculum_manifest import CURRICULUM_MANIFEST
from app.services import daily_planner, skill_assessment

router = APIRouter(prefix="/api/v1/adaptive", tags=["adaptive"])


@router.get("/skills")
@router.get("/skill-assessment")
async def get_skill_assessment(user=Depends(get_current_user)):
    uid = str(user["id"])
    # Database canonical skill names are curriculum IDs; UUIDs are not labels.
    observed = {s["name"]: s for s in await skill_assessment.get_user_skills(uid)}
    skills = {}
    for domain in CURRICULUM_MANIFEST.domains:
        for topic in domain.topics:
            for skill in topic.atomic_skills:
                state = observed.get(skill.id)
                assessed = bool(state and state["status"] != "insufficient_evidence")
                skills[skill.id] = {
                    "id": skill.id, "name": skill.atomic_skill, "domain": skill.domain,
                    "topic": skill.topic, "concept": skill.concept,
                    "score": round(state["mastery_probability"] * 100, 1) if assessed else 0,
                    "mastery_level": state["mastery_level"] if assessed else "not_assessed",
                    "status": state["status"] if state else "insufficient_evidence",
                    "mastery_verified": bool(assessed and state["mastery_level"] == "level_5"),
                    "content_status": skill.status,
                    "distinct_questions": state["distinct_questions"] if state else 0,
                    "assessed": assessed,
                }
    return {"user_id":uid, "skills":skills, "total":len(skills),
            "assessed_skills":sum(s["assessed"] for s in skills.values())}


@router.get("/weak-areas")
async def get_weak_areas(user=Depends(get_current_user)):
    # Do not label a learner weak simply because a skill has no evidence.
    result = await get_skill_assessment(user)
    weak = [{"skill_id":sid, **s, "priority":"high" if s["score"] < 30 else "medium"}
            for sid,s in result["skills"].items() if s["assessed"] and s["score"] < 60]
    weak.sort(key=lambda s:s["score"])
    return {"user_id":result["user_id"],"weak_areas":weak,"count":len(weak)}


@router.get("/recommendations")
async def recommendations(user=Depends(get_current_user)):
    # Canonical planner owns next-action selection, not a second ranking algorithm.
    plan = await daily_planner.get_daily_plan(str(user["id"]))
    return {"user_id":str(user["id"]), "recommendations":plan["missions"],
            "status":plan["status"]}


@router.get("/daily-plan")
async def get_daily_plan(force: bool=False, user=Depends(get_current_user)):
    plan = await daily_planner.get_daily_plan(str(user["id"]))
    return {**plan,"user_id":str(user["id"]),
            "total_estimated_minutes":plan["scheduled_minutes"]}


@router.get("/learning-path")
async def get_learning_path(company: str=None, user=Depends(get_current_user)):
    result = await get_skill_assessment(user)
    path = []
    for domain in CURRICULUM_MANIFEST.domains:
        for topic in domain.topics:
            for skill in topic.atomic_skills:
                view = result["skills"][skill.id]
                path.append({"skill_id":skill.id,"skill_name":skill.atomic_skill,
                             "domain":domain.id,"topic":topic.id,"concept":skill.concept,
                             "current_score":view["score"],"target_score":80,
                             "estimated_minutes":skill.estimated_minutes,
                             "prerequisites":skill.prerequisite_skills,
                             "status":"completed" if view["mastery_verified"] else
                                      "in_progress" if view["assessed"] else "not_started",
                             "pattern_family":skill.pattern_family,"misconceptions":skill.misconceptions})
    return {"user_id":result["user_id"],"company":company,
            "scope":"unified_curriculum", "total_skills":len(path),
            **{k:sum(s["status"]==k for s in path) for k in ("completed","in_progress","not_started")},
            "path":path}


@router.get("/readiness")
async def get_readiness(company: str=None, user=Depends(get_current_user)):
    if company:
        from app.routes.company_prep import company_readiness
        lens = await company_readiness(company, role="", user=user)
        return {**lens,"user_id":str(user["id"]), "score":lens["readiness"]["score"],
                "overall_readiness":lens["readiness"]["score"],
                "readiness_level":lens["readiness"]["status"]}
    result = await skill_assessment.get_readiness_score(str(user["id"]))
    return {**result,"score":result["overall_readiness"],"company":None}


@router.post("/activity")
async def record_activity(activity: dict, user=Depends(get_current_user)):
    # This legacy endpoint never owned an authenticated graded encounter.
    # Do not echo arbitrary data as evidence or advertise a fake persistence ID.
    return {"user_id":str(user["id"]),"recorded":False,"mastery_updated":False,
            "xp_earned":0,"reason":"Use the canonical lesson or assessment activity endpoint"}
