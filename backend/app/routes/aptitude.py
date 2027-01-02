from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional
from app.middleware.auth import get_current_user
from app.data.aptitude_question_bank import get_categories as bank_categories

router = APIRouter(prefix="/api/v1/aptitude", tags=["aptitude"])


# Request/Response models
class StartAptitudeTest(BaseModel):
    category: str = Field(..., description="Category name")
    difficulty: str = Field("medium", description="Difficulty level: easy/medium/hard")
    question_count: int = Field(5, ge=1, le=50, description="Number of questions")


class SubmitAptitudeAnswer(BaseModel):
    test_id: str = Field(..., description="Test/attempt ID")
    question_index: int = Field(..., ge=0, description="Question index")
    answer: str = Field(..., description="Selected answer option")


class CompleteAptitudeTest(BaseModel):
    test_id: str = Field(..., description="Test/attempt ID")
    time_taken: int = Field(0, ge=0, description="Time taken in seconds")
    answers: Dict[str, Any] = Field(default_factory=dict, description="Question index -> selected answer")
    category: Optional[str] = Field(None, description="Category attempted")
    questions: List[Dict[str, Any]] = Field(default_factory=list, description="Questions served during the test")


class AptitudeAnswerResult(BaseModel):
    question_index: int
    correct: bool
    selected_answer: Any
    correct_answer: Any
    explanation: str = ""


# Category name mapping
CATEGORY_NAMES = {
    "quantitative": "Quantitative Aptitude",
    "logical": "Logical Reasoning",
    "verbal": "Verbal Ability",
    "technical": "Technical Aptitude",
}


@router.get("/categories")
def get_categories():
    """Get all available aptitude categories."""
    categories = bank_categories()
    return {
        "categories": [
            {
                "id": cat_id,
                "name": CATEGORY_NAMES.get(cat_id, cat_id),
                "description": "",
            }
            for cat_id in categories
        ]
    }


@router.post("/start")
def start_aptitude_test(req: StartAptitudeTest, user=Depends(get_current_user)):
    """Start a new aptitude test with random questions."""
    raise HTTPException(status_code=409, detail="Legacy aptitude tests are unavailable. Use the released assessment or practice flow.")


@router.post("/answer")
def submit_aptitude_answer(req: SubmitAptitudeAnswer, user=Depends(get_current_user)):
    """Submit an answer and check if correct."""
    raise HTTPException(status_code=409, detail="Legacy aptitude tests are unavailable. Use the released assessment or practice flow.")


@router.post("/{test_id}/complete")
async def complete_aptitude_test(test_id: str, req: CompleteAptitudeTest, user=Depends(get_current_user)):
    """Complete an aptitude test, calculate score, and create repair missions for weak areas."""
    raise HTTPException(status_code=409, detail="Legacy aptitude tests are unavailable. Use the released assessment or practice flow.")


@router.get("/history")
def get_aptitude_history(user=Depends(get_current_user)):
    """Get aptitude test history."""
    raise HTTPException(status_code=409, detail="Legacy aptitude results are unavailable pending verification.")


@router.get("/stats")
def get_aptitude_stats(user=Depends(get_current_user)):
    """Get aptitude statistics."""
    raise HTTPException(status_code=409, detail="Legacy aptitude results are unavailable pending verification.")


@router.get("/quick-{category}")
def quick_aptitude_category(category: str, user=Depends(get_current_user)):
    """Quick get 3 random questions from a category."""
    raise HTTPException(status_code=409, detail="Legacy aptitude tests are unavailable. Use the released assessment or practice flow.")
