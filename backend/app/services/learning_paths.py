"""Learning paths service — PostgreSQL-backed, no MongoDB."""
from datetime import datetime, timezone
from typing import Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session


async def get_all_company_tracks() -> List[dict]:
    """Get all company learning tracks."""
    return [
        {"id": "sde", "name": "Software Development Engineer", "skills": []},
        {"id": "data-analyst", "name": "Data Analyst", "skills": []},
        {"id": "ai-engineer", "name": "AI Engineer", "skills": []},
    ]


async def record_track_topic_mastery(user_id: str, track_id: str, topic_id: str, score: float) -> dict:
    """Record topic mastery for a user."""
    raise ValueError("Track mastery requires a verified server-owned encounter")


async def get_learning_path(user_id: str, skill_id: str) -> List[dict]:
    """Get the learning path for a user and skill."""
    # No validated skill-to-lesson path projection is connected here yet.
    # Do not represent unknown learner state as not_started.
    return []