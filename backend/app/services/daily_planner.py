"""Daily planning and timetable system.

Generates realistic daily study sessions based on:
- Student's starting ability and skill levels (BKT mastery),
- Available study time,
- Placement goals and deadlines,
- Due SRS reviews,
- Open repair missions.

Balances new programming knowledge, practical application, DSA,
aptitude, reasoning, core CS, verbal preparation, revision, projects.

Adapts the balance to the student's stage and goals. Respects actual study
time. Does not overload students with dozens of tasks. Handles missed days
without creating impossible catch-up schedules.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone, date, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID
import logging

from app.database import get_session, AsyncSession
from app.repositories.identity import UserRepository
from app.services.skill_assessment import get_user_skills
from app.services.adaptive_learning import get_due_reviews, get_open_repairs

logger = logging.getLogger(__name__)

# ─── Daily balance templates by student stage ──────────────────────────────

DAILY_BALANCE: Dict[str, Dict[str, float]] = {
    "absolute_beginner": {
        "new_learning": 0.45,      # New programming concepts
        "practical_application": 0.30,  # Guided coding practice
        "dsa": 0.00,               # No DSA yet
        "aptitude": 0.00,
        "reasoning": 0.00,
        "core_cs": 0.00,
        "verbal": 0.00,
        "revision": 0.15,          # Review what was learned
        "projects": 0.10,          # Tiny starter projects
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


class DailyPlanner:
    """Generates daily study plans."""

    def __init__(self):
        self._version = "daily-planner-v1"

    async def generate_daily_plan(
        self,
        user_id: str,
        study_budget_minutes: Optional[int] = None,
        target_date: Optional[date] = None,
    ) -> DailyPlan:
        """Generate a personalized daily study plan.

        Args:
            user_id: The student's user ID.
            study_budget_minutes: Available study time in minutes.
            target_date: Date for the plan (defaults to today).

        Returns:
            DailyPlan with tasks, total time, and next action.
        """
        target_date = target_date or date.today()

        # Get user's skill levels
        skills = await get_user_skills(user_id)

        # Determine student stage
        stage = self._determine_stage(skills)
        balance = DAILY_BALANCE.get(stage, DAILY_BALANCE["absolute_beginner"])

        # Get study budget
        if study_budget_minutes is None:
            study_budget_minutes = self._default_budget(stage)

        # Get due reviews and open repairs
        due_reviews = await get_due_reviews(user_id, limit=5)
        open_repairs = await get_open_repairs(user_id)

        # Determine missed days (simple check - would be more sophisticated
        # with actual daily completion tracking)
        missed_days = 0  # TODO: track from daily_completion records

        # Build tasks
        tasks: List[DailyTask] = []
        remaining_minutes = study_budget_minutes

        # 1. Open repairs first (highest priority - unblock learning)
        for repair in open_repairs[:2]:
            if remaining_minutes >= MIN_TASK_MINUTES:
                minutes = min(repair.get("estimated_minutes", 15), remaining_minutes)
                tasks.append(DailyTask(
                    id=f"repair_{repair['id']}",
                    type="repair",
                    title=repair.get("title", "Repair mission"),
                    description=repair.get("description", "Fix the gap before retesting."),
                    reason="Repair mission — fix the gap before retesting.",
                    estimated_minutes=minutes,
                    skill_id=repair.get("skill_id"),
                    to="/practice",
                    priority="high",
                ))
                remaining_minutes -= minutes

        # 2. Due SRS reviews (retention)
        for review in due_reviews[:2]:
            if remaining_minutes >= MIN_TASK_MINUTES:
                minutes = min(10, remaining_minutes)
                tasks.append(DailyTask(
                    id=f"review_{review['id']}",
                    type="review",
                    title=f"Review: {review.get('problem_id', 'concept')}",
                    description="Due for spaced repetition — keep it fresh.",
                    reason="Due for spaced repetition.",
                    estimated_minutes=minutes,
                    skill_id=None,
                    to="/practice",
                    priority="medium",
                ))
                remaining_minutes -= minutes

        # 3. Balance remaining time across categories
        category_minutes = self._allocate_minutes(
            remaining_minutes, balance, stage
        )

        # 4. New learning (weakest skills first)
        weak_skills = [s for s in skills if s["mastery_probability"] < 0.60]
        weak_skills.sort(key=lambda s: s["mastery_probability"])

        new_learning_minutes = category_minutes["new_learning"]
        if new_learning_minutes > 0 and weak_skills and remaining_minutes > 0:
            skill = weak_skills[0]
            minutes = min(int(new_learning_minutes), remaining_minutes, 25)
            if minutes >= MIN_TASK_MINUTES:
                tasks.append(DailyTask(
                    id=f"learn_{skill['skill_id']}",
                    type="lesson",
                    title=f"Learn: {skill['name']}",
                    description=f"Build your understanding of {skill['topic']}.",
                    reason=f"Mastery at {round(skill['mastery_probability'] * 100)}% — needs reinforcement.",
                    estimated_minutes=minutes,
                    skill_id=skill["skill_id"],
                    to=f"/lesson/{skill['skill_id']}",
                    priority="high",
                ))
                remaining_minutes -= minutes

        # 5. Practical application
        practical_minutes = category_minutes["practical_application"]
        if practical_minutes > 0 and remaining_minutes > 0:
            minutes = min(int(practical_minutes), remaining_minutes, 20)
            if minutes >= MIN_TASK_MINUTES:
                tasks.append(DailyTask(
                    id="practice_code",
                    type="practice",
                    title="Guided coding practice",
                    description="Apply what you learned with hands-on coding.",
                    reason="Practical application builds independence.",
                    estimated_minutes=minutes,
                    to="/practice",
                    priority="medium",
                ))
                remaining_minutes -= minutes

        # 6. DSA
        dsa_minutes = category_minutes["dsa"]
        if dsa_minutes > 0 and stage in ("intermediate", "placement_focused") and remaining_minutes > 0:
            minutes = min(int(dsa_minutes), remaining_minutes, 20)
            if minutes >= MIN_TASK_MINUTES:
                tasks.append(DailyTask(
                    id="dsa_practice",
                    type="practice",
                    title="DSA pattern practice",
                    description="Work on algorithmic patterns and problem recognition.",
                    reason="DSA is essential for placement interviews.",
                    estimated_minutes=minutes,
                    to="/practice",
                    priority="medium",
                ))
                remaining_minutes -= minutes

        # 7. Aptitude
        aptitude_minutes = category_minutes["aptitude"]
        if aptitude_minutes > 0 and stage == "placement_focused" and remaining_minutes > 0:
            minutes = min(int(aptitude_minutes), remaining_minutes, 15)
            if minutes >= MIN_TASK_MINUTES:
                tasks.append(DailyTask(
                    id="aptitude_practice",
                    type="practice",
                    title="Aptitude practice",
                    description="Quantitative and logical reasoning for placement tests.",
                    reason="Aptitude is part of most placement assessments.",
                    estimated_minutes=minutes,
                    to="/aptitude",
                    priority="medium",
                ))
                remaining_minutes -= minutes

        # 8. Revision
        revision_minutes = category_minutes["revision"]
        if revision_minutes > 0 and remaining_minutes > 0:
            minutes = min(int(revision_minutes), remaining_minutes, 15)
            if minutes >= MIN_TASK_MINUTES:
                tasks.append(DailyTask(
                    id="revision",
                    type="review",
                    title="Revision",
                    description="Review recently learned concepts.",
                    reason="Spaced repetition keeps knowledge durable.",
                    estimated_minutes=minutes,
                    to="/progress",
                    priority="low",
                ))
                remaining_minutes -= minutes

        # 9. Projects
        project_minutes = category_minutes["projects"]
        if project_minutes > 0 and remaining_minutes > 0:
            minutes = min(int(project_minutes), remaining_minutes, 20)
            if minutes >= MIN_TASK_MINUTES:
                tasks.append(DailyTask(
                    id="project",
                    type="project",
                    title="Practical project",
                    description="Apply knowledge to a real mini-project.",
                    reason="Projects build practical confidence.",
                    estimated_minutes=minutes,
                    to="/projects",
                    priority="low",
                ))
                remaining_minutes -= minutes

        # Limit to max tasks
        tasks = tasks[:MAX_DAILY_TASKS]

        # Compute total
        total_minutes = sum(t.estimated_minutes for t in tasks)

        # Determine next action (first high-priority task, or first task)
        next_action = None
        for t in tasks:
            if t.priority == "high":
                next_action = t
                break
        if not next_action and tasks:
            next_action = tasks[0]

        # Build catch-up note if missed days
        catch_up_note = None
        if missed_days > 0:
            catch_up_note = (
                f"You've missed {missed_days} day(s). No need to catch up all at once — "
                "just resume today's plan. Consistency matters more than catching up."
            )

        return DailyPlan(
            user_id=user_id,
            date=target_date.isoformat(),
            total_estimated_minutes=total_minutes,
            tasks=tasks,
            study_budget_minutes=study_budget_minutes,
            balance_applied=balance,
            next_action=next_action,
            missed_days=missed_days,
            catch_up_note=catch_up_note,
        )

    # ── Helpers ─────────────────────────────────────────────────────────

    def _determine_stage(self, skills: List[dict]) -> str:
        """Determine the student's stage from skill mastery."""
        if not skills:
            return "absolute_beginner"

        probs = [s["mastery_probability"] for s in skills]
        avg = sum(probs) / len(probs) if probs else 0

        assessed = sum(1 for s in skills if s["status"] != "insufficient_evidence")
        if assessed == 0:
            return "absolute_beginner"

        if avg < 0.30:
            return "absolute_beginner"
        if avg < 0.55:
            return "beginner_plus"
        if avg < 0.75:
            return "intermediate"
        return "placement_focused"

    def _default_budget(self, stage: str) -> int:
        """Default daily study budget by stage."""
        return {
            "absolute_beginner": 30,
            "beginner_plus": 45,
            "intermediate": 60,
            "placement_focused": 75,
        }.get(stage, 30)

    def _allocate_minutes(
        self,
        total_minutes: int,
        balance: Dict[str, float],
        stage: str,
    ) -> Dict[str, int]:
        """Allocate minutes across categories based on balance percentages."""
        allocation: Dict[str, int] = {}
        remaining = total_minutes

        for category, pct in balance.items():
            minutes = int(total_minutes * pct)
            allocation[category] = minutes
            remaining -= minutes

        # Distribute any rounding remainder to the largest category
        if remaining > 0:
            largest = max(balance, key=balance.get)
            allocation[largest] = allocation.get(largest, 0) + remaining

        return allocation


