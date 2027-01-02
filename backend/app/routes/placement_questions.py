"""
Placement aptitude questions with company tags.
Serves pre-built question bank for practice mode with filtering by category, difficulty, and company.
"""

import random
from collections import Counter
from fastapi import APIRouter, Depends, HTTPException
from app.middleware.auth import get_current_user

try:
    from app.data.placement_aptitude_questions import PLACEMENT_APTITUDE_QUESTIONS
except ImportError:
    PLACEMENT_APTITUDE_QUESTIONS = []

try:
    from app.data.placement_aptitude_questions import PLACEMENT_APTITUDE_QUESTIONS_EXTRA
except ImportError:
    PLACEMENT_APTITUDE_QUESTIONS_EXTRA = []

try:
    from app.data.placement_aptitude_questions import PLACEMENT_APTITUDE_QUESTIONS_EXTRA_2
except ImportError:
    PLACEMENT_APTITUDE_QUESTIONS_EXTRA_2 = []

try:
    from app.data.placement_aptitude_questions import PLACEMENT_APTITUDE_QUESTIONS_EXTRA_3
except ImportError:
    PLACEMENT_APTITUDE_QUESTIONS_EXTRA_3 = []

try:
    from app.data.placement_aptitude_questions import PLACEMENT_APTITUDE_QUESTIONS_EXTRA_4
except ImportError:
    PLACEMENT_APTITUDE_QUESTIONS_EXTRA_4 = []

if PLACEMENT_APTITUDE_QUESTIONS_EXTRA:
    PLACEMENT_APTITUDE_QUESTIONS = PLACEMENT_APTITUDE_QUESTIONS + PLACEMENT_APTITUDE_QUESTIONS_EXTRA
if PLACEMENT_APTITUDE_QUESTIONS_EXTRA_2:
    PLACEMENT_APTITUDE_QUESTIONS = PLACEMENT_APTITUDE_QUESTIONS + PLACEMENT_APTITUDE_QUESTIONS_EXTRA_2
if PLACEMENT_APTITUDE_QUESTIONS_EXTRA_3:
    PLACEMENT_APTITUDE_QUESTIONS = PLACEMENT_APTITUDE_QUESTIONS + PLACEMENT_APTITUDE_QUESTIONS_EXTRA_3
if PLACEMENT_APTITUDE_QUESTIONS_EXTRA_4:
    PLACEMENT_APTITUDE_QUESTIONS = PLACEMENT_APTITUDE_QUESTIONS + PLACEMENT_APTITUDE_QUESTIONS_EXTRA_4

router = APIRouter(prefix="/api/v1/placement-questions", tags=["placement-questions"])


def _strip_correct_answer(q: dict) -> dict:
    """Return a question dict without the correct answer (practice mode safe)."""
    return {
        "id": q["id"],
        "category": q["category"],
        "difficulty": q["difficulty"],
        "question": q["question"],
        "options": q["options"],
        "companies": q.get("companies", []),
        "topic": q.get("topic", ""),
    }


@router.get("/random")
async def get_random_questions(
    category: str = None,
    difficulty: str = None,
    company: str = None,
    count: int = 10,
    user=Depends(get_current_user),
):
    """Get random placement aptitude questions with optional filters.
    Returns questions without correct_answer for practice mode.
    Includes company tags for motivational display."""
    raise HTTPException(status_code=409, detail="This placement question source is unavailable pending release review. Use released practice or assessments.")


@router.get("/by-company/{company_name}")
async def get_questions_by_company(
    company_name: str,
    count: int = 10,
    user=Depends(get_current_user),
):
    """Get pattern-relevant practice questions for a specific company.

    A5 provenance contract (2026-09-10): company alignment here is
    pattern-relevant topic matching, never a claim of historically asked
    questions. See provenance_note in the response.
    """
    raise HTTPException(status_code=409, detail="This placement question source is unavailable pending release review. Use released practice or assessments.")


@router.get("/stats")
async def get_question_stats(user=Depends(get_current_user)):
    """Get stats about available questions per category, difficulty, and company."""
    raise HTTPException(status_code=409, detail="This placement question source is unavailable pending release review. Use released practice or assessments.")
