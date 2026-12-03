"""Daily planning and timetable system.

Generates daily study sessions using the adaptive scheduling kernel
(preparation_schedule.schedule_day) with the existing canonical scorer
(adaptive_action_planner.score_action), wired through the package's
candidate_catalog adapter (CatalogRecord → build_candidates → plan_from_snapshot).

Replaces the fixed-percentage balance template loop with evidence-based,
deadline-aware activity selection. Reuses existing scoring, learner state,
and content infrastructure.

Backward-compatible: DailyPlan/DailyTask dataclasses and get_daily_plan()
dict format are unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID
import logging

from app.database import get_session, AsyncSession
from app.repositories.identity import UserRepository, UserProfileRepository
from app.repositories.learning import AcademyLearnerProfileRepository
from app.services.skill_assessment import get_user_skills
from app.services.adaptive_learning import get_due_reviews, get_open_repairs
from app.services.candidate_catalog import (
    CatalogRecord,
    plan_from_snapshot,
)
from app.services.preparation_schedule import Target, ExistingMission
from app.services.adaptive_action_planner import score_action
from app.data.company_blueprints import get_blueprint
from app.content.curriculum.registry import LESSON_REGISTRY
from app.content.curriculum_quarantine import is_servable
from app.services.skill_taxonomy import is_canonical
from app.services.prerequisite_graph import SKILL_PREREQUISITES

logger = logging.getLogger(__name__)

# ─── Daily balance templates by student stage (kept for backward compat) ──

DAILY_BALANCE: Dict[str, Dict[str, float]] = {
    "absolute_beginner": {
        "new_learning": 0.45,
        "practical_application": 0.30,
        "dsa": 0.00,
        "aptitude": 0.00,
        "reasoning": 0.00,
        "core_cs": 0.00,
        "verbal": 0.00,
        "revision": 0.15,
        "projects": 0.10,
    },
    "beginner_plus": {
        "new_learning": 0.35,
        "practical_application": 0.30,
        "dsa": 0.10,
        "aptitude": 0.05,
        "reasoning": 0.00,
        "core_cs": 0.00,
        "verbal": 0.00,
        "revision": 0.15,
        "projects": 0.05,
    },
    "intermediate": {
        "new_learning": 0.25,
        "practical_application": 0.25,
        "dsa": 0.20,
        "aptitude": 0.10,
        "reasoning": 0.05,
        "core_cs": 0.05,
        "verbal": 0.00,
        "revision": 0.10,
        "projects": 0.00,
    },
    "placement_focused": {
        "new_learning": 0.15,
        "practical_application": 0.15,
        "dsa": 0.25,
        "aptitude": 0.15,
        "reasoning": 0.10,
        "core_cs": 0.05,
        "verbal": 0.05,
        "revision": 0.10,
        "projects": 0.00,
    },
}

MAX_DAILY_TASKS = 6
MIN_TASK_MINUTES = 10

# Company competency → skill domain mapping for blueprint weight distribution
_COMPETENCY_DOMAINS = {
    "quantitative_aptitude": "aptitude",
    "verbal_ability": "verbal",
    "reasoning_ability": "reasoning",
    "problem_solving": "programming",
    "coding": "programming",
    "analytical_reasoning": "reasoning",
    "technical_fundamentals": "core_cs",
}


@dataclass
class DailyTask:
    """A single task in the daily plan."""
    id: str
    type: str  # lesson | practice | review | repair | assessment | project
    title: str
    description: str
    reason: str
    estimated_minutes: int
    skill_id: Optional[str] = None
    question_id: Optional[str] = None
    to: Optional[str] = None  # navigation target
    priority: str = "medium"  # high | medium | low
    content_id: str = ""
    content_version: str = ""
    domain: str = ""


@dataclass
class DailyPlan:
    """Complete daily plan for a student."""
    user_id: str
    date: str
    total_estimated_minutes: int
    tasks: List[DailyTask]
    study_budget_minutes: int
    balance_applied: Dict[str, float]
    next_action: Optional[DailyTask] = None
    missed_days: int = 0
    catch_up_note: Optional[str] = None
    accounted_minutes: int = 0
    unallocated_minutes: int = 0
    over_budget_minutes: int = 0
    targets: List[dict] = field(default_factory=list)


class _Signal:
    """Lightweight signal wrapper for plan_from_snapshot."""
    __slots__ = ("skill_id", "mastery", "independent_count")

    def __init__(self, skill_id: str, mastery: Optional[float], independent_count: int):
        self.skill_id = skill_id
        self.mastery = mastery
        self.independent_count = independent_count


class DailyPlanner:
    """Generates daily study plans using the adaptive scheduling kernel."""

    def __init__(self):
        self._version = "daily-planner-v2-adaptive"

    async def generate_daily_plan(
        self,
        user_id: str,
        study_budget_minutes: Optional[int] = None,
        target_date: Optional[date] = None,
    ) -> DailyPlan:
        """Generate a personalized daily study plan.

        Uses plan_from_snapshot from candidate_catalog which wires
        CatalogRecord → build_candidates → schedule_day with score_action.
        """
        target_date = target_date or date.today()

        # ── Server-owned user context ──────────────────────────────────
        async with get_session() as session:
            user_repo = UserRepository(session)
            profile_repo = UserProfileRepository(session)
            user = await user_repo.get_by_id(user_id)
            if not user:
                raise ValueError(f"user_not_found: {user_id}")
            profile = await profile_repo.get_by_user_id(user.id)
            academy = await AcademyLearnerProfileRepository(session).get_by_user(user.id)

        # ── Evidence: BKT skill mastery from PostgreSQL ────────────────
        skills = await get_user_skills(user_id)
        signals: List[_Signal] = []
        for s in skills:
            mp = s.get("mastery_probability")
            if s.get("status") == "insufficient_evidence":
                mp = None  # unknown, not zero
            signals.append(_Signal(
                skill_id=s.get("name") if is_canonical(s.get("name") or "") else s["skill_id"],
                mastery=mp,
                independent_count=int(s.get("distinct_questions", 0)),
            ))

        # Academy preferences are the learner-owned planning configuration.
        companies = list(academy.target_companies or []) if academy else (
            [profile.target_company] if profile and profile.target_company else [])
        role = academy.target_role if academy else (profile.target_role if profile else None)
        deadline = (academy.assessment_date or academy.placement_date) if academy else None
        selected_targets = [{"company": c, "role": role or "general",
                             "deadline": deadline.isoformat() if deadline else None} for c in companies]
        targets: List[Target] = []
        for company in companies:
            blueprint = get_blueprint(company)
            if not blueprint:
                continue
            skill_weights = self._blueprint_skill_weights(blueprint, skills)
            if skill_weights and any(skill_weights.values()):
                targets.append(Target(company_id=company, role_id=role or "general",
                                      deadline=deadline, skill_weights=skill_weights))

        # Skill mastery is not evidence of a completed or active mission.
        # Until durable daily mission rows are connected, return a proposal only.
        existing: List[ExistingMission] = []
        budget = (academy.daily_minutes if academy else self._default_budget_from_skills(skills)) if study_budget_minutes is None else study_budget_minutes

        # ── Due reviews and open repairs (async, own sessions) ─────────
        due_reviews = await get_due_reviews(user_id, limit=10)
        open_repairs = await get_open_repairs(user_id)

        # ── Language ───────────────────────────────────────────────────
        language = academy.preferred_language if academy else None
        if language not in {None, 'c', 'cpp', 'python', 'java'}:
            language = None

        # ── Catalog records: real versioned content ────────────────────
        records = self._build_catalog_records(skills, due_reviews, open_repairs)

        # ── Canonical mastery levels (discrete 0–5 from BKT) ───────────
        mastery_levels = self._mastery_levels(skills)

        # ── Schedule via package adapter ───────────────────────────────
        schedule = plan_from_snapshot(
            day=target_date,
            budget_minutes=budget,
            language=language,
            signals=signals,
            targets=targets,
            existing=existing,
            records=records,
            mastery_levels=mastery_levels,
            score_action=score_action,
        )

        # ── Convert Schedule → DailyPlan (backward-compatible format) ──
        tasks: List[DailyTask] = []
        for mission in schedule.missions:
            tasks.append(DailyTask(
                id=mission.action_id,
                type=mission.kind,
                title=LESSON_REGISTRY.get(mission.content_id, {}).get("title", mission.content_id),
                description=LESSON_REGISTRY.get(mission.content_id, {}).get("description", ""),
                reason="; ".join(mission.reason),
                estimated_minutes=mission.estimated_minutes,
                skill_id=mission.skill_id,
                priority="high" if mission.action_id == schedule.next_action_id else "medium",
                to=f"/lessons/{mission.content_id}",
                content_id=mission.content_id,
                content_version=mission.content_version,
                domain=mission.domain,
            ))

        next_action = None
        if schedule.next_action_id:
            for t in tasks:
                if t.id == schedule.next_action_id:
                    next_action = t
                    break

        return DailyPlan(
            user_id=user_id,
            date=target_date.isoformat(),
            total_estimated_minutes=schedule.scheduled_minutes,
            tasks=tasks,
            study_budget_minutes=schedule.budget_minutes,
            balance_applied={},
            next_action=next_action,
            missed_days=0,
            catch_up_note=None,
            accounted_minutes=schedule.accounted_minutes,
            unallocated_minutes=schedule.unallocated_minutes,
            over_budget_minutes=schedule.over_budget_minutes,
            targets=selected_targets,
        )

    # ── Helpers ────────────────────────────────────────────────────────

    def _default_budget_from_skills(self, skills: List[dict]) -> int:
        """Default daily study budget based on assessed skills."""
        if not skills:
            return 30
        assessed = sum(1 for s in skills if s.get("status") != "insufficient_evidence")
        if assessed == 0:
            return 30
        observed = [s["mastery_probability"] for s in skills if s.get("status") != "insufficient_evidence" and isinstance(s.get("mastery_probability"), (int, float))]
        avg = sum(observed) / len(observed) if observed else 0
        if avg < 0.30:
            return 30
        if avg < 0.55:
            return 45
        if avg < 0.75:
            return 60
        return 75

    def _blueprint_skill_weights(
        self,
        blueprint: Dict[str, Any],
        skills: List[dict],
    ) -> Dict[str, float]:
        """Distribute company readiness weight across matching skill domains."""
        readiness = blueprint.get("readiness_weights", {})
        competencies = blueprint.get("competencies", [])

        domain_weights: Dict[str, float] = {}
        for comp in competencies:
            domain = _COMPETENCY_DOMAINS.get(comp)
            if not domain:
                continue
            weight = readiness.get(domain, readiness.get(comp, 0.5))
            domain_weights[domain] = weight

        if not domain_weights:
            return {}

        skill_weights: Dict[str, float] = {}
        for s in skills:
            domain = s.get("domain", "")
            if domain in domain_weights:
                domain_count = sum(
                    1 for sk in skills if sk.get("domain") == domain
                )
                key = s.get("name") if is_canonical(s.get("name") or "") else s["skill_id"]
                skill_weights[key] = domain_weights[domain] / max(domain_count, 1)

        return skill_weights

    def _build_catalog_records(
        self,
        skills: List[dict],
        due_reviews: List[dict] = None,
        open_repairs: List[dict] = None,
    ) -> List[CatalogRecord]:
        """Schedule only explicitly released, versioned and launchable lessons.

        Legacy human-reviewed labels, registry presence and due obligations do
        not prove release eligibility. Review/repair candidates need a resolved
        trusted activity and durable obligation binding before being enabled.
        """
        records: List[CatalogRecord] = []
        seen = set()
        for slug, lesson in LESSON_REGISTRY.items():
            if not isinstance(lesson, dict) or not is_servable(slug):
                continue
            if str(lesson.get("trust_status", "")).upper() != "TRUSTED":
                continue
            if str(lesson.get("serving_status", lesson.get("publication_status", ""))).upper() != "PUBLISHED":
                continue
            skill_id = lesson.get("canonical_skill") or lesson.get("skill_id")
            version = lesson.get("content_version") or lesson.get("version")
            content_id = lesson.get("lesson_id") or slug
            if not isinstance(skill_id, str) or not is_canonical(skill_id) or not version or content_id in seen:
                continue
            if skill_id not in SKILL_PREREQUISITES:
                continue
            prerequisites = tuple(SKILL_PREREQUISITES[skill_id]["prerequisites"])
            minutes = lesson.get("est_minutes", lesson.get("estimated_minutes"))
            if type(minutes) is not int or minutes <= 0:
                continue
            language = lesson.get("language")
            if language not in {None, "c", "cpp", "python", "java"}:
                continue
            seen.add(content_id)
            records.append(CatalogRecord(
                action_id=f"lesson_{slug}", content_id=slug, version=str(version),
                skill_id=skill_id, domain=skill_id.split(".")[0], kind="lesson",
                minutes=minutes, trust="TRUSTED", publication="PUBLISHED",
                available=True, quality=0.9,
                difficulty_fit=self._difficulty_fit(lesson.get("difficulty", "beginner")),
                prerequisites=prerequisites, language=language,
            ))
        return records

    def _mastery_levels(self, skills: List[dict]) -> Dict[str, int]:
        """Read persisted canonical levels; never convert BKT into mastery."""
        levels: Dict[str, int] = {}
        for skill in skills:
            value = skill.get("mastery_level")
            level = value if type(value) is int and 0 <= value <= 5 else 0
            if isinstance(value, str) and value in {f"level_{i}" for i in range(6)}:
                level = int(value[-1])
            if skill.get("status") == "insufficient_evidence":
                level = 0
            levels[skill["skill_id"]] = level
            name = skill.get("name")
            if isinstance(name, str) and is_canonical(name):
                levels[name] = level
        return levels

    def _difficulty_fit(self, difficulty: str) -> float:
        """Map lesson difficulty to a 0–1 fit score."""
        return {
            "beginner": 0.9,
            "intermediate": 0.8,
            "advanced": 0.7,
            "expert": 0.6,
        }.get(difficulty, 0.8)


# Singleton
daily_planner = DailyPlanner()


# ── Convenience functions ───────────────────────────────────────────────

async def get_daily_plan(
    user_id: str,
    study_budget_minutes: Optional[int] = None,
    target_date: Optional[date] = None,
) -> dict:
    """Convenience wrapper for route handlers.

    Returns the PreparationWorkspace DailyPlan shape: revision, date,
    budget, accounted/scheduled/unallocated/over-budget minutes,
    next_action_id, missions, and targets.
    """
    plan = await daily_planner.generate_daily_plan(
        user_id, study_budget_minutes, target_date
    )
    return {
        "revision": 1,
        "date": plan.date,
        "budget_minutes": plan.study_budget_minutes,
        "accounted_minutes": plan.accounted_minutes,
        "scheduled_minutes": plan.total_estimated_minutes,
        "unallocated_minutes": plan.unallocated_minutes,
        "over_budget_minutes": plan.over_budget_minutes,
        "next_action_id": plan.next_action.id if plan.next_action else None,
        "missions": [
            {
                "id": t.id,
                "title": t.title,
                "domain": t.domain,
                "kind": t.type,
                "content_id": t.content_id,
                "version": t.content_version,
                "to": t.to,
                "estimated_minutes": t.estimated_minutes,
                "status": "planned",
                "reason": t.reason.split("; ") if t.reason else [],
            }
            for t in plan.tasks
        ],
        "targets": plan.targets,
        "plan_status": "proposal",
        "persistence_available": False,
        "tasks": [dict(vars(t)) for t in plan.tasks],
        "study_budget_minutes": plan.study_budget_minutes,
        "total_estimated_minutes": plan.total_estimated_minutes,
        "next_action": dict(vars(plan.next_action)) if plan.next_action else None,
    }