# Singleton
daily_planner = DailyPlanner()


# ── Convenience functions ───────────────────────────────────────────────

async def get_daily_plan(
    user_id: str,
    study_budget_minutes: Optional[int] = None,
    target_date: Optional[date] = None,
) -> dict:
    """Convenience wrapper for route handlers."""
    plan = await daily_planner.generate_daily_plan(
        user_id, study_budget_minutes, target_date
    )
    return {
        "user_id": plan.user_id,
        "date": plan.date,
        "total_estimated_minutes": plan.total_estimated_minutes,
        "study_budget_minutes": plan.study_budget_minutes,
        "tasks": [
            {
                "id": t.id,
                "type": t.type,
                "title": t.title,
                "description": t.description,
                "reason": t.reason,
                "estimated_minutes": t.estimated_minutes,
                "skill_id": t.skill_id,
                "question_id": t.question_id,
                "to": t.to,
                "priority": t.priority,
            }
            for t in plan.tasks
        ],
        "balance_applied": plan.balance_applied,
        "next_action": {
            "id": plan.next_action.id,
            "type": plan.next_action.type,
            "title": plan.next_action.title,
            "to": plan.next_action.to,
        } if plan.next_action else None,
        "missed_days": plan.missed_days,
        "catch_up_note": plan.catch_up_note,
    }
