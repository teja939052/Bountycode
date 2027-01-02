"""Daily Challenge & Leagues — Retention engine with daily problems and competitive leagues.

Migrated from MongoDB collections:
- solved_problems → SolvedProblemRepository (solved_problems table)
- gamification → GamificationProfileRepository (gamification_profiles table)
- users → User model (users table)
- daily_challenges_users → DailyChallengeUserRepository (daily_challenges_users table)
- question_answers → QuestionAnswerRepository (question_answers table)
"""

import hashlib
import random
from datetime import datetime, timezone, timedelta, date as date_type
from fastapi import APIRouter, Body, Depends, HTTPException
from typing import Optional, List
from uuid import UUID, uuid4
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc, and_

from app.middleware.auth import get_current_user
from app.database import get_session
from app.services.cache import cache
from app.services.postgres_gamification import record_practice as pg_record_practice
from app.repositories.assessments import SolvedProblemRepository, QuestionAnswerRepository
from app.repositories.learning import DailyChallengeUserRepository
from app.repositories.identity import UserRepository
from app.models.identity import User
from app.models.gamification import GamificationProfile
from sqlalchemy import update\nfrom pydantic import BaseModel

class DailyChallengeSubmission(BaseModel):\n    problem_id: str\n    code: str\n    language: str\n\n\nrouter = APIRouter(prefix="/api/v1/daily", tags=["daily-challenge"])

# Alias for router registry compatibility
challenge_router = router

# League configuration
LEAGUES = {
    "bronze": {"name": "Bronze", "min_xp": 0, "max_xp": 999, "emoji": "🥉", "color": "#CD7F32"},
    "silver": {"name": "Silver", "min_xp": 1000, "max_xp": 4999, "emoji": "🥈", "color": "#C0C0C0"},
    "gold": {"name": "Gold", "min_xp": 5000, "max_xp": 14999, "emoji": "🥇", "color": "#FFD700"},
    "platinum": {"name": "Platinum", "min_xp": 15000, "max_xp": 49999, "emoji": "💎", "color": "#E5E4E2"},
    "diamond": {"name": "Diamond", "min_xp": 50000, "max_xp": float("inf"), "emoji": "👑", "color": "#B9F2FF"},
}

# Daily challenge categories (rotate daily)
DAILY_CATEGORIES = [
    {"day": 0, "category": "Arrays", "difficulty": "medium", "focus": "Two Pointers & Sliding Window"},
    {"day": 1, "category": "Linked Lists", "difficulty": "medium", "focus": "Reversal & Cycle Detection"},
    {"day": 2, "category": "Trees", "difficulty": "medium", "focus": "DFS & BFS Traversals"},
    {"day": 3, "category": "Dynamic Programming", "difficulty": "medium", "focus": "1D DP Patterns"},
    {"day": 4, "category": "Graphs", "difficulty": "medium", "focus": "BFS & DFS Applications"},
    {"day": 5, "category": "Strings", "difficulty": "medium", "focus": "Pattern Matching"},
    {"day": 6, "category": "Stacks & Queues", "difficulty": "medium", "focus": "Monotonic Stack"},
]


def get_daily_config():
    """Get today's daily challenge configuration."""
    today = datetime.now(timezone.utc)
    day_of_week = today.weekday()
    return DAILY_CATEGORIES[day_of_week % len(DAILY_CATEGORIES)]


def get_user_league(diamonds):
    """Determine user's league based on Diamonds."""
    for league_key, league_data in LEAGUES.items():
        if league_data["min_xp"] <= diamonds < league_data["max_xp"]:
            return {"key": league_key, **league_data}
    return {"key": "bronze", **LEAGUES["bronze"]}


def _get_featured_daily_problem(config: dict, day_key: str):
    """Pick a deterministic featured problem for the day from the in-memory
    canonical store (Residency Rule): verified content first."""
    from app.services import question_store
    pool = question_store.find({
        "topic": config["category"],
        "difficulty": config["difficulty"],
        "type": "coding",
    }).prefer_verified().to_list()
    if not pool:
        pool = question_store.find({"type": "coding"}).prefer_verified().to_list()
    if not pool:
        return None
    seed = int(hashlib.sha256(f"{day_key}:{config['category']}:{config['difficulty']}".encode("utf-8")).hexdigest(), 16)
    q = pool[seed % len(pool)]
    return question_store.get_question_for_serving(q.get("id"))


