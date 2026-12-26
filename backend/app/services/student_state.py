"""Explainable, read-only projection of the canonical learner state.

This module is an orchestration projection, not a second mastery, planner or
readiness engine.  Writes remain owned by the existing learning services.  The
projection deliberately returns ``None`` for measurements that the persisted
PostgreSQL event data cannot support.
"""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timedelta, timezone
from typing import Any, Iterable, Optional
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.database import get_session_factory
from app.models.identity import User, UserProfile
from app.models.learning import (
    DiagnosticSession,
    LearningAttempt,
    LearningSession,
    RepairMission,
)
from app.repositories.learning import ReviewCardRepository
from app.services import daily_planner
from app.services.evidence_aggregate import independent_summary, independent_rows
from app.services.skill_assessment import get_readiness_score, get_user_skills


CONTRACT_VERSION = "student-state-v1"
MAX_ATTEMPTS = 5000
MAX_DIAGNOSTICS = 100
MAX_REPAIRS = 100
MIN_READINESS_COVERAGE = 0.6
LOCAL_TZ = ZoneInfo("Asia/Kolkata")


def _iso(value: Optional[datetime]) -> Optional[str]:
    return value.isoformat() if value else None


def _duration_seconds(metadata: dict) -> Optional[float]:
    """Read only server-recorded duration fields; never infer time from views."""
    if not isinstance(metadata, dict):
        return None
    for key in ("duration_seconds", "time_spent_seconds", "elapsed_seconds"):
        value = metadata.get(key)
        if type(value) in (int, float) and value >= 0:
            return float(value)
    value = metadata.get("duration_ms")
    if type(value) in (int, float) and value >= 0:
        return float(value) / 1000
    return None


def _activity_counts(attempts: Iterable[LearningAttempt], now: datetime) -> dict:
    """Produce a bounded seven-day activity trend from persisted attempts."""
    today = now.astimezone(LOCAL_TZ).date()
    current = Counter()
    previous = Counter()
    minutes = 0.0
    duration_samples = 0
    for attempt in attempts:
        stamp = attempt.created_at
        if stamp is None:
            continue
        day = stamp.astimezone(LOCAL_TZ).date()
        age = (today - day).days
        if 0 <= age < 7:
            current[day] += 1
        elif 7 <= age < 14:
            previous[day] += 1
        seconds = _duration_seconds(attempt.attempt_metadata or {})
        if 0 <= age < 7 and seconds is not None:
            minutes += seconds / 60
            duration_samples += 1
    current_total = sum(current.values())
    previous_total = sum(previous.values())
    if current_total > previous_total:
        direction = "up"
    elif current_total < previous_total:
        direction = "down"
    else:
        direction = "flat"
    return {
        "window_days": 7,
        "attempts": current_total,
        "previous_window_attempts": previous_total,
        "trend": direction,
        "minutes": round(minutes, 1) if duration_samples else None,
        "minutes_source": "server_recorded_attempt_duration" if duration_samples else "not_recorded",
        "duration_samples": duration_samples,
    }


def _goal(user: User, profile: Optional[UserProfile]) -> dict:
    onboarding = user.onboarding or {}
    preferences = onboarding.get("preparation_preferences_v1") or {}
    targets = preferences.get("targets")
    if not isinstance(targets, list):
        targets = []
    target = next((item for item in targets if isinstance(item, dict)), None)
    company = (target or {}).get("company_id") or (profile.target_company if profile else None)
    role = (target or {}).get("role_id") or (profile.target_role if profile else None)
    language = preferences.get("language", "python")
    deadline = (target or {}).get("deadline") or preferences.get("preparation_deadline")
    source = "study_preferences" if target else "user_profile" if company else "not_set"
    if not company:
        return {
            "status": "not_set",
            "company": None,
            "company_id": None,
            "role": None,
            "language": language,
            "deadline": deadline,
            "source": source,
            "why": "Choose a target company to make the planner company-aware.",
        }
    return {
        "status": "set",
        "company": company,
        "company_id": company,
        "role": role or "general",
        "language": language,
        "deadline": deadline,
        "source": source,
        "why": "The planner uses this stored target and role when ranking released activities.",
    }


