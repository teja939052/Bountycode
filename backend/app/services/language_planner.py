"""Language-specific daily mission and roadmap planning.

Extends the canonical DailyPlanner with programming-language-specific
daily missions and personalized roadmaps for C, C++, Python, Java.

All planning is deterministic — driven by BKT mastery, prerequisite
graph, misconception repair needs, and student goals. No LLM involved
in plan generation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID
import logging

from app.database import get_session, AsyncSession
from app.repositories.identity import UserRepository
from app.services.skill_assessment import get_user_skills
from app.services.adaptive_learning import get_due_reviews, get_open_repairs
from app.services.daily_planner import DailyPlanner as CanonicalDailyPlanner, DailyTask, DailyPlan
from app.services.prerequisite_graph import (
    SKILL_PREREQUISITES, build_prerequisite_plan, validate_prerequisite_graph,
)
from app.services.misconception_intelligence import LANGUAGE_MISCONCEPTIONS, diagnose_misconceptions

logger = logging.getLogger(__name__)

# ── Language skill groups ─────────────────────────────────────────────────

LANGUAGE_DOMAINS = ("c", "cpp", "python", "java")

LANGUAGE_SKILL_GROUPS: Dict[str, List[str]] = {
    "c": [
        "c.variables", "c.operators", "c.conditionals", "c.loops",
        "c.functions", "c.arrays_c", "c.strings_c", "c.pointers",
        "c.memory_addresses", "c.dynamic_memory", "c.structs",
        "c.file_io_c", "c.preprocessor", "c.bitwise_operations_c",
        "c.type_casting_c", "c.undefined_behavior",
    ],
    "cpp": [
        "cpp.classes_objects", "cpp.inheritance", "cpp.polymorphism",
        "cpp.encapsulation", "cpp.constructors_destructors",
        "cpp.operator_overloading", "cpp.templates",
        "cpp.stl_containers", "cpp.stl_algorithms",
        "cpp.object_lifetime", "cpp.move_semantics", "cpp.smart_pointers",
        "cpp.namespaces", "cpp.exception_handling_cpp",
    ],
    "python": [
        "python.variables", "python.mutable_immutable", "python.object_references",
        "python.decorators", "python.generators", "python.context_managers",
        "python.list_comprehensions", "python.dunder_methods",
        "python.multiple_inheritance", "python.garbage_collection",
        "python.gil", "python.pip_modules", "python.virtual_environments",
        "python.functions", "python.lists", "python.dicts", "python.sets",
        "python.strings", "python.conditionals", "python.loops",
        "python.scope", "python.expressions", "python.comparisons",
        "python.boolean", "python.branching", "python.while",
        "python.for_loops", "python.nested_loops", "python.loop_control",
        "python.arrays", "python.return_values", "python.composition",
        "python.dictionaries", "python.data_organization", "python.collections",
        "python.oop_classes", "python.inheritance", "python.oop",
        "python.recursion", "python.debugging",
    ],
    "java": [
        "java.jvm_architecture", "java.bytecode", "java.jre_jdk",
        "java.classes_objects_java", "java.inheritance_java",
        "java.interfaces", "java.abstract_classes",
        "java.method_overloading", "java.method_overriding",
        "java.exception_handling_java", "java.collections_framework",
        "java.streams_lambda", "java.multithreading",
        "java.garbage_collection_java", "java.access_modifiers",
        "java.static_keyword", "java.final_keyword",
        "java.strings", "java.arrays", "java.packages",
    ],
}

# Shared coding foundation skills that apply across all languages
SHARED_CODING_SKILLS: List[str] = [
    "coding.variables", "coding.types", "coding.conditions", "coding.booleans",
    "coding.loops", "coding.functions", "coding.parameters", "coding.return",
    "coding.expressions", "coding.comparisons", "coding.boolean",
    "coding.strings", "coding.scope", "coding.debugging",
]


@dataclass
class LanguageDailyTask:
    """A single language daily mission task."""
    id: str
    type: str  # lesson | practice | review | repair | assessment | project
    title: str
    description: str
    reason: str
    estimated_minutes: int
    language: str  # c | cpp | python | java | shared
    skill_id: Optional[str] = None
    question_id: Optional[str] = None
    to: Optional[str] = None  # navigation target
    priority: str = "medium"  # high | medium | low


@dataclass
class LanguageDailyPlan:
    """Complete language daily plan for a student."""
    user_id: str
    language: str
    date: str
    total_estimated_minutes: int
    tasks: List[LanguageDailyTask]
    study_budget_minutes: int
    balance_applied: Dict[str, float]
    next_action: Optional[LanguageDailyTask] = None
    missed_days: int = 0
    catch_up_note: Optional[str] = None


@dataclass
class RoadmapMilestone:
    """A roadmap milestone."""
    day: int
    readiness: float
    label: str


@dataclass
class LanguageRoadmapMission:
    """A single roadmap mission."""
    title: str
    category: str
    topic: str
    pattern: str
    minutes: int
    question_count: int
    difficulty: str
    company_relevance: str
    reason: str


@dataclass
class LanguageRoadmap:
    """Complete language roadmap."""
    language: str
    timeline_days: int
    daily_minutes: int
    overall_readiness: float
    domain_scores: Dict[str, float]
    missions: List[LanguageRoadmapMission]
    milestones: List[RoadmapMilestone]
    next_focus: str


class LanguageDailyPlanner:
    """Generates language-specific daily study plans."""

    def __init__(self):
        self._version = "language-daily-planner-v1"
        self._canonical = CanonicalDailyPlanner()

    async def generate_language_daily_plan(
        self,
        user_id: str,
        language: str,
        study_budget_minutes: Optional[int] = None,
        target_date: Optional[date] = None,
    ) -> LanguageDailyPlan:
        """Generate a personalized daily plan for a specific programming language.

        Args:
            user_id: The student's user ID.
            language: Programming language (c, cpp, python, java).
            study_budget_minutes: Available study time in minutes.
            target_date: Date for the plan (defaults to today).

        Returns:
            LanguageDailyPlan with language-specific tasks.
        """
        if language not in LANGUAGE_DOMAINS:
            raise ValueError(f"unknown_language: {language}")

        target_date = target_date or date.today()

        # Get user's skill levels
        skills = await get_user_skills(user_id)

        # Filter skills to this language
        lang_skills = [s for s in skills if s["skill_id"] in LANGUAGE_SKILL_GROUPS.get(language, [])]
        shared_skills = [s for s in skills if s["skill_id"] in SHARED_CODING_SKILLS]

        # Determine study budget
        if study_budget_minutes is None:
            study_budget_minutes = self._default_budget(lang_skills, shared_skills)

        # Get due reviews and open repairs for this language
        due_reviews = await get_due_reviews(user_id, limit=5)
        open_repairs = await get_open_repairs(user_id)

        # Filter repairs to this language
        lang_repairs = [
            r for r in open_repairs
            if r.get("skill_id") in LANGUAGE_SKILL_GROUPS.get(language, [])
        ]
        shared_repairs = [
            r for r in open_repairs
            if r.get("skill_id") in SHARED_CODING_SKILLS
        ]

        # Build tasks
        tasks: List[LanguageDailyTask] = []
        remaining_minutes = study_budget_minutes

        # 1. Open repairs first (highest priority - unblock learning)
        all_repairs = lang_repairs + shared_repairs
        for repair in all_repairs[:2]:
            if remaining_minutes >= 10:
                minutes = min(repair.get("estimated_minutes", 15), remaining_minutes)
                repair_lang = language if repair.get("skill_id") in LANGUAGE_SKILL_GROUPS.get(language, []) else "shared"
                tasks.append(LanguageDailyTask(
                    id=f"repair_{repair['id']}",
                    type="repair",
                    title=repair.get("title", "Repair mission"),
                    description=repair.get("description", "Fix the gap before retesting."),
                    reason="Repair mission — fix the gap before retesting.",
                    estimated_minutes=minutes,
                    language=repair_lang,
                    skill_id=repair.get("skill_id"),
                    to="/practice",
                    priority="high",
                ))
                remaining_minutes -= minutes

        # 2. Due SRS reviews (retention)
        lang_reviews = [r for r in due_reviews if r.get("skill_id") in LANGUAGE_SKILL_GROUPS.get(language, [])]
        shared_reviews = [r for r in due_reviews if r.get("skill_id") in SHARED_CODING_SKILLS]
        all_reviews = lang_reviews + shared_reviews
        for review in all_reviews[:2]:
            if remaining_minutes >= 10:
                minutes = min(10, remaining_minutes)
                review_lang = language if review.get("skill_id") in LANGUAGE_SKILL_GROUPS.get(language, []) else "shared"
                tasks.append(LanguageDailyTask(
                    id=f"review_{review['id']}",
                    type="review",
                    title=f"Review: {review.get('problem_id', 'concept')}",
                    description="Due for spaced repetition — keep it fresh.",
                    reason="Due for spaced repetition.",
                    estimated_minutes=minutes,
                    language=review_lang,
                    to="/practice",
                    priority="medium",
                ))
                remaining_minutes -= minutes

        # 3. New learning (weakest language skills first)
        weak_lang_skills = [s for s in lang_skills if s["mastery_probability"] < 0.60]
        weak_lang_skills.sort(key=lambda s: s["mastery_probability"])

        learning_minutes = int(study_budget_minutes * 0.40)
        if learning_minutes > 0 and weak_lang_skills and remaining_minutes > 0:
            skill = weak_lang_skills[0]
            minutes = min(learning_minutes, remaining_minutes, 25)
            if minutes >= 10:
                tasks.append(LanguageDailyTask(
                    id=f"learn_{skill['skill_id']}",
                    type="lesson",
                    title=f"Learn: {skill['name']}",
                    description=f"Build your understanding of {skill['topic']} in {language}.",
                    reason=f"Mastery at {round(skill['mastery_probability'] * 100)}% — needs reinforcement.",
                    estimated_minutes=minutes,
                    language=language,
                    skill_id=skill["skill_id"],
                    to=f"/lesson/{skill['skill_id']}",
                    priority="high",
                ))
                remaining_minutes -= minutes

        # 4. Practical application (language-specific coding)
        practical_minutes = int(study_budget_minutes * 0.30)
        if practical_minutes > 0 and remaining_minutes > 0:
            minutes = min(practical_minutes, remaining_minutes, 20)
            if minutes >= 10:
                tasks.append(LanguageDailyTask(
                    id="practice_code",
                    type="practice",
                    title=f"Guided {language} coding practice",
                    description=f"Apply what you learned with hands-on {language} coding.",
                    reason="Practical application builds independence.",
                    estimated_minutes=minutes,
                    language=language,
                    to="/practice",
                    priority="medium",
                ))
                remaining_minutes -= minutes

        # 5. Debugging challenge
        debug_minutes = int(study_budget_minutes * 0.15)
        if debug_minutes > 0 and remaining_minutes > 0:
            minutes = min(debug_minutes, remaining_minutes, 15)
            if minutes >= 10:
                tasks.append(LanguageDailyTask(
                    id="debug_challenge",
                    type="practice",
                    title=f"{language} debugging challenge",
                    description="Find and fix bugs in code snippets.",
                    reason="Debugging builds deep understanding.",
                    estimated_minutes=minutes,
                    language=language,
                    to="/practice",
                    priority="medium",
                ))
                remaining_minutes -= minutes

        # 6. Revision
        revision_minutes = int(study_budget_minutes * 0.10)
        if revision_minutes > 0 and remaining_minutes > 0:
            minutes = min(revision_minutes, remaining_minutes, 10)
            if minutes >= 10:
                tasks.append(LanguageDailyTask(
                    id="revision",
                    type="review",
                    title="Revision",
                    description="Review recently learned concepts.",
                    reason="Spaced repetition keeps knowledge durable.",
                    estimated_minutes=minutes,
                    language=language,
                    to="/progress",
                    priority="low",
                ))
                remaining_minutes -= minutes

        # Limit to max tasks
        tasks = tasks[:6]

        # Compute total
        total_minutes = sum(t.estimated_minutes for t in tasks)

        # Determine next action
        next_action = None
        for t in tasks:
            if t.priority == "high":
                next_action = t
                break
        if not next_action and tasks:
            next_action = tasks[0]

        # Determine student stage
        all_skill_probs = [s["mastery_probability"] for s in lang_skills]
        avg = sum(all_skill_probs) / len(all_skill_probs) if all_skill_probs else 0
        assessed = sum(1 for s in lang_skills if s["status"] != "insufficient_evidence")
        if assessed == 0:
            stage = "absolute_beginner"
        elif avg < 0.30:
            stage = "absolute_beginner"
        elif avg < 0.55:
            stage = "beginner_plus"
        elif avg < 0.75:
            stage = "intermediate"
        else:
            stage = "placement_focused"

        # Catch-up note
        catch_up_note = None

        return LanguageDailyPlan(
            user_id=user_id,
            language=language,
            date=target_date.isoformat(),
            total_estimated_minutes=total_minutes,
            tasks=tasks,
            study_budget_minutes=study_budget_minutes,
            balance_applied={
                "repair": 0.25,
                "review": 0.10,
                "new_learning": 0.40,
                "practical_application": 0.30,
                "debugging": 0.15,
                "revision": 0.10,
            },
            next_action=next_action,
            missed_days=0,
            catch_up_note=catch_up_note,
        )

    def _default_budget(
        self,
        lang_skills: List[dict],
        shared_skills: List[dict],
    ) -> int:
        """Default daily study budget based on assessed skills."""
        all_skills = lang_skills + shared_skills
        if not all_skills:
            return 30
        assessed = sum(1 for s in all_skills if s["status"] != "insufficient_evidence")
        if assessed == 0:
            return 30
        avg = sum(s["mastery_probability"] for s in all_skills) / len(all_skills)
        if avg < 0.30:
            return 30
        if avg < 0.55:
            return 45
        if avg < 0.75:
            return 60
        return 75


# ── Language roadmap ─────────────────────────────────────────────────────


def _language_skill_topics(language: str) -> List[str]:
    """Return topic areas for a language."""
    topic_map = {
        "c": ["variables", "operators", "conditionals", "loops", "functions",
              "arrays", "strings", "pointers", "memory", "structs", "file_io",
              "preprocessor", "bitwise", "type_casting", "undefined_behavior"],
        "cpp": ["classes", "inheritance", "polymorphism", "encapsulation",
                "constructors", "operator_overloading", "templates",
                "stl_containers", "stl_algorithms", "object_lifetime",
                "move_semantics", "smart_pointers", "namespaces", "exceptions"],
        "python": ["variables", "mutability", "references", "decorators",
                   "generators", "context_managers", "list_comprehensions",
                   "dunder_methods", "multiple_inheritance", "gc", "gil",
                   "pip", "virtual_env", "functions", "lists", "dicts",
                   "sets", "strings", "conditionals", "loops", "scope",
                   "expressions", "comparisons", "boolean", "branching",
                   "while", "for", "nested_loops", "loop_control",
                   "arrays", "return_values", "composition", "dictionaries",
                   "data_organization", "collections", "oop_classes",
                   "inheritance", "oop", "recursion", "debugging"],
        "java": ["jvm", "bytecode", "jre_jdk", "classes", "inheritance",
                 "interfaces", "abstract_classes", "method_overloading",
                 "method_overriding", "exceptions", "collections",
                 "streams_lambda", "multithreading", "gc",
                 "access_modifiers", "static", "final", "strings",
                 "arrays", "packages"],
    }
    return topic_map.get(language, [])


def generate_language_roadmap(
    language: str,
    skill_graph: Dict[str, Any],
    timeline_days: int = 30,
    daily_minutes: int = 60,
) -> LanguageRoadmap:
    """Generate a personalized language learning roadmap.

    Deterministic — driven by skill gaps and language curriculum order.
    No AI involved.
    """
    if language not in LANGUAGE_DOMAINS:
        raise ValueError(f"unknown_language: {language}")

    lang_skills = LANGUAGE_SKILL_GROUPS.get(language, [])

    # Compute readiness per topic area
    domain_scores: Dict[str, float] = {}
    categories = skill_graph.get("categories", {})

    # Map language skills to topic areas
    topic_scores: Dict[str, float] = {}
    for skill_id in lang_skills:
        # Extract topic from skill_id (e.g., c.pointers -> pointers)
        parts = skill_id.split(".")
        if len(parts) >= 2:
            topic = parts[1]
            cat = categories.get(skill_id, {})
            if isinstance(cat, dict):
                score = float(cat.get("score", 0.0))
            elif isinstance(cat, (int, float)):
                score = float(cat)
            else:
                score = 0.0
            topic_scores[topic] = score

    # Overall readiness = average of assessed skills
    assessed_scores = [s for s in topic_scores.values() if s > 0]
    overall = sum(assessed_scores) / len(assessed_scores) if assessed_scores else 0.0

    # Find weakest topics
    weak_topics = sorted(topic_scores.items(), key=lambda x: x[1])[:5]
    weak_topic_names = [t for t, _ in weak_topics if t < 70.0]

    # Build missions
    missions: List[LanguageRoadmapMission] = []
    day = 1

    for topic_name, score in weak_topics:
        if day > timeline_days:
            break
        if score >= 70.0:
            continue  # Already mastered

        diff = "easy" if score < 40 else "medium" if score < 70 else "hard"
        base_min = min(daily_minutes, 45)

        missions.append(LanguageRoadmapMission(
            title=f"{language.upper()}: {topic_name.replace('_', ' ').title()}",
            category=language,
            topic=topic_name,
            pattern=topic_name,
            minutes=base_min,
            question_count=max(3, base_min // 5),
            difficulty=diff,
            company_relevance=f"{language.upper()} focus",
            reason=f"Weakness repair: {topic_name} at {round(score)}% readiness",
        ))
        day += 1

    # Add remaining days with general practice
    while len(missions) < timeline_days:
        topic_idx = (len(missions)) % len(_language_skill_topics(language))
        topic = _language_skill_topics(language)[topic_idx]
        missions.append(LanguageRoadmapMission(
            title=f"{language.upper()}: {topic.replace('_', ' ').title()} Practice",
            category=language,
            topic=topic,
            pattern=topic,
            minutes=min(daily_minutes, 30),
            question_count=3,
            difficulty="medium",
            company_relevance=f"{language.upper()} focus",
            reason=f"Practice: {topic}",
        ))

    missions = missions[:timeline_days]

    # Milestones
    milestones = [
        RoadmapMilestone(
            day=timeline_days // 4,
            readiness=50.0,
            label=f"Day {timeline_days // 4}: 50% readiness target",
        ),
        RoadmapMilestone(
            day=timeline_days // 2,
            readiness=65.0,
            label=f"Day {timeline_days // 2}: 65% readiness target",
        ),
        RoadmapMilestone(
            day=(timeline_days * 3) // 4,
            readiness=80.0,
            label=f"Day {(timeline_days * 3) // 4}: 80% readiness target",
        ),
        RoadmapMilestone(
            day=timeline_days,
            readiness=90.0,
            label=f"Day {timeline_days}: 90%+ readiness — ready for interviews!",
        ),
    ]

    next_focus = weak_topic_names[0] if weak_topic_names else _language_skill_topics(language)[0]

    return LanguageRoadmap(
        language=language,
        timeline_days=timeline_days,
        daily_minutes=daily_minutes,
        overall_readiness=round(overall, 1),
        domain_scores={k: round(v, 1) for k, v in topic_scores.items()},
        missions=missions,
        milestones=milestones,
        next_focus=next_focus,
    )


# ── Singleton and convenience functions ───────────────────────────────────

language_daily_planner = LanguageDailyPlanner()


async def get_language_daily_plan(
    user_id: str,
    language: str,
    study_budget_minutes: Optional[int] = None,
    target_date: Optional[date] = None,
) -> dict:
    """Convenience wrapper for route handlers."""
    plan = await language_daily_planner.generate_language_daily_plan(
        user_id, language, study_budget_minutes, target_date
    )
    return {
        "user_id": plan.user_id,
        "language": plan.language,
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
                "language": t.language,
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
            "language": plan.next_action.language,
            "to": plan.next_action.to,
        } if plan.next_action else None,
        "missed_days": plan.missed_days,
        "catch_up_note": plan.catch_up_note,
    }


def get_language_roadmap(
    language: str,
    skill_graph: Dict[str, Any],
    timeline_days: int = 30,
    daily_minutes: int = 60,
) -> dict:
    """Convenience wrapper for roadmap generation."""
    roadmap = generate_language_roadmap(
        language, skill_graph, timeline_days, daily_minutes
    )
    return {
        "language": roadmap.language,
        "timeline_days": roadmap.timeline_days,
        "daily_minutes": roadmap.daily_minutes,
        "overall_readiness": roadmap.overall_readiness,
        "domain_scores": roadmap.domain_scores,
        "missions": [
            {
                "title": m.title,
                "category": m.category,
                "topic": m.topic,
                "pattern": m.pattern,
                "minutes": m.minutes,
                "question_count": m.question_count,
                "difficulty": m.difficulty,
                "company_relevance": m.company_relevance,
                "reason": m.reason,
            }
            for m in roadmap.missions
        ],
        "milestones": [
            {
                "day": m.day,
                "readiness": m.readiness,
                "label": m.label,
            }
            for m in roadmap.milestones
        ],
        "next_focus": roadmap.next_focus,
    }


__all__ = [
    "LanguageDailyPlanner",
    "LanguageDailyPlan",
    "LanguageDailyTask",
    "LanguageRoadmap",
    "LanguageRoadmapMission",
    "RoadmapMilestone",
    "generate_language_daily_plan",
    "get_language_daily_plan",
    "generate_language_roadmap",
    "get_language_roadmap",
    "language_daily_planner",
    "LANGUAGE_DOMAINS",
    "LANGUAGE_SKILL_GROUPS",
]
