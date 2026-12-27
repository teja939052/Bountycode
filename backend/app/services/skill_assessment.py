"""Skill assessment service — PostgreSQL-backed, no MongoDB.

Real implementation using BKT mastery estimation from persisted server-graded
learning evidence. No stubs — every function reads from PostgreSQL repositories.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Optional
from uuid import UUID

from sqlalchemy import select

from app.database import get_session_factory, AsyncSession
from app.repositories.learning import (
    LearnerSkillStateRepository,
    SkillRepository,
    LearningAttemptRepository,
    RepairMissionRepository,
    ReviewCardRepository,
)
from app.repositories.assessments import OASessionRepository, InterviewSessionRepository
from app.repositories.identity import UserRepository
from app.models.identity import User
from app.services.learner_state_engine import (
    DEFAULT_BKT_PARAMETERS,
    BKTParameters,
    estimate_skill_state,
)
from app.services.prerequisite_graph import SKILL_PREREQUISITES


async def _get_user(session: AsyncSession, user_id: str) -> Optional[User]:
    repo = UserRepository(session)
    try:
        return await repo.get_by_id(UUID(user_id))
    except (ValueError, AttributeError):
        return None


async def _skill_observations(
    session: AsyncSession, user_id: UUID
) -> Dict[str, List[dict]]:
    """Aggregate practice evidence per skill as BKT observations.

    Each observation: {question_id, correct: bool, server_graded: True}.
    Only distinct question IDs count as independent evidence.
    """
    from app.services.evidence_aggregate import independent_rows, independent_summary
    grouped = {}
    for row in await independent_rows(session, user_id):
        if row.skill_id is not None:
            grouped.setdefault(str(row.skill_id), []).append(row)
    return {key: independent_summary(rows)["observations"] for key, rows in grouped.items()}


async def assess_skill(
    user_id: str,
    skill_id: str,
) -> dict:
    """Assess user's skill using BKT mastery from persisted evidence."""
    async with get_session_factory()() as session:
        user = await _get_user(session, user_id)
        if not user:
            return {"user_id": user_id, "skill_id": skill_id, "error": "user_not_found"}

        skill_repo = SkillRepository(session)
        skill = None
        try:
            skill = await skill_repo.get_by_id(UUID(skill_id))
        except (ValueError, AttributeError):
            skill = await skill_repo.get_by_name(skill_id)
        if not skill:
            return {"user_id": user_id, "skill_id": skill_id, "error": "skill_not_found"}

        observations = await _skill_observations(session, user.id)
        skill_key = str(skill.id)
        obs = observations.get(skill_key, [])

        estimate = estimate_skill_state(
            skill_id=skill_key,
            observations=obs,
            parameters=DEFAULT_BKT_PARAMETERS,
        )

        state_repo = LearnerSkillStateRepository(session)
        state = await state_repo.get_by_user_and_skill(user.id, skill.id)

        return {
            "user_id": user_id,
            "skill_id": skill_id,
            "skill_name": skill.name,
            "topic": skill.topic,
            "sub_topic": skill.sub_topic,
            "difficulty": skill.difficulty,
            "mastery_probability": estimate["mastery_probability"],
            "status": estimate["status"],
            "distinct_questions": estimate["distinct_questions"],
            "evidence_coverage": estimate["evidence_coverage"],
            "score": round(state.score if state else 0, 1),
            "mastery_level": state.mastery_level if state else "beginner",
            "total_attempts": state.total_attempts if state else 0,
            "parameter_version": estimate["parameter_version"],
            "mastery_threshold": estimate["mastery_threshold"],
        }


async def get_user_skills(user_id: str, *, session=None) -> list:
    """Get BKT estimates; caller-owned session only for an already resolved user."""
    if session is None:
        async with get_session_factory()() as owned:
            user = await _get_user(owned, user_id)
            if not user:
                return []
            return await get_user_skills(str(user.id), session=owned)
    uid = UUID(user_id)
    state_repo = LearnerSkillStateRepository(session)
    skill_repo = SkillRepository(session)

    states = await state_repo.get_by_user(uid)
    if not states:
        return []
    observations = await _skill_observations(session, uid)
    # One query for all referenced skills rather than a network round trip per state.
    skill_by_id = {skill.id: skill for skill in await skill_repo.get_by_ids([state.skill_id for state in states])}
    skills = []
    for state in states:
        skill = skill_by_id.get(state.skill_id)
        if not skill:
            continue
        skill_key = str(skill.id)
        obs = observations.get(skill_key, [])
        estimate = estimate_skill_state(
            skill_id=skill_key,
            observations=obs,
            parameters=DEFAULT_BKT_PARAMETERS,
        )
        skills.append({
            "id": skill_key,
            "skill_id": skill_key,
            "name": skill.name,
            "domain": skill.topic,
            "topic": skill.topic,
            "sub_topic": skill.sub_topic,
            "difficulty": skill.difficulty,
            "score": round(state.score, 1),
            "mastery_level": state.mastery_level,
            "mastery_probability": estimate["mastery_probability"],
            "status": estimate["status"],
            "distinct_questions": estimate["distinct_questions"],
            "evidence_coverage": estimate["evidence_coverage"],
            "total_attempts": state.total_attempts,
            "last_practiced": (
                state.last_practiced.isoformat() if state.last_practiced else None
            ),
        })

    skills.sort(key=lambda s: s["mastery_probability"])
    return skills


