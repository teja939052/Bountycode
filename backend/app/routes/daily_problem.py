"""Daily problem — PostgreSQL-backed, no MongoDB."""
from datetime import datetime, timezone
import hashlib
from fastapi import APIRouter, Depends, HTTPException
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.middleware.auth import get_current_user
from app.database import get_session
from app.services.question_store import find as question_store_find, get_grading_question
from app.services.code_executor import CodeExecutionEngine
from app.repositories.assessments import SolvedProblemRepository
from app.services.postgres_gamification import record_practice as pg_record_practice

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


def _today_key() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def _today_config():
    today = datetime.now(timezone.utc)
    return DAILY_CATEGORIES[today.weekday() % len(DAILY_CATEGORIES)]


def _stdio_cases(problem: dict, *, include_hidden: bool) -> tuple[list[dict], list[dict]]:
    """Return only unambiguous stdin/stdout cases supported by this grader."""
    visible = problem.get("visible_test_cases") or problem.get("testcases") or []
    hidden = problem.get("hidden_test_cases") or problem.get("hidden_testcases") or []
    if not isinstance(visible, list) or not isinstance(hidden, list):
        return [], []

    def valid(case):
        if not isinstance(case, dict) or not isinstance(case.get("input"), str):
            return False
        expected = case.get("expected", case.get("expected_output"))
        return isinstance(expected, str)

    if any(not valid(case) for case in visible + hidden):
        return [], []
    return visible, (hidden if include_hidden else [])


async def _pick_problem(config: dict, day_key: str, session: AsyncSession):
    candidates = await question_store_find(
        {"type": "coding", "difficulty": config["difficulty"]}, session=session
    )
    topic_words = {word.rstrip("s") for word in str(config.get("topic", "")).casefold().replace("&", " ").split()}
    def matches_topic(q):
        text = " ".join(str(q.get(field, "")) for field in ("topic", "sub_topic", "pattern")).casefold()
        words = {word.rstrip("s") for word in text.replace("&", " ").split()}
        return bool(topic_words) and topic_words <= words
    candidates = [q for q in candidates if isinstance(q, dict)
                  and isinstance(q.get("id"), str)
                  and matches_topic(q)]
    if not candidates:
        return None
    seed = int(hashlib.sha256(f"{day_key}:{config['topic']}:{config['difficulty']}".encode()).hexdigest(), 16)
    offset = seed % len(candidates)
    ordered = candidates[offset:] + candidates[:offset]
    for candidate in ordered:
        problem = await get_grading_question(candidate["id"], session=session)
        if not isinstance(problem, dict) or problem.get("type") != "coding":
            continue
        visible, hidden = _stdio_cases(problem, include_hidden=True)
        if visible or hidden:
            return problem
    return None


@router.get("/today")
async def get_today_problem(user=Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    day_key = _today_key()
    config = _today_config()
    problem = await _pick_problem(config, day_key, session)

    if not problem:
        raise HTTPException(status_code=404, detail="No problem available for today")

    title = problem.get("question_title") or problem.get("title") or ""
    statement = problem.get("statement") or problem.get("question") or problem.get("description") or ""

    solved_repo = SolvedProblemRepository(session)
    existing = await solved_repo.list_by_user(UUID(user["id"]), limit=1000, offset=0)
    day_start = datetime.fromisoformat(day_key).replace(tzinfo=timezone.utc)
    today_attempt = next((
        item for item in existing
        if item.problem_id == problem.get("id") and item.created_at and item.created_at >= day_start
    ), None)
    already_attempted = today_attempt is not None
    already_completed = bool(today_attempt and today_attempt.status == "solved")

    visible, hidden = _stdio_cases(problem, include_hidden=True)
    visible_public = [
        {"input": case["input"], "expected": case.get("expected", case.get("expected_output"))}
        for case in visible
    ]
    return {
        "date": day_key,
        "config": config,
        "problem": {
            "id": problem.get("id"),
            "question_title": title or problem.get("topic", "Daily coding problem"),
            "statement": statement,
            "difficulty": problem.get("difficulty", "medium"),
            "topics": [problem.get("topic", "")] if problem.get("topic") else [],
            "company": problem.get("company", []),
            "visible_test_cases": visible_public,
            "hidden_test_count": len(hidden),
            "constraints": problem.get("constraints", []),
            "examples": problem.get("examples", []),
            "hints": problem.get("hints", []),
            "type": problem.get("type", "coding"),
        },
        "already_completed": already_completed,
        "already_attempted": already_attempted,
        "score": today_attempt.score if already_attempted else None,
        "completed_at": today_attempt.created_at if already_completed else None,
        "xp_reward": 50,
        "user_league": {"key": "bronze", "name": "Bronze", "emoji": "🥉", "color": "#CD7F32", "min_xp": 0, "max_xp": 999},
        "leaderboard": [],
        "streak_bonus": 0,
    }


@router.post("/submit")
async def submit_daily_problem(
    problem_id: str,
    code: str,
    language: str = "python",
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    day_key = _today_key()
    config = _today_config()
    solved_repo = SolvedProblemRepository(session)
    # The reward service also locks this user row. Acquire it before checking
    # prior submissions so concurrent same-day requests cannot both insert.
    await solved_repo.lock_user_submission(UUID(user["id"]))

    existing_list = await solved_repo.list_by_user(UUID(user["id"]), limit=1000, offset=0)
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    already = any(
        s.problem_id == problem_id and s.created_at and s.created_at >= today_start
        for s in existing_list
    )
    if already:
        raise HTTPException(status_code=400, detail="Already completed today's problem")

    problem = await get_grading_question(problem_id, session=session)
    if not isinstance(problem, dict):
        raise HTTPException(status_code=404, detail="Problem not found")
    expected_today = await _pick_problem(config, day_key, session)
    if not expected_today or expected_today.get("id") != problem_id:
        raise HTTPException(status_code=409, detail="Problem is not today's released challenge")

    visible, hidden = _stdio_cases(problem, include_hidden=True)
    test_cases = visible + hidden
    if not test_cases:
        raise HTTPException(status_code=422, detail="Problem has no supported grading test cases")
    if language not in {"python", "java", "cpp", "c"}:
        raise HTTPException(status_code=422, detail="Unsupported programming language")
    engine = CodeExecutionEngine()

    passed = 0
    total = len(test_cases)
    for case in test_cases:
        result = await engine.execute_code(code, language, case.get("input", ""), timeout=5)
        if result.get("success"):
            actual = result.get("stdout", "").strip()
            expected = case.get("expected", case.get("expected_output", "")).strip()
            if actual == expected:
                passed += 1

    all_passed = total > 0 and passed == total

    await solved_repo.create({
        "user_id": UUID(user["id"]),
        "problem_id": problem_id,
        "problem_type": "coding",
        "status": "solved" if all_passed else "attempted",
        "score": round(100 * passed / total),
        "language": language,
        "time_taken_seconds": 0,
        "attempts": 1,
    })

    score_10 = round(passed / total * 10, 1)
    result = await pg_record_practice(
        session,
        user["id"],
        "coding",
        score_10,
        {"problem_id": problem_id, "language": language,
         "skill_id": "coding.daily", "passed": passed, "total": total},
        role=user.get("role") or user.get("target_role") or "sde",
        idempotency_key=f"daily-problem:{day_key}:{problem_id}",
    )
    xp_gained = int((result or {}).get("xp_gained", 0))

    return {
        "all_passed": all_passed,
        "passed_count": passed,
        "total_cases": total,
        "xp_gained": xp_gained,
        "streak_bonus": 0,
        "time_taken": 0,
    }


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
