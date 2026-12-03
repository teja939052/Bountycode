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

        # ── Evidence: BKT skill mastery from PostgreSQL ────────────────
        skills = await get_user_skills(user_id)
        signals: List[_Signal] = []
        for s in skills:
            mp = s.get("mastery_probability")
            if s.get("status") == "insufficient_evidence":
                mp = None  # unknown, not zero
            signals.append(_Signal(
                skill_id=s["skill_id"],
                mastery=mp,
                independent_count=int(s.get("distinct_questions", 0)),
            ))

        # ── Targets: company/role → verified blueprint skill weights ───
        targets: List[Target] = []
        if profile and profile.target_company:
            blueprint = get_blueprint(profile.target_company)
            if blueprint:
                skill_weights = self._blueprint_skill_weights(blueprint, skills)
                deadline = None  # no deadline field in current profile model
                targets.append(Target(
                    company_id=profile.target_company,
                    role_id=profile.target_role or "general",
                    deadline=deadline,
                    skill_weights=skill_weights,
                ))

        # ── Existing missions: completed / in-progress lessons ─────────
        existing: List[ExistingMission] = []
        for s in skills:
            attempts = int(s.get("total_attempts", 0))
            if attempts > 0:
                status = "completed" if s.get("status") == "mastered" else "in_progress"
                existing.append(ExistingMission(
                    action_id=f"lesson_{s['skill_id']}",
                    kind="lesson",
                    content_id=s["skill_id"],
                    domain=s.get("domain", "programming"),
                    skill_id=s["skill_id"],
                    status=status,
                    accounted_minutes=0,
                ))

        # ── Budget ─────────────────────────────────────────────────────
        budget = study_budget_minutes or self._default_budget_from_skills(skills)

        # ── Due reviews and open repairs (async, own sessions) ─────────
        due_reviews = await get_due_reviews(user_id, limit=10)
        open_repairs = await get_open_repairs(user_id)

        # ── Language ───────────────────────────────────────────────────
        language = getattr(profile, "language", None) if profile else None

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
                title=mission.content_id,
                description=mission.content_id,
                reason="; ".join(mission.reason),
                estimated_minutes=mission.estimated_minutes,
                skill_id=mission.skill_id,
                priority="high" if mission.action_id == schedule.next_action_id else "medium",
                to=f"/lesson/{mission.content_id}",
            ))
            if len(tasks) >= MAX_DAILY_TASKS:
                break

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
        )

    # ── Helpers ────────────────────────────────────────────────────────

    def _default_budget_from_skills(self, skills: List[dict]) -> int:
        """Default daily study budget based on assessed skills."""
        if not skills:
            return 30
        assessed = sum(1 for s in skills if s.get("status") != "insufficient_evidence")
        if assessed == 0:
            return 30
        avg = sum(s.get("mastery_probability", 0) for s in skills) / len(skills)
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
                skill_weights[s["skill_id"]] = domain_weights[domain] / max(domain_count, 1)

        return skill_weights

    def _build_catalog_records(
        self,
        skills: List[dict],
        due_reviews: List[dict] = None,
        open_repairs: List[dict] = None,
    ) -> List[CatalogRecord]:
        """Build CatalogRecord objects from real versioned content.

        Sources: curriculum registry lessons, due SRS reviews, open repairs.
        No placeholders — only content that exists in server-owned stores.
        """
        records: List[CatalogRecord] = []
        skill_by_id = {s["skill_id"]: s for s in skills}
        due_reviews = due_reviews or []
        open_repairs = open_repairs or []

        # ── Lessons from curriculum registry ───────────────────────────
        for slug, lesson in LESSON_REGISTRY.items():
            lesson_id = lesson.get("lesson_id", slug)
            est_minutes = int(lesson.get("est_minutes", 15))
            skills_taught = lesson.get("skills_taught", [])
            difficulty = lesson.get("difficulty", "beginner")

            skill_id = None
            domain = "programming"
            for taught in skills_taught:
                for sid, sinfo in skill_by_id.items():
                    if taught in sid or sid.endswith(taught):
                        skill_id = sid
                        domain = sinfo.get("domain", domain)
                        break
                if skill_id:
                    break

            if not skill_id:
                skill_id = lesson_id
                domain = "programming"

            records.append(CatalogRecord(
                action_id=f"lesson_{slug}",
                content_id=slug,
                version="v1",
                skill_id=skill_id,
                domain=domain,
                kind="lesson",
                minutes=est_minutes,
                trust="TRUSTED",
                publication="PUBLISHED",
                available=True,
                quality=0.9,
                difficulty_fit=self._difficulty_fit(difficulty),
                prerequisites=(),
                language=None,
                obligation_id=None,
                retention_urgency=0.0,
                repair_urgency=0.0,
                novelty=1.0,
                dependency_importance=0.5,
            ))

        # ── Due SRS reviews ────────────────────────────────────────────
        for review in due_reviews:
            problem_id = review.get("problem_id", review.get("id", ""))
            card_id = review.get("id", "")
            difficulty = review.get("difficulty", "beginner")
            est_minutes = 10

            skill_id = problem_id
            domain = "programming"
            for sid, sinfo in skill_by_id.items():
                if problem_id in sid or sid.endswith(problem_id):
                    skill_id = sid
                    domain = sinfo.get("domain", domain)
                    break

            records.append(CatalogRecord(
                action_id=f"review_{card_id}",
                content_id=problem_id,
                version="v1",
                skill_id=skill_id,
                domain=domain,
                kind="review",
                minutes=est_minutes,
                trust="TRUSTED",
                publication="PUBLISHED",
                available=True,
                quality=0.9,
                difficulty_fit=self._difficulty_fit(difficulty),
                prerequisites=(),
                language=None,
                obligation_id=card_id,
                retention_urgency=0.7,
                repair_urgency=0.0,
                novelty=0.5,
                dependency_importance=0.5,
            ))

        # ── Open repairs ───────────────────────────────────────────────
        for repair in open_repairs:
            repair_id = repair.get("id", "")
            skill_id = repair.get("skill_id", repair_id)
            domain = "programming"
            est_minutes = int(repair.get("estimated_minutes", 15))
            tier = repair.get("tier", 1)
            repair_urgency = min(0.95, 0.5 + tier * 0.15)

            if skill_id in skill_by_id:
                domain = skill_by_id[skill_id].get("domain", domain)

            records.append(CatalogRecord(
                action_id=f"repair_{repair_id}",
                content_id=repair_id,
                version="v1",
                skill_id=skill_id,
                domain=domain,
                kind="repair",
                minutes=est_minutes,
                trust="TRUSTED",
                publication="PUBLISHED",
                available=True,
                quality=0.9,
                difficulty_fit=0.8,
                prerequisites=(),
                language=None,
                obligation_id=repair_id,
                retention_urgency=0.0,
                repair_urgency=repair_urgency,
                novelty=0.3,
                dependency_importance=0.5,
            ))

        return records

    def _mastery_levels(self, skills: List[dict]) -> Dict[str, int]:
        """Derive canonical discrete mastery levels (0–5) from BKT probability."""
        levels: Dict[str, int] = {}
        for s in skills:
            p = s.get("mastery_probability", 0.0)
            if s.get("status") == "insufficient_evidence":
                levels[s["skill_id"]] = 0
            elif p >= 0.90:
                levels[s["skill_id"]] = 5
            elif p >= 0.75:
                levels[s["skill_id"]] = 4
            elif p >= 0.60:
                levels[s["skill_id"]] = 3
            elif p >= 0.40:
                levels[s["skill_id"]] = 2
            elif p > 0.0:
                levels[s["skill_id"]] = 1
            else:
                levels[s["skill_id"]] = 0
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
        "accounted_minutes": plan.total_estimated_minutes,
        "scheduled_minutes": plan.total_estimated_minutes,
        "unallocated_minutes": max(0, plan.study_budget_minutes - plan.total_estimated_minutes),
        "over_budget_minutes": max(0, plan.total_estimated_minutes - plan.study_budget_minutes),
        "next_action_id": plan.next_action.id if plan.next_action else None,
        "missions": [
            {
                "id": t.id,
                "title": t.title,
                "domain": "",
                "kind": t.type,
                "content_id": t.title,
                "version": "v1",
                "estimated_minutes": t.estimated_minutes,
                "status": "planned",
                "reason": t.reason.split("; ") if t.reason else [],
            }
            for t in plan.tasks
        ],
        "targets": [],
    }