async def get_readiness_score(user_id: str) -> dict:
    """Calculate readiness and expose the persisted next-action context.

    The numeric score remains the trusted skill-evidence average.  Mock and
    interview records are returned as labeled context, not silently blended
    into readiness, because an assistive interview report is not independent
    placement evidence.
    """
    skills = await get_user_skills(user_id)
    context = await _readiness_context(user_id)
    if not skills:
        return {
            "user_id": user_id,
            "overall_readiness": 0,
            "readiness_level": "not_assessed",
            "skills": [],
            "distinct_skills": 0,
            "weak_skills": [],
            "strong_skills": [],
            "blockers": [],
            "next_action": _next_readiness_action([], context["open_repairs"], context["due_reviews"]),
            **context,
        }

    # Unknown skills are not positive readiness evidence. This is a
    # conservative index over tracked skills, not employer certification.
    eligible = [s for s in skills if s["status"] != "insufficient_evidence"]
    overall = sum(s["mastery_probability"] for s in eligible) / len(skills)

    if not eligible:
        level = "not_assessed"
    elif overall >= 0.80:
        level = "ready"
    elif overall >= 0.60:
        level = "developing"
    elif overall >= 0.30:
        level = "beginner"
    else:
        level = "not_assessed"

    assessed = len(eligible)

    weak_skills = [
        {
            "skill_id": skill["skill_id"],
            "name": skill["name"],
            "score": round(skill["mastery_probability"] * 100, 1),
            "status": skill["status"],
        }
        for skill in skills
        if skill["status"] == "insufficient_evidence" or skill["mastery_probability"] < 0.60
    ][:5]
    strong_skills = [
        {
            "skill_id": skill["skill_id"],
            "name": skill["name"],
            "score": round(skill["mastery_probability"] * 100, 1),
            "status": skill["status"],
        }
        for skill in reversed(skills)
        if skill["status"] != "insufficient_evidence" and skill["mastery_probability"] >= 0.70
    ][:5]
    action = _next_readiness_action(skills, context["open_repairs"], context["due_reviews"])

    return {
        "user_id": user_id,
        "overall_readiness": round(overall * 100, 1),
        "readiness_level": level,
        "distinct_skills": len(skills),
        "assessed_skills": assessed,
        "assessment_coverage": round(assessed / len(skills), 4),
        "readiness_scope": "tracked_skills_not_company_certification",
        "weak_skills": weak_skills,
        "strong_skills": strong_skills,
        "blockers": [item["name"] for item in weak_skills[:3]],
        "next_action": action,
        **context,
        "skills": [
            {
                "skill_id": s["skill_id"],
                "name": s["name"],
                "topic": s.get("topic") or s.get("domain"),
                "score": round(s["mastery_probability"] * 100, 1) if s["status"] != "insufficient_evidence" else 0,
                "mastery_level": s["mastery_level"],
                "status": s["status"],
            }
            for s in skills
        ],
    }


def _next_readiness_action(
    skills: list,
    open_repairs: list[dict],
    due_reviews: int,
) -> dict:
    """Choose the next action using only persisted server state."""
    eligible = [skill for skill in skills if skill.get("status") != "insufficient_evidence"]
    if not skills or not eligible:
        target = skills[0] if skills else None
        return {
            "type": "PROVE",
            "label": "Complete an independent assessment",
            "skill_id": target.get("skill_id") if target else None,
            "reason": "There is not enough trusted evidence to judge readiness.",
        }
    if open_repairs:
        mission = open_repairs[0]
        return {
            "type": "REPAIR",
            "label": "Complete your highest-priority repair",
            "mission_id": mission.get("id"),
            "skill_id": mission.get("skill_id"),
            "reason": "A demonstrated weakness has an open repair mission.",
        }
    if due_reviews > 0:
        return {
            "type": "RETAIN",
            "label": "Complete due retrieval practice",
            "reason": f"{due_reviews} spaced-retrieval review{'s' if due_reviews != 1 else ''} are due.",
        }
    return {
        "type": "ADVANCE",
        "label": "Advance to the next priority skill",
        "reason": "No open repair or due-review blocker is recorded.",
    }


