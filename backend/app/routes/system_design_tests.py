"""System Design tests — PostgreSQL-backed, no MongoDB."""
from datetime import datetime, timezone
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.middleware.auth import get_current_user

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
    """Do not turn an unbound LLM response into learner evidence."""
    raise HTTPException(
        status_code=503,
        detail="System design evaluation is unavailable until an approved prompt and rubric are bound to a persisted attempt",
    )


@router.get("/leaderboard")
async def leaderboard():
    """Get system design leaderboard."""
    return {"leaderboard": []}