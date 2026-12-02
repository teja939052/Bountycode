"""Intelligent onboarding service — short adaptive diagnostic + learner profile.

Collects only the information needed to personalize the journey:
- Starting ability (absolute beginner / intermediate / placement-focused)
- Primary programming language
- Available study time
- Placement goals and deadlines
- Existing knowledge
- Career interests

Uses a short adaptive diagnostic when appropriate. Beginners can start
learning without completing an unnecessarily difficult test.

Refines the learner model continuously through actual activity.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID
import hashlib
import json
import logging

from app.database import get_session, AsyncSession
from app.repositories.identity import UserRepository
from app.middleware.auth import get_current_user

logger = logging.getLogger(__name__)

# ─── Onboarding profiles ───────────────────────────────────────────────────

ONBOARDING_PROFILES: Dict[str, Dict[str, Any]] = {
    "absolute_beginner": {
        "label": "Absolute Beginner",
        "description": "New to programming. Start from the very first line of code.",
        "requires_diagnostic": False,
        "starting_skills": ["coding.variables", "coding.types", "coding.conditions"],
        "estimated_weeks": 16,
    },
    "intermediate": {
        "label": "Intermediate Programmer",
        "description": "Knows some programming. Target gaps and build toward placement.",
        "requires_diagnostic": True,
        "starting_skills": [],
        "estimated_weeks": 8,
    },
    "placement_focused": {
        "label": "Placement Focused",
        "description": "Preparing for campus placement. DSA + aptitude + interview prep.",
        "requires_diagnostic": True,
        "starting_skills": [],
        "estimated_weeks": 6,
    },
}

PROGRAMMING_LANGUAGES = [
    {"id": "python", "name": "Python", "beginner_friendly": True},
    {"id": "c", "name": "C", "beginner_friendly": False},
    {"id": "cpp", "name": "C++", "beginner_friendly": False},
    {"id": "java", "name": "Java", "beginner_friendly": False},
]

# ─── Diagnostic questions (short, adaptive) ─────────────────────────────────

DIAGNOSTIC_QUESTIONS: List[Dict[str, Any]] = [
    {
        "id": "diag_variables",
        "skill": "coding.variables",
        "question": "What will this Python code print?\n\nx = 5\ny = 3\nx = y\ny = 7\nprint(x)",
        "options": ["3", "5", "7", "Error"],
        "correct": "3",
        "type": "mcq",
    },
    {
        "id": "diag_conditions",
        "skill": "coding.conditions",
        "question": "What will this print?\n\nscore = 85\nif score >= 90:\n    print('A')\nelif score >= 80:\n    print('B')\nelse:\n    print('C')",
        "options": ["A", "B", "C", "Error"],
        "correct": "B",
        "type": "mcq",
    },
    {
        "id": "diag_loops",
        "skill": "coding.loops",
        "question": "What will this print?\n\ntotal = 0\nfor i in range(1, 4):\n    total = total + i\nprint(total)",
        "options": ["3", "6", "10", "Error"],
        "correct": "6",
        "type": "mcq",
    },
    {
        "id": "diag_arrays",
        "skill": "coding.lists",
        "question": "What is the index of the first element in a Python list?",
        "options": ["0", "1", "-1", "It varies"],
        "correct": "0",
        "type": "mcq",
    },
    {
        "id": "diag_functions",
        "skill": "coding.functions",
        "question": "What does a `return` statement do in a function?",
        "options": [
            "Ends the program",
            "Sends a value back to the caller",
            "Prints to console",
            "Creates a variable",
        ],
        "correct": "Sends a value back to the caller",
        "type": "mcq",
    },
]


@dataclass
class OnboardingInput:
    """Input collected during onboarding."""
    preparation_level: str  # absolute_beginner | intermediate | placement_focused
    primary_language: str  # python | c | cpp | java
    target_companies: List[str] = field(default_factory=list)
    deadline_days: Optional[int] = None
    study_time_minutes_per_day: Optional[int] = None
    study_days_per_week: Optional[int] = None
    previous_preparation: Optional[str] = None
    career_goals: List[str] = field(default_factory=list)
    diagnostic_answers: Optional[Dict[str, Any]] = None


@dataclass
class OnboardingResult:
    """Result of onboarding — learner profile + first recommendations."""
    user_id: str
    profile: Dict[str, Any]
    starting_ability: str  # beginner | intermediate | advanced
    primary_language: str
    diagnostic_required: bool
    diagnostic_questions: List[Dict[str, Any]]
    recommended_first_lesson: Optional[Dict[str, Any]]
    daily_study_minutes: int
    estimated_weeks: int
    next_steps: List[str]


class OnboardingIntelligence:
    """Intelligent onboarding — adaptive diagnostic + learner profiling."""

    def __init__(self):
        self._version = "onboarding-v1"

    def select_profile(
        self,
        preparation_level: str,
    ) -> Dict[str, Any]:
        """Select the onboarding profile based on preparation level."""
        profile = ONBOARDING_PROFILES.get(preparation_level)
        if not profile:
            profile = ONBOARDING_PROFILES["absolute_beginner"]
        return dict(profile)

    def select_diagnostic_questions(
        self,
        profile: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """Select diagnostic questions based on profile.

        Absolute beginners get no diagnostic — they start learning immediately.
        Intermediate and placement-focused get a short adaptive diagnostic.
        """
        if not profile.get("requires_diagnostic", False):
            return []

        # Return all diagnostic questions; the frontend adapts based on answers
        return [
            {
                "id": q["id"],
                "skill": q["skill"],
                "question": q["question"],
                "options": q.get("options"),
                "type": q["type"],
            }
            for q in DIAGNOSTIC_QUESTIONS
        ]

    def grade_diagnostic(
        self,
        answers: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Grade diagnostic answers and determine starting ability."""
        correct = 0
        total = 0
        skill_scores: Dict[str, List[bool]] = {}

        for q in DIAGNOSTIC_QUESTIONS:
            qid = q["id"]
            if qid not in answers:
                continue
            total += 1
            user_answer = answers[qid]
            is_correct = str(user_answer) == str(q["correct"])
            if is_correct:
                correct += 1
            skill_scores.setdefault(q["skill"], []).append(is_correct)

        accuracy = correct / total if total > 0 else 0.0

        # Determine starting ability
        if total == 0:
            starting_ability = "beginner"
        elif accuracy >= 0.80:
            starting_ability = "intermediate"
        elif accuracy >= 0.50:
            starting_ability = "beginner_plus"
        else:
            starting_ability = "absolute_beginner"

        # Per-skill results
        skill_results = {}
        for skill, results in skill_scores.items():
            acc = sum(1 for r in results if r) / len(results) if results else 0
            skill_results[skill] = {
                "accuracy": round(acc, 2),
                "attempts": len(results),
                "mastered": acc >= 0.80,
            }

        return {
            "starting_ability": starting_ability,
            "accuracy": round(accuracy, 2),
            "correct": correct,
            "total": total,
            "skill_results": skill_results,
        }

    def compute_daily_study_minutes(
        self,
        study_time_minutes_per_day: Optional[int],
        preparation_level: str,
    ) -> int:
        """Compute realistic daily study minutes."""
        if study_time_minutes_per_day:
            return max(15, min(study_time_minutes_per_day, 180))

        defaults = {
            "absolute_beginner": 30,
            "intermediate": 45,
            "placement_focused": 60,
        }
        return defaults.get(preparation_level, 30)

    def recommend_first_lesson(
        self,
        profile: Dict[str, Any],
        diagnostic_result: Optional[Dict[str, Any]] = None,
    ) -> Optional[Dict[str, Any]]:
        """Recommend the first lesson based on profile and diagnostic."""
        starting_skills = profile.get("starting_skills", [])

        if diagnostic_result and diagnostic_result.get("skill_results"):
            # Find weakest skill from diagnostic
            weakest = None
            weakest_acc = 1.0
            for skill, result in diagnostic_result["skill_results"].items():
                if not result["mastered"] and result["accuracy"] < weakest_acc:
                    weakest_acc = result["accuracy"]
                    weakest = skill
            if weakest:
                starting_skills = [weakest] + [s for s in starting_skills if s != weakest]

        if starting_skills:
            return {
                "skill_id": starting_skills[0],
                "title": f"Start with {starting_skills[0].replace('.', ' ').title()}",
                "type": "lesson",
                "estimated_minutes": 20,
                "reason": "This is your first step — build the foundation.",
            }

        return None

    async def persist_profile(
        self,
        session: AsyncSession,
        user_id: UUID,
        input_data: OnboardingInput,
        diagnostic_result: Optional[Dict[str, Any]],
        result: OnboardingResult,
    ) -> None:
        """Persist the onboarding profile to the user record."""
        repo = UserRepository(session)
        try:
            user = await repo.get_by_id(user_id)
            if not user:
                return

            onboarding = {
                "completed": True,
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "preparation_level": input_data.preparation_level,
                "primary_language": input_data.primary_language,
                "target_companies": input_data.target_companies,
                "deadline_days": input_data.deadline_days,
                "study_time_minutes_per_day": input_data.study_time_minutes_per_day,
                "study_days_per_week": input_data.study_days_per_week,
                "previous_preparation": input_data.previous_preparation,
                "career_goals": input_data.career_goals,
                "starting_ability": result.starting_ability,
                "diagnostic_result": diagnostic_result,
                "profile_version": self._version,
            }

            await repo.update(user_id, {"onboarding": onboarding})
        except Exception as exc:
            logger.warning("Failed to persist onboarding profile: %s", exc)


