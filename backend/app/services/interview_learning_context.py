"""Evidence-safe learner context for the active AI interview.

The interviewer may use this snapshot to choose better probes, but it is never
itself mastery or readiness evidence.  The snapshot is bounded and contains
only projections from the canonical PostgreSQL learning and assessment stores.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.assessments import OASessionRepository
from app.repositories.learning import RepairMissionRepository
from app.services.skill_assessment import get_user_skills


CONTEXT_VERSION = "interview-learning-context-v1"
MAX_WEAK_SKILLS = 5
MAX_OPEN_REPAIRS = 4
MAX_RECENT_MOCKS = 3


def _short(value: Any, limit: int = 140) -> str:
    return str(value or "").strip()[:limit]


def _mock_projection(row: Any) -> dict[str, Any]:
    runtime = (getattr(row, "blueprint", None) or {}).get("__runtime") or {}
    result = runtime.get("result") or {}
    score = result.get("overall_readiness")
    if not isinstance(score, (int, float)):
        score = None
    return {
        "company": _short(getattr(row, "company", ""), 80),
        "role": _short(getattr(row, "role", ""), 80),
        "status": _short(getattr(row, "status", ""), 30),
        "score": round(float(score), 1) if score is not None else None,
        "started_at": (
            row.started_at.isoformat()
            if getattr(row, "started_at", None)
            else None
        ),
    }


async def build_interview_learning_context(
    session: AsyncSession,
    user_id: str | UUID,
    *,
    company: str,
    role: str,
) -> dict[str, Any]:
    """Build a bounded, factual context snapshot for one interview session.

    A context failure must not prevent a learner from starting an interview;
    the returned unavailable state is explicit so the UI and audit trail never
    imply that personalization happened when the state could not be read.
    """

    base: dict[str, Any] = {
        "schema_version": CONTEXT_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": "postgres_canonical_learning_state",
        "target": {"company": _short(company, 80), "role": _short(role, 100)},
    }
    try:
        uid = UUID(str(user_id))
        skills = await get_user_skills(str(uid), session=session)
        weak = [
            {
                "name": _short(item.get("name"), 100),
                "topic": _short(item.get("topic") or item.get("domain"), 80),
                "mastery_probability": round(float(item.get("mastery_probability", 0)), 4),
                "status": _short(item.get("status"), 40),
            }
            for item in skills
            if float(item.get("mastery_probability", 0) or 0) < 0.70
        ][:MAX_WEAK_SKILLS]

        missions = await RepairMissionRepository(session).get_by_user(uid)
        open_repairs = [
            {
                "id": str(mission.id),
                "title": _short(mission.title, 120),
                "status": _short(mission.status, 30),
                "skill_id": str(mission.skill_id),
            }
            for mission in missions
            if mission.status in {"open", "in_progress"}
        ][:MAX_OPEN_REPAIRS]

        mocks = await OASessionRepository(session).list_by_user(uid, limit=MAX_RECENT_MOCKS)
        completed_mocks = sum(1 for mock in mocks if mock.status == "completed")
        base.update(
            {
                "status": "available",
                "learning": {
                    "tracked_skills": len(skills),
                    "weak_skills": weak,
                },
                "repairs": {
                    "open_count": len(open_repairs),
                    "open": open_repairs,
                },
                "assessments": {
                    "recent_mock_count": len(mocks),
                    "completed_mock_count": completed_mocks,
                    "recent_mocks": [_mock_projection(mock) for mock in mocks],
                },
            }
        )
    except Exception:
        # Personalization is advisory. Keep the interview usable while making
        # the absence of a state snapshot explicit in persisted metadata.
        base.update(
            {
                "status": "unavailable",
                "learning": {"tracked_skills": 0, "weak_skills": []},
                "repairs": {"open_count": 0, "open": []},
                "assessments": {
                    "recent_mock_count": 0,
                    "completed_mock_count": 0,
                    "recent_mocks": [],
                },
            }
        )
    return base


def format_interview_learning_context(context: dict[str, Any]) -> str:
    """Render only factual, bounded fields into the interviewer prompt."""

    if context.get("status") != "available":
        return (
            "LEARNER STATE: unavailable for this session. Do not claim to know "
            "the candidate's history; assess only what they demonstrate."
        )

    learning = context.get("learning") or {}
    repairs = context.get("repairs") or {}
    assessments = context.get("assessments") or {}
    weak = learning.get("weak_skills") or []
    weak_text = "; ".join(
        f"{item.get('name')} ({item.get('topic') or 'general'}, "
        f"mastery probability {float(item.get('mastery_probability', 0)):.0%})"
        for item in weak
    ) or "none recorded"
    repair_text = "; ".join(
        str(item.get("title") or item.get("skill_id")) for item in repairs.get("open", [])
    ) or "none open"
    mock_text = "; ".join(
        f"{item.get('company') or 'general'} {item.get('role') or ''} "
        f"({item.get('status')}, score {item.get('score') if item.get('score') is not None else 'not available'})"
        for item in assessments.get("recent_mocks", [])
    ) or "none recorded"
    return (
        "LEARNER STATE (read-only, do not reveal internal probabilities unless asked):\n"
        f"- Tracked skills: {learning.get('tracked_skills', 0)}\n"
        f"- Recorded weak areas: {weak_text}\n"
        f"- Open repair missions: {repair_text}\n"
        f"- Recent mocks: {mock_text}\n"
        "Use this only to choose relevant probes. Never treat it as proof of a "
        "skill the candidate has not demonstrated in this interview."
    )
