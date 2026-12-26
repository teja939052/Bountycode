"""Compatibility entry points for the canonical PostgreSQL study engine."""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict
from uuid import UUID

from app.database import get_session_factory
from app.repositories.learning import LearningSessionRepository, ReviewCardRepository


async def get_study_sessions(user_id: str) -> list:
    async with get_session_factory()() as session:
        rows = await LearningSessionRepository(session).get_by_user(UUID(str(user_id)), limit=100)
        return [
            {
                "session_id": str(row.id),
                "lesson_id": row.lesson_id,
                "state": row.state,
                "current_step_index": row.current_step_index,
                "completed": row.completed,
            }
            for row in rows
        ]


async def create_study_session(user_id: str, subject: str, duration_minutes: int) -> dict:
    from app.services.lesson_runtime import LESSON_RUNTIME

    session = await LESSON_RUNTIME.start_session(student_id=str(user_id), lesson_id=subject)
    return {**session, "duration_minutes": duration_minutes}


async def get_today(user_id: str) -> dict:
    from app.services.daily_planner import get_daily_plan

    return await get_daily_plan(str(user_id), target_date=datetime.now(timezone.utc).date())


async def _get_due_reviews(user_id: str, limit: int = 5) -> list:
    async with get_session_factory()() as session:
        cards = await ReviewCardRepository(session).get_due_cards(UUID(str(user_id)), limit=limit)
        return [
            {
                "card_id": str(card.id),
                "problem_id": card.problem_id,
                "next_review": card.next_review.isoformat() if card.next_review else None,
            }
            for card in cards
        ]


async def _get_lesson_content(user_id: str, lesson_id: str = "") -> dict:
    from app.content.lesson_access import lesson_available
    from app.content.curriculum.registry import get_lesson_dict

    raw = get_lesson_dict(lesson_id) if lesson_id else None
    return {"user_id": user_id, "lesson_id": lesson_id, "available": bool(raw and lesson_available(raw, lesson_id))}


async def diagnose_mock_oa(user_id: str, responses: Dict[str, Any] | None = None) -> dict:
    """Produce a deterministic section diagnosis from the submitted scorecard."""
    responses = responses or {}
    section_scores = responses.get("section_scores") or responses.get("sections") or {}
    normalized: Dict[str, float] = {}
    for section, value in section_scores.items():
        if isinstance(value, dict):
            correct = float(value.get("correct", 0) or 0)
            total = float(value.get("total", 0) or 0)
            score = (correct / total * 100.0) if total else float(value.get("score", 0) or 0)
        else:
            score = float(value or 0)
        normalized[str(section)] = round(max(0.0, min(100.0, score)), 1)
    if not normalized and responses.get("score") is not None:
        normalized["overall"] = float(responses.get("score") or 0)
    overall = round(sum(normalized.values()) / max(len(normalized), 1), 1)
    weak = [section for section, score in normalized.items() if score < 70]
    strong = [section for section, score in normalized.items() if score >= 80]
    return {
        "user_id": str(user_id),
        "overall_score": overall,
        "section_scores": normalized,
        "weaknesses": weak,
        "strengths": strong,
        "primary_weakness": weak[0] if weak else None,
        "repair_required": bool(weak),
    }


async def emit_learning_event(user_id: str, event: Dict[str, Any] | None = None) -> dict:
    """Persist OA evidence through the existing lightweight learning writer."""
    event = event or {}
    from app.services.postgres_learning import PostgresLearningService

    async with get_session_factory()() as session:
        service = PostgresLearningService(session)
        attempt_id = await service.emit_learning_event(
            user_id=UUID(str(user_id)),
            activity_type=str(event.get("activity_type", "assessment")),
            score=float(event.get("score", 0) or 0),
            passed=bool(event.get("passed", False)),
            activity_data={
                "skill_id": event.get("skill_id"),
                "question_id": event.get("assessment_id", ""),
                "time_spent_seconds": event.get("time_spent_seconds", 0),
                "metadata": event.get("metadata", {}),
            },
        )
        await session.commit()
    return {"user_id": str(user_id), "attempt_id": str(attempt_id) if attempt_id else None}


async def generate_30_day_plan(user_id: str, role: str = "", company: str = "") -> dict:
    """Build a 30-day forecast from the canonical daily planner."""
    from app.services.daily_planner import get_daily_plan

    start = datetime.now(timezone.utc).date()
    days = []
    for offset in range(30):
        day = start + timedelta(days=offset)
        plan = await get_daily_plan(str(user_id), target_date=day)
        days.append({"day": offset + 1, "date": day.isoformat(), "plan": plan})
    return {"user_id": str(user_id), "role": role, "company": company, "days": days}
