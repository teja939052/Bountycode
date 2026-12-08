"""Compatibility daily challenge endpoints over the canonical study planner.
The old challenge did not validate answers. Do not turn its historical scores into mastery.
"""
from uuid import UUID
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.middleware.auth import get_current_user
from app.database import get_session
from app.services.daily_planner import get_daily_plan
from app.repositories.learning import DailyChallengeUserRepository
from app.routes.daily_problem import DailySubmission, submit_daily_problem

router=APIRouter(prefix="/api/v1/daily",tags=["daily-challenge"])
# Kept for import compatibility only; registry mounts the router once.
challenge_router=router

@router.get("/challenge")
async def get_daily_challenge(user=Depends(get_current_user)):
    plan=await get_daily_plan(str(user["id"]))
    return {"status":plan["status"],"today":plan["date"],"plan":plan,
            "mission_problems":[{"id":m["content_id"],"question_title":m["title"],"domain":m["domain"],
                                  "difficulty":None,"type":m["kind"],"destination":m.get("to")} for m in plan["missions"] if m["kind"]=="practice" and m["status"]=="planned"],
            "source":"canonical_daily_planner","verified_competition":False}

@router.post("/submit")
@router.post("/challenge/submit")
async def submit_daily_challenge(payload:DailySubmission,user=Depends(get_current_user),session:AsyncSession=Depends(get_session)):
    return await submit_daily_problem(payload,user=user,session=session)

@router.get("/leaderboard")
@router.get("/challenge/leaderboard")
async def get_daily_leaderboard(user=Depends(get_current_user)):
    return {"leaderboard":[],"user_rank":None,"status":"not_available","reason":"Verified competitive scoring has not been released"}

@router.get("/stats")
async def get_daily_stats(user=Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    """Get user's daily challenge statistics."""
    dcu_repo = DailyChallengeUserRepository(session)
    challenges = await dcu_repo.list_by_user(UUID(user["id"]), limit=100, offset=0)

    total = len(challenges)
    completed = len([c for c in challenges if c.status == "completed"])
    total_score = sum(c.score or 0 for c in completed)
    avg_score = round(total_score / len(completed), 1) if completed else 0

    return {
        "total_challenges": total,
        "completed_challenges": completed,
        "avg_score": avg_score,
        "total_score": total_score,
        "mode": "legacy_history_not_verified",
    }




@router.post("/{problem_id}/hint")
async def get_daily_hint(problem_id:str,user=Depends(get_current_user)):
    raise HTTPException(409,"Hints require an owned practice encounter; use your preparation workspace")

@router.get("/challenge/status")
@router.get("/challenge/progress")
async def challenge_program_status(user=Depends(get_current_user)):
    return {"enrolled":False,"available":False,"status":"not_released","destination":"/prepare?area=today"}

@router.post("/challenge/enroll")
@router.post("/challenge/complete-day")
async def challenge_program_mutation(user=Depends(get_current_user)):
    raise HTTPException(503,"The 30-day competition is not released. Continue in your daily study plan.")