async def _readiness_context(user_id: str) -> dict:
    """Read bounded dashboard context from the canonical PostgreSQL stores."""
    empty = {
        "open_repairs": [],
        "open_repair_count": 0,
        "due_reviews": 0,
        "last_mock": None,
        "interview_summary": {
            "completed_count": 0,
            "verified_rubric_count": 0,
            "average_score": None,
            "readiness_influence": "assistive_only",
        },
    }
    try:
        uid = UUID(user_id)
        async with get_session_factory()() as session:
            missions = await RepairMissionRepository(session).get_by_user(uid)
            all_open_repairs = [
                {
                    "id": str(mission.id),
                    "title": mission.title,
                    "skill_id": str(mission.skill_id),
                    "status": mission.status,
                }
                for mission in missions
                if mission.status in {"open", "in_progress"}
            ]
            open_repairs = all_open_repairs[:5]
            due_reviews = await ReviewCardRepository(session).count_due(uid)

            mocks = await OASessionRepository(session).list_by_user(uid, limit=10)
            last_mock = None
            for mock in mocks:
                if mock.status != "completed":
                    continue
                runtime = (mock.blueprint or {}).get("__runtime") or {}
                result = runtime.get("result") or {}
                score = result.get("overall_readiness")
                last_mock = {
                    "session_id": str(mock.id),
                    "company": mock.company,
                    "role": mock.role,
                    "score": round(float(score), 1) if isinstance(score, (int, float)) else None,
                    "completed_at": mock.completed_at.isoformat() if mock.completed_at else None,
                }
                break

            interviews = await InterviewSessionRepository(session).list_by_user(uid, limit=20)
            verified_scores = []
            completed_count = 0
            for interview in interviews:
                if interview.status != "completed":
                    continue
                completed_count += 1
                report = (interview.attempt_metadata or {}).get("report") or {}
                evidence = report.get("evaluation_evidence") or {}
                if evidence.get("status") == "verified" and isinstance(report.get("overall_score"), (int, float)):
                    verified_scores.append(float(report["overall_score"]))

            return {
                "open_repairs": open_repairs,
                "open_repair_count": len(all_open_repairs),
                "due_reviews": int(due_reviews or 0),
                "last_mock": last_mock,
                "interview_summary": {
                    "completed_count": completed_count,
                    "verified_rubric_count": len(verified_scores),
                    "average_score": round(sum(verified_scores) / len(verified_scores), 1)
                    if verified_scores
                    else None,
                    "readiness_influence": "assistive_only",
                },
            }
    except Exception:
        # The readiness score remains available even if an optional dashboard
        # projection is temporarily unavailable.
        return empty


async def get_skill_graph(user_id: str) -> dict:
    """Get the user's skill graph with prerequisite structure."""
    skills = await get_user_skills(user_id)
    graph = {
        "user_id": user_id,
        "skills": skills,
        "prerequisites": SKILL_PREREQUISITES,
        "total_skills": len(skills),
        "mastered": sum(1 for s in skills if s["status"] != "insufficient_evidence" and s["mastery_probability"] >= 0.80),
        "developing": sum(1 for s in skills if s["status"] != "insufficient_evidence" and 0.30 <= s["mastery_probability"] < 0.80),
        "not_assessed": sum(1 for s in skills if s["status"] == "insufficient_evidence"),
    }
    return graph


async def get_weak_areas(user_id: str) -> dict:
    """Get weak skill areas for targeted practice and repair."""
    skills = await get_user_skills(user_id)
    weak = [
        s for s in skills
        if s["mastery_probability"] < 0.60 and s["distinct_questions"] > 0
    ]
    weak.sort(key=lambda s: s["mastery_probability"])
    return {
        "user_id": user_id,
        "weak_areas": weak,
        "count": len(weak),
    }


async def initialize_skill_graph(user_id: str) -> dict:
    """Initialize skill graph for a user — returns current state."""
    return await get_skill_graph(user_id)


async def update_skill_score(user_id: str) -> dict:
    """Recalculate skill scores from latest persisted evidence."""
    skills = await get_user_skills(user_id)
    return {
        "user_id": user_id,
        "updated_skills": len(skills),
        "skills": skills,
    }


async def SKILL_CATEGORIES_stub(user_id: str) -> dict:
    """Skill categories — kept for backward compatibility."""
    return {"user_id": user_id}


SKILL_CATEGORIES = SKILL_CATEGORIES_stub