async def _get_daily_leaderboard(session: AsyncSession, day_key: str):
    """Get today's daily challenge leaderboard from PostgreSQL."""
    cache_key = f"leaderboard:{day_key}"
    cached = await cache.get("daily_problem", cache_key)
    if cached is not None:
        return cached

    # Get solved problems for today ordered by time_taken (fastest first)
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)

    solved_repo = SolvedProblemRepository(session)
    results = await solved_repo.list_by_user(UUID("00000000-0000-0000-0000-000000000000"), limit=1000, offset=0)
    # Filter to today's date
    today_results = [
        r for b in results
        if b.created_at and today_start <= b.created_at < today_end
    ]
    today_results.sort(key=lambda x: (x.time_taken_seconds or 999999, - (x.score or 0)))
    leaderboard = []
    for r in today_results[:10]:
        leaderboard.append({
            "user_id": str(r.user_id),
            "time_taken": r.time_taken_seconds,
            "score": r.score,
        })

    await cache.set("daily_problem", cache_key, leaderboard, ttl=60)
    return leaderboard


@router.get("/challenge")
async def get_daily_challenge(user=Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    """Return the canonical released daily coding problem in the legacy API shape."""
    from app.routes import daily_problem

    result = await daily_problem.get_today_problem(user=user, session=session)
    problem = result["problem"]
    return {
        "status": "already_completed" if result.get("already_completed") else "new",
        "today": result["date"],
        "problem": problem,
        "mission_problems": [{**problem, "domain": "coding"}],
        "weak_domains": ["coding"],
        "score": 100 if result.get("already_completed") else None,
        "completed_at": None,
    }


@router.post("/challenge/submit")
async def submit_daily_challenge(
    problem_id: Optional[str] = None,
    code: Optional[str] = None,
    language: Optional[str] = None,
    payload: Optional[DailyChallengeSubmission] = Body(default=None),
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Grade the released daily challenge with the canonical private test set."""
    from app.routes import daily_problem

    if payload is not None:
        problem_id, code, language = payload.problem_id, payload.code, payload.language
    if not problem_id or code is None or not language:
        raise HTTPException(status_code=422, detail="problem_id, code, and language are required")

    result = await daily_problem.submit_daily_problem(
        problem_id=problem_id,
        code=code,
        language=language,
        user=user,
        session=session,
    )
    total = int(result.get("total_cases") or 0)
    passed = int(result.get("passed_count") or 0)
    score = round(100 * passed / total) if total else 0

    if result.get("all_passed"):
        dcu_repo = DailyChallengeUserRepository(session)
        await dcu_repo.create({
            "user_id": UUID(user["id"]),
            "challenge_date": date_type.fromisoformat(daily_problem._today_key()),
            "challenge_type": "coding",
            "status": "completed",
            "score": score,
            "completed_at": datetime.now(timezone.utc),
        })

    return {
        "status": "completed" if result.get("all_passed") else "attempted",
        "all_passed": bool(result.get("all_passed")),
        "score": score,
        "passed_count": passed,
        "total_cases": total,
        "xp_gained": result.get("xp_gained", 0),
        "level": None,
        "badges": [],
    }


@router.get("/leaderboard")
async def get_daily_leaderboard(user=Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    """Get today's daily challenge leaderboard."""
    config = get_daily_config()
    day_key = f"{config['category']}:{datetime.now(timezone.utc).date().isoformat()}"
    leaderboard = await _get_daily_leaderboard(session, day_key)
    return {
        "date": datetime.now(timezone.utc).date().isoformat(),
        "category": config["category"],
        "leaderboard": leaderboard,
    }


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
    }


@router.post("/{problem_id}/hint")
async def get_daily_hint(
    problem_id: str,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Get a hint for the daily challenge problem."""
    from app.services import question_store
    q = question_store.get_question_for_serving(problem_id)
    if not q:
        raise HTTPException(status_code=404, detail="Problem not found")
    hints = q.get("hints", [])
    return {
        "problem_id": problem_id,
        "hints": hints[:2],  # Return first 2 hints
    }