# Singleton
onboarding_intelligence = OnboardingIntelligence()


# ── Convenience functions ────────────────────────────────────────────────

async def start_onboarding(
    user_id: str,
    preparation_level: str,
    primary_language: str,
    target_companies: Optional[List[str]] = None,
    deadline_days: Optional[int] = None,
    study_time_minutes_per_day: Optional[int] = None,
    study_days_per_week: Optional[int] = None,
    previous_preparation: Optional[str] = None,
    career_goals: Optional[List[str]] = None,
    diagnostic_answers: Optional[Dict[str, Any]] = None,
) -> dict:
    """Start or continue intelligent onboarding.

    Returns the learner profile, diagnostic questions (if needed), and
    first lesson recommendation.
    """
    profile = onboarding_intelligence.select_profile(preparation_level)

    # Grade diagnostic if provided
    diagnostic_result = None
    if diagnostic_answers:
        diagnostic_result = onboarding_intelligence.grade_diagnostic(diagnostic_answers)
        # Update starting ability from diagnostic
        if diagnostic_result.get("starting_ability"):
            # Use diagnostic result to refine the profile
            pass

    diagnostic_questions = onboarding_intelligence.select_diagnostic_questions(profile)
    daily_minutes = onboarding_intelligence.compute_daily_study_minutes(
        study_time_minutes_per_day, preparation_level
    )
    first_lesson = onboarding_intelligence.recommend_first_lesson(
        profile, diagnostic_result
    )

    result = OnboardingResult(
        user_id=user_id,
        profile=profile,
        starting_ability=diagnostic_result.get("starting_ability", "beginner")
        if diagnostic_result else "beginner",
        primary_language=primary_language,
        diagnostic_required=profile.get("requires_diagnostic", False),
        diagnostic_questions=diagnostic_questions,
        recommended_first_lesson=first_lesson,
        daily_study_minutes=daily_minutes,
        estimated_weeks=profile.get("estimated_weeks", 8),
        next_steps=_build_next_steps(profile, diagnostic_result, first_lesson),
    )

    # Persist to database
    async with get_session() as session:
        user_id_uuid = None
        try:
            user_id_uuid = UUID(user_id)
        except (ValueError, AttributeError):
            pass
        if user_id_uuid:
            input_data = OnboardingInput(
                preparation_level=preparation_level,
                primary_language=primary_language,
                target_companies=target_companies or [],
                deadline_days=deadline_days,
                study_time_minutes_per_day=study_time_minutes_per_day,
                study_days_per_week=study_days_per_week,
                previous_preparation=previous_preparation,
                career_goals=career_goals or [],
                diagnostic_answers=diagnostic_answers,
            )
            await onboarding_intelligence.persist_profile(
                session, user_id_uuid, input_data, diagnostic_result, result
            )

    return {
        "user_id": user_id,
        "profile": result.profile,
        "starting_ability": result.starting_ability,
        "primary_language": result.primary_language,
        "diagnostic_required": result.diagnostic_required,
        "diagnostic_questions": result.diagnostic_questions,
        "recommended_first_lesson": result.recommended_first_lesson,
        "daily_study_minutes": result.daily_study_minutes,
        "estimated_weeks": result.estimated_weeks,
        "next_steps": result.next_steps,
    }


def _build_next_steps(
    profile: Dict[str, Any],
    diagnostic_result: Optional[Dict[str, Any]],
    first_lesson: Optional[Dict[str, Any]],
) -> List[str]:
    """Build student-facing next steps."""
    steps = []
    if not profile.get("requires_diagnostic", False):
        steps.append("Start your first lesson — no test needed.")
    else:
        steps.append("Complete the short diagnostic to pinpoint your starting point.")

    if first_lesson:
        steps.append(f"Begin with: {first_lesson['title']}")

    steps.append("Practice daily — consistency builds skill.")
    steps.append("Captain Byte is available when you get stuck.")
    return steps