def _action_code(kind: Optional[str]) -> Optional[str]:
    return {
        "assessment": "PROVE",
        "repair": "REPAIR",
        "reference_review": "RETAIN",
        "lesson": "ADVANCE",
        "practice": "ADVANCE",
    }.get(kind)


def _next_action(plan: dict) -> dict:
    task = plan.get("next_action")
    guidance = plan.get("guidance") or {}
    if not task:
        return {
            "status": "none",
            "code": None,
            "id": None,
            "skill_id": None,
            "why": guidance.get("message") or "No eligible activity was selected by the canonical planner.",
            "source": "daily_planner",
        }
    reasons = task.get("reason") or []
    if isinstance(reasons, str):
        reasons = [reasons]
    return {
        "status": "ready",
        "code": _action_code(task.get("type")),
        "id": task.get("id"),
        "kind": task.get("type"),
        "title": task.get("title"),
        "skill_id": task.get("skill_id"),
        "why": guidance.get("message") or "; ".join(reasons) or "Selected by the canonical daily planner.",
        "reasons": reasons,
        "source": "daily_planner",
    }


def _evidence(attempts: list[LearningAttempt], independent: dict) -> dict:
    assisted = 0
    hinted = 0
    for row in attempts:
        metadata = row.attempt_metadata or {}
        hint_count = metadata.get("hints_used", 0)
        used_hint = type(hint_count) in (int, float) and hint_count > 0
        if used_hint:
            hinted += 1
        if row.evidence_type != "independent" or used_hint:
            assisted += 1
    count = independent.get("distinct_questions", 0)
    correct = independent.get("correct", 0)
    return {
        "independent": {
            "eligible_attempts": count,
            "distinct_questions": count,
            "correct": correct,
            "accuracy": round(correct / count, 4) if count else None,
            "transfer_checks": independent.get("transfer", 0),
            "retention_checks": independent.get("delayed", 0),
            "source": "learning_attempts_with_server_grade_and_encounter",
        },
        "assisted": {
            "attempts": assisted,
            "hinted_attempts": hinted,
            "source": "learning_attempts_not_counted_as_clean_independent_proof",
        },
    }


def _misconceptions(diagnostics: Iterable[DiagnosticSession]) -> list[dict]:
    counts: Counter[str] = Counter()
    names: dict[str, str] = {}
    for diagnostic in diagnostics:
        for item in diagnostic.misconceptions or []:
            if not isinstance(item, dict):
                continue
            key = item.get("misconception_id")
            if not isinstance(key, str) or not key:
                continue
            counts[key] += 1
            if isinstance(item.get("name"), str) and item["name"]:
                names[key] = item["name"]
    return [
        {"misconception_id": key, "name": names.get(key), "observations": count}
        for key, count in counts.most_common(10)
    ]


def _readiness_view(readiness: dict, goal: dict) -> dict:
    coverage = readiness.get("assessment_coverage")
    coverage = float(coverage) if type(coverage) in (int, float) else 0.0
    sufficient = coverage >= MIN_READINESS_COVERAGE
    return {
        "scope": "tracked_skills",
        "target_company": goal.get("company_id"),
        "score": readiness.get("overall_readiness") if sufficient else None,
        "status": readiness.get("readiness_level", "not_assessed") if sufficient else "insufficient_evidence",
        "evidence_coverage": readiness.get("assessment_coverage", 0),
        "uncertainty": {
            "state": "bounded" if sufficient else "insufficient_evidence",
            "reason": None if sufficient else "At least 60% of tracked skills need eligible evidence before a numeric readiness value is shown.",
        },
        "next_action": readiness.get("next_action"),
        "note": "Company weighting is not applied by this projection unless the existing readiness engine returns a verified company result.",
    }


