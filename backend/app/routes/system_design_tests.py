"""System Design tests — PostgreSQL-backed, no MongoDB."""
from datetime import datetime, timezone
import hashlib
import math
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.middleware.auth import get_current_user
from app.services.ai_core import chat_completion, parse_json
from app.services.gamification import record_practice

router = APIRouter(prefix="/api/v1/system-design-tests", tags=["system-design-tests"])

_SD_CATEGORIES: Dict[str, dict] = {
    "hld": {
        "name": "High-Level Design (HLD)",
        "icon": "🏗️",
        "description": "System architecture, scalability, distributed systems",
        "subcategories": {
            "Social Media": "Twitter, Instagram, WhatsApp, News Feed",
            "E-commerce": "Amazon, Food Delivery, Ride-sharing",
            "Streaming": "YouTube, Netflix, Live Streaming",
            "Infrastructure": "URL Shortener, Rate Limiter, Cache, CDN",
            "Data": "Search Engine, Analytics, Data Pipelines",
            "Finance": "Payment Systems, Banking",
        },
    },
    "mld": {
        "name": "Machine Learning Design",
        "icon": "🤖",
        "description": "ML systems, recommendation engines, feature stores",
        "subcategories": {
            "Recommendation": "Netflix, YouTube, TikTok",
            "Search": "Google, Bing, Elasticsearch",
            "LLM": "ChatGPT, Claude, Llama",
        },
    },
}


class TestResult(BaseModel):
    question_id: str
    answer: str
    time_taken: int


@router.get("/categories")
async def list_categories():
    """List available system design categories."""
    return {"categories": _SD_CATEGORIES}


@router.get("/bank")
async def list_bank_questions():
    """List all system design bank questions."""
    return {"questions": []}


@router.post("/evaluate")
async def evaluate_design(
    result: TestResult,
    user=Depends(get_current_user),
):
    """Evaluate a system design answer."""
    eval_result = await chat_completion(
        messages=[
            {"role": "system", "content": (
                "You are a system design interviewer. Evaluate the answer and return a JSON object "
                "with a numeric score from 0 to 10, inclusive. This formative score is not mastery evidence."
            )},
            {"role": "user", "content": f"Question ID: {result.question_id}\nAnswer: {result.answer}"},
        ],
        use_cache=False,
    )
    parsed = parse_json(eval_result)
    if not isinstance(parsed, dict):
        raise HTTPException(status_code=502, detail="System design evaluation unavailable")
    score = parsed.get("score", 5)
    if (isinstance(score, bool) or not isinstance(score, (int, float))
            or not math.isfinite(score) or not 0 <= score <= 10):
        raise HTTPException(status_code=502, detail="System design evaluation score is invalid")
    answer_fingerprint = hashlib.sha256(
        f"{result.question_id}\0{result.answer.strip()}".encode("utf-8")
    ).hexdigest()
    await record_practice(
        user["id"],
        "system_design",
        score=float(score),
        metadata={
            "question_id": result.question_id,
            "time_taken_seconds": result.time_taken,
            "source": "system_design_tests",
        },
        role=user.get("role") or user.get("target_role") or "sde",
        idempotency_key=f"system-design:{answer_fingerprint}",
    )
    return parsed


@router.get("/leaderboard")
async def leaderboard():
    """Get system design leaderboard."""
    return {"leaderboard": []}