"""Daily coding practice over the canonical released question store and grader.

This is formative practice, not a second mastery, reward or solved-problem writer.
"""
import hashlib
from datetime import datetime
from zoneinfo import ZoneInfo
from typing import Literal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from app.middleware.auth import get_current_user
from app.database import get_session
from app.services.question_store import find, get_grading_question
from app.repositories.assessments import SolvedProblemRepository
from app.routes.questions_solve import SubmitAnswer, submit_answer, validated_code_cases

router = APIRouter(prefix="/api/v1/daily-problem", tags=["daily-problem"])

DAILY_CATEGORIES = [
    {"day": 0, "category": "Arrays", "topic": "Arrays", "difficulty": "medium", "focus": "Two Pointers & Sliding Window"},
    {"day": 1, "category": "Linked Lists", "topic": "Linked Lists", "difficulty": "medium", "focus": "Reversal & Cycle Detection"},
    {"day": 2, "category": "Trees", "topic": "Trees", "difficulty": "medium", "focus": "DFS & BFS Traversals"},
    {"day": 3, "category": "Dynamic Programming", "topic": "Dynamic Programming", "difficulty": "medium", "focus": "1D DP Patterns"},
    {"day": 4, "category": "Graphs", "topic": "Graphs", "difficulty": "medium", "focus": "BFS & DFS Applications"},
    {"day": 5, "category": "Strings", "topic": "Strings", "difficulty": "medium", "focus": "Pattern Matching"},
    {"day": 6, "category": "Stacks & Queues", "topic": "Stacks & Queues", "difficulty": "medium", "focus": "Monotonic Stack"},
]


def _today():
    return datetime.now(ZoneInfo("Asia/Kolkata")).date()

async def _pick_problem(session, day):
    config = DAILY_CATEGORIES[day.weekday()]
    pool = await find({"format": "code"}, session=session)
    # Prefer the daily topic, then a stable hash order. No fallback to draft items.
    ordered = sorted(pool, key=lambda q: (
        q.get("topic", "").casefold() != config["topic"].casefold(),
        hashlib.sha256((day.isoformat()+":"+q["id"]).encode()).hexdigest(),
    ))
    for q in ordered:
        raw = await get_grading_question(q["id"], session=session, version=q["version"])
        if not raw or raw.get("language") not in (None,"","c","cpp","python","java"):
            continue
        try:
            validated_code_cases(raw)
        except HTTPException:
            continue
        return raw
    return None

@router.get("/today")
async def get_today_problem(user=Depends(get_current_user), session: AsyncSession=Depends(get_session)):
    day = _today()
    problem = await _pick_problem(session,day)
    if not problem:
        return {"date":day.isoformat(),"status":"no_released_content","problem":None,"mode":"formative","xp_reward":0,"streak_bonus":0,"already_completed":False}
    return {"date":day.isoformat(),"status":"available","config":{"category":problem["topic"],"difficulty":problem["difficulty"],"focus":"Formative coding practice"},
            "problem":{"id":problem["id"],"version":problem["version"],"question_title":problem.get("title") or problem["question"][:100],
                       "statement":problem["question"],"difficulty":problem["difficulty"],"topics":[problem["topic"]],
                       "language":problem.get("language"),"type":"coding"},
            "mode":"formative","xp_reward":0,"streak_bonus":0,"already_completed":False,"leaderboard":[]}

class DailySubmission(BaseModel):
    problem_id: str = Field(min_length=1,max_length=200)
    code: str = Field(min_length=1,max_length=16000)
    language: Literal["c","cpp","python","java"]
    version: str = Field(min_length=1,max_length=100)

@router.post("/submit")
async def submit_daily_problem(payload: DailySubmission,user=Depends(get_current_user),session: AsyncSession=Depends(get_session)):
    question = await _pick_problem(session,_today())
    if not question or question["id"] != payload.problem_id or question["version"] != payload.version:
        raise HTTPException(409,"Daily problem changed or was withdrawn; reload")
    # Reuse the one server-owned formative grader. It rechecks the release after execution.
    result = await submit_answer(SubmitAnswer(question_id=payload.problem_id,answer=payload.code,language=payload.language,content_version=payload.version),user=user)
    return {**result,"streak_bonus":0,"time_taken":0}

@router.get("/history")
async def get_problem_history(user=Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    solved_repo = SolvedProblemRepository(session)
    problems = await solved_repo.list_by_user(UUID(user["id"]), limit=30, offset=0)

    return {
        "history": [
            {
                "id": str(p.id),
                "problem_id": p.problem_id,
                "problem_type": p.problem_type,
                "status": p.status,
                "score": p.score,
                "language": p.language,
                "time_taken_seconds": p.time_taken_seconds,
                "attempts": p.attempts,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p in problems
        ]
    }