async def build_student_state(user_id: str, *, now: Optional[datetime] = None) -> dict:
    """Build the authenticated learner projection from owned PostgreSQL rows."""
    uid = UUID(str(user_id))
    now = now or datetime.now(timezone.utc)
    async with get_session_factory()() as session:
        account = (await session.execute(
            select(User, UserProfile).outerjoin(UserProfile, UserProfile.user_id == User.id).where(User.id == uid)
        )).one_or_none()
        if account is None:
            raise ValueError("user_not_found")
        user, profile = account
        goal = _goal(user, profile)

        attempts = (await session.execute(
            select(LearningAttempt).where(LearningAttempt.user_id == uid)
            .order_by(LearningAttempt.created_at.asc(), LearningAttempt.id.asc()).limit(MAX_ATTEMPTS + 1)
        )).scalars().all()
        attempts_truncated = len(attempts) > MAX_ATTEMPTS
        attempts = attempts[:MAX_ATTEMPTS]
        independent = independent_summary(await independent_rows(session, uid))
        skills = await get_user_skills(str(uid), session=session)
        diagnostics = (await session.execute(
            select(DiagnosticSession).where(DiagnosticSession.user_id == uid)
            .order_by(DiagnosticSession.updated_at.desc(), DiagnosticSession.id.desc()).limit(MAX_DIAGNOSTICS)
        )).scalars().all()
        repairs = (await session.execute(
            select(RepairMission).where(RepairMission.user_id == uid)
            .order_by(RepairMission.created_at.desc(), RepairMission.id.desc()).limit(MAX_REPAIRS)
        )).scalars().all()
        resume = (await session.execute(
            select(LearningSession).where(LearningSession.user_id == uid, LearningSession.completed.is_(False))
            .order_by(LearningSession.updated_at.desc(), LearningSession.id.desc()).limit(1)
        )).scalar_one_or_none()
        due_cards = await ReviewCardRepository(session).get_due_cards(uid, limit=5)

    try:
        plan = await daily_planner.get_daily_plan(str(uid), target_date=now.astimezone(LOCAL_TZ).date())
    except (ValueError, RuntimeError):
        plan = {"status": "unavailable", "guidance": {"message": "The planner could not produce a current plan."}, "next_action": None}
    readiness = await get_readiness_score(str(uid))
    current = _activity_counts(attempts, now)
    current["completion_vs_plan"] = {
        "completed_minutes": plan.get("accounted_minutes"),
        "planned_minutes": plan.get("budget_minutes"),
        "ratio": (
            round(plan["accounted_minutes"] / plan["budget_minutes"], 4)
            if type(plan.get("budget_minutes")) is int and plan.get("budget_minutes") > 0
            and type(plan.get("accounted_minutes")) in (int, float)
            else None
        ),
        "source": "daily_planner",
    }
    weak = [
        {
            "skill_id": skill["skill_id"],
            "name": skill.get("name"),
            "mastery_probability": skill.get("mastery_probability"),
            "status": skill.get("status"),
            "distinct_questions": skill.get("distinct_questions", 0),
            "why": "Observed independent evidence remains below the advancing threshold.",
        }
        for skill in skills
        if skill.get("status") != "insufficient_evidence"
        and type(skill.get("mastery_probability")) in (int, float)
        and skill["mastery_probability"] < 0.6
        and skill.get("distinct_questions", 0) > 0
    ][:10]
    return {
        "contract_version": CONTRACT_VERSION,
        "user_id": str(uid),
        "generated_at": now.isoformat(),
        "current_goal": goal,
        "next_action": _next_action(plan),
        "resume": ({
            "session_id": str(resume.id),
            "lesson_id": resume.lesson_id,
            "content_version": resume.content_version,
            "state": resume.state,
            "current_step_index": resume.current_step_index,
            "updated_at": _iso(resume.updated_at),
            "source": "learning_sessions",
        } if resume else None),
        "evidence": _evidence(attempts, independent),
        "misconceptions": _misconceptions(diagnostics),
        "repairs": {
            "open": sum(1 for row in repairs if row.status in {"open", "in_progress"}),
            "completed": sum(1 for row in repairs if row.status == "completed"),
            "source": "repair_missions",
        },
        "revisions": {
            "due_count": len(due_cards),
            "next_due_at": _iso(due_cards[0].next_review) if due_cards else None,
            "cards": [{"problem_id": card.problem_id, "next_review": _iso(card.next_review)} for card in due_cards],
            "source": "review_cards",
        },
        "pace": current,
        "weak_skills": weak,
        "readiness": _readiness_view(readiness, goal),
        "integrity": {
            "history_truncated": attempts_truncated,
            "server_authoritative": True,
            "sources": ["learning_attempts", "diagnostic_sessions", "learner_skill_state", "review_cards", "repair_missions", "learning_sessions", "daily_planner"],
        },
    }
