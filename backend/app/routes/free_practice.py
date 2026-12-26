from fastapi import APIRouter, Depends, HTTPException
from app.middleware.auth import get_current_user
from app.data.behavioral_question_bank import BEHAVIORAL_QUESTIONS

router = APIRouter(prefix="/api/v1/free", tags=["free-practice"])


@router.post("/quick-interview")
async def quick_interview(
    job_role: str = "Software Engineer",
    user=Depends(get_current_user),
):
    """Free, quick interview practice - no quota consumed. The hook to get users in the door."""
    
    # Use authored prompts; the free path does not need an AI call.
    if not BEHAVIORAL_QUESTIONS:
        raise HTTPException(503, "Free practice content is temporarily unavailable")
    questions = [
        {
            "question_id": q.get("id"),
            "question": q.get("title", ""),
            "type": "behavioral",
            "category": q.get("sub_category", q.get("category", "behavioral")),
            "tips": q.get("tips", []),
        }
        for q in BEHAVIORAL_QUESTIONS[:3]
    ]
    
    return {
        "mode": "quick_practice",
        "job_role": job_role,
        "questions": questions,
        "message": "Complete this quick practice! Upgrade to Pro for unlimited sessions.",
        "is_free": True,
    }


@router.post("/quick-evaluate")
async def quick_evaluate(
    question: str,
    answer: str,
    job_role: str = "Software Engineer",
    user=Depends(get_current_user),
):
    """Quick evaluation for free practice - lighter feedback."""
    
    text = (answer or "").strip()
    if not text:
        raise HTTPException(422, "Answer is required")
    lowered = text.lower()
    markers = {
        "situation": "Describe the context and challenge.",
        "task": "State your responsibility and goal.",
        "action": "Explain the steps you personally took.",
        "result": "Quantify the outcome and what you learned.",
    }
    present = [key for key in markers if key in lowered]
    score = min(10, round((len(present) / len(markers)) * 7 + min(len(text) / 400, 1) * 3, 1))
    missing = [tip for key, tip in markers.items() if key not in present]
    feedback = {
        "score": score,
        "strengths": ["Your answer includes concrete detail."] if len(text) >= 80 else [],
        "improvements": missing or ["Add a measurable result and reflection."],
    }
    
    return {
        "score": feedback.get("score", 5),
        "quick_feedback": feedback.get("strengths", ["Good effort!"])[0] if feedback.get("strengths") else "Keep practicing!",
        "improvement_tip": feedback.get("improvements", ["Try to be more specific"])[0] if feedback.get("improvements") else "",
        "is_free": True,
        "upgrade_message": "Get detailed feedback, model answers, and unlimited practice with Pro!",
    }
