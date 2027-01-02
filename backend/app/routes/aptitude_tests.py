"""Legacy aptitude endpoints retained as explicit unavailable boundaries."""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.middleware.auth import get_current_user
from app.database import get_session

router = APIRouter(prefix="/api/v1/aptitude-tests", tags=["aptitude-tests"])

# Test configurations
TEST_CONFIGS = {
    "quick": {
        "name": "Quick Test",
        "description": "5 questions, 5 minutes",
        "questions": 5,
        "time_minutes": 5,
        "xp_per_question": 5,
    },
    "standard": {
        "name": "Standard Test",
        "description": "15 questions, 15 minutes",
        "questions": 15,
        "time_minutes": 15,
        "xp_per_question": 10,
    },
    "advanced": {
        "name": "Advanced Test",
        "description": "25 questions, 30 minutes",
        "questions": 25,
        "time_minutes": 30,
        "xp_per_question": 15,
    },
    "mock": {
        "name": "Campus Mock Test",
        "description": "40 questions, 45 minutes (TCS/Infosys style)",
        "questions": 40,
        "time_minutes": 45,
        "xp_per_question": 20,
    },
}

# Category definitions
CATEGORIES = {
    "quantitative": {
        "name": "Quantitative Aptitude",
        "icon": "🔢",
        "description": "Numbers, percentages, profit/loss, time-work, speed-distance",
        "sub_categories": ["Percentages", "Profit and Loss", "Time and Work", "Speed Distance Time",
                          "Averages", "Simple Interest", "Compound Interest", "Ratios",
                          "Number Systems", "Permutations", "Probability", "Mixture and Alligation"],
    },
    "logical": {
        "name": "Logical Reasoning",
        "icon": "🧠",
        "description": "Series, coding-decoding, blood relations, seating, syllogisms",
        "sub_categories": ["Series", "Coding-Decoding", "Blood Relations", "Seating Arrangement",
                          "Syllogisms", "Puzzles", "Direction Sense", "Clock Problems"],
    },
    "verbal": {
        "name": "Verbal Ability",
        "icon": "📝",
        "description": "Synonyms, antonyms, grammar, reading comprehension",
        "sub_categories": ["Synonyms", "Antonyms", "Grammar", "Reading Comprehension",
                          "Sentence Correction", "Idioms and Phrases", "One Word Substitution"],
    },
    "mixed": {
        "name": "Mixed Aptitude",
        "icon": "🎯",
        "description": "Mix of all categories — like real campus placement tests",
        "sub_categories": [],
    },
}


@router.get("/categories")
async def get_categories():
    """Get all aptitude categories with descriptions."""
    return {"categories": CATEGORIES}


@router.get("/configurations")
async def get_test_configurations():
    """Get available test configurations."""
    return {"configurations": TEST_CONFIGS}


@router.post("/start")
async def start_aptitude_test(
    category: str = "mixed",
    config: str = "standard",
    difficulty: Optional[str] = None,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Start a new aptitude test with timer."""
    raise HTTPException(status_code=409, detail="Legacy aptitude tests are unavailable. Use the released assessment or practice flow.")


@router.post("/{test_id}/answer")
async def submit_answer(
    test_id: str,
    question_index: int,
    answer: str,
    time_taken: Optional[float] = None,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Submit an answer for a specific question in the test."""
    raise HTTPException(status_code=409, detail="Legacy aptitude tests are unavailable. Use the released assessment or practice flow.")


@router.post("/{test_id}/complete")
async def complete_test(
    test_id: str,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Complete the aptitude test and get results."""
    raise HTTPException(status_code=409, detail="Legacy aptitude tests are unavailable. Use the released assessment or practice flow.")


@router.get("/history")
async def get_test_history(
    category: Optional[str] = None,
    limit: int = Query(20, ge=1, le=50),
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Get user's aptitude test history."""
    raise HTTPException(status_code=409, detail="Legacy aptitude results are unavailable pending verification.")


@router.get("/stats")
async def get_aptitude_stats(
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Get comprehensive aptitude statistics."""
    raise HTTPException(status_code=409, detail="Legacy aptitude results are unavailable pending verification.")


@router.get("/leaderboard")
async def get_leaderboard(
    timeframe: str = "all",
    category: Optional[str] = None,
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
):
    """Get aptitude test leaderboard."""
    raise HTTPException(status_code=409, detail="Legacy aptitude results are unavailable pending verification.")


@router.get("/leaderboard/my-rank")
async def get_my_rank(
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Get user's current rank on the leaderboard."""
    raise HTTPException(status_code=409, detail="Legacy aptitude results are unavailable pending verification.")
