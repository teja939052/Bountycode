"""Language-specific daily mission and roadmap planning.

Extends the canonical DailyPlanner with programming-language-specific
daily missions and personalized roadmaps. All planning flows through
the canonical DailyPlanner as the single recommendation authority;
this layer adds language context, domain filters, and language-specific
task selection.

Deterministic — driven by BKT mastery, prerequisite graph,
misconception repair needs, and student goals. No LLM involved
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
from app.services.daily_planner import (
    DailyPlanner as CanonicalDailyPlanner,
    DailyTask as CanonicalDailyTask,
    DailyPlan as CanonicalDailyPlan,
)
from app.services.prerequisite_graph import (
    SKILL_PREREQUISITES, build_prerequisite_plan,
)
from app.services.misconception_intelligence import LANGUAGE_MISCONCEPTIONS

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
    """Generates language-specific daily study plans.

    Delegates to the canonical DailyPlanner as the single recommendation
    authority, then adds language context, domain filters, and
    language-specific task selection.
    """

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

        Uses the canonical DailyPlanner for task selection and prioritization,
        then adds language-specific context and filters.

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

        # Delegate to canonical DailyPlanner — single recommendation authority
        canonical_plan = await self._canonical.generate_daily_plan(
            user_id, study_budget_minutes, target_date
        )

        # Get user's skill levels for language context
        skills = await get_user_skills(user_id)
        lang_skills = [s for s in skills if s["skill_id"] in LANGUAGE_SKILL_GROUPS.get(language, [])]
        shared_skills = [s for s in skills if s["skill_id"] in SHARED_CODING_SKILLS]

        # Determine study budget from canonical plan
        study_budget = canonical_plan.study_budget_minutes

        # Build language-specific tasks from canonical plan tasks
        tasks: List[LanguageDailyTask] = []
        for ct in canonical_plan.tasks:
            # Determine language context for this task
            task_language = self._infer_task_language(ct, language, lang_skills, shared_skills)

            tasks.append(LanguageDailyTask(
                id=ct.id,
                type=ct.type,
                title=ct.title,
                description=ct.description,
                reason=ct.reason,
                estimated_minutes=ct.estimated_minutes,
                language=task_language,
                skill_id=ct.skill_id,
                question_id=ct.question_id,
                to=ct.to,
                priority=ct.priority,
            ))

        # Add language-specific learning task if no language lesson exists
        lang_learning_exists = any(
            t.type == "lesson" and t.language == language for t in tasks
        )
        remaining_minutes = study_budget - sum(t.estimated_minutes for t in tasks)

        weak_lang_skills = [s for s in lang_skills if s["mastery_probability"] < 0.60]
        weak_lang_skills.sort(key=lambda s: s["mastery_probability"])

        if not lang_learning_exists and weak_lang_skills and remaining_minutes >= 10:
            skill = weak_lang_skills[0]
            minutes = min(25, remaining_minutes)
            tasks.append(LanguageDailyTask(
                id=f"lang_learn_{skill['skill_id']}",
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

        # Add language-specific debugging practice
        debug_minutes = min(15, remaining_minutes)
        if debug_minutes >= 10:
            tasks.append(LanguageDailyTask(
                id="lang_debug_challenge",
                type="practice",
                title=f"{language} debugging challenge",
                description="Find and fix bugs in code snippets.",
                reason="Debugging builds deep understanding.",
                estimated_minutes=debug_minutes,
                language=language,
                to="/practice",
                priority="medium",
            ))

        # Limit to max tasks
        tasks = tasks[:6]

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

        return LanguageDailyPlan(
            user_id=user_id,
            language=language,
            date=target_date.isoformat(),
            total_estimated_minutes=total_minutes,
            tasks=tasks,
            study_budget_minutes=study_budget,
            balance_applied=canonical_plan.balance_applied,
            next_action=next_action,
            missed_days=canonical_plan.missed_days,
            catch_up_note=canonical_plan.catch_up_note,
        )

    def _infer_task_language(
        self,
        ct: CanonicalDailyTask,
        selected_language: str,
        lang_skills: List[dict],
        shared_skills: List[dict],
    ) -> str:
        """Infer the language context for a canonical plan task."""
        if ct.skill_id:
            skill_id = ct.skill_id
            if skill_id in LANGUAGE_SKILL_GROUPS.get(selected_language, []):
                return selected_language
            if skill_id in SHARED_CODING_SKILLS:
                return "shared"
            # Check if it belongs to another language
            for lang, skills in LANGUAGE_SKILL_GROUPS.items():
                if skill_id in skills:
                    return lang
        # Default to selected language for general tasks
        if ct.type in ("lesson", "practice", "repair"):
            return selected_language
        return "shared"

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

    Uses server-owned skill graphs and learner evidence rather than
    trusting client-provided readiness information.

    Args:
        language: Programming language (c, cpp, python, java).
        skill_graph: Server-owned skill graph with categories and scores.
        timeline_days: Roadmap timeline in days.
        daily_minutes: Daily study minutes.

    Returns:
        LanguageRoadmap with missions and milestones.
    """
    if language not in LANGUAGE_DOMAINS:
        raise ValueError(f"unknown_language: {language}")

    lang_skills = LANGUAGE_SKILL_GROUPS.get(language, [])

    # Compute readiness per topic area from server-owned skill graph
    domain_scores: Dict[str, float] = {}
    categories = skill_graph.get("categories", {})

    topic_scores: Dict[str, float] = {}
    for skill_id in lang_skills:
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

    # Find weakest topics (server-determined, not client-provided)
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
