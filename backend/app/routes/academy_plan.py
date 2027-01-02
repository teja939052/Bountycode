"""Deterministic personalized learning plan built from profile + diagnostic evidence."""
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException

from app.database import get_session
from app.middleware.auth import get_current_user
from app.services.learning_paths import get_all_company_tracks
from app.services.adaptive_learning import assess_user_skills
from app.services.spaced_repetition import deserialize_state, get_due_cards
from app.services.service_company_sprint import DOMAIN_ENTRY_LESSON, daily_focus_plan
from app.services.observability import record_event
from app.repositories.identity import UserRepository
from app.repositories.learning import (
    AcademyDiagnosticSessionRepository,
    AcademyLearningPlanRepository,
    UserLearningProgressRepository,
    LearningModuleRepository,
)
from app.models.identity import User as UserModel

ROLE_SKILLS: Dict[str, List[str]] = {
    "sde": ["programming_fundamentals", "arrays_hashing", "sql", "system_design", "debugging", "testing"],
    "software_engineer": ["programming_fundamentals", "arrays_hashing", "sql", "system_design", "debugging", "testing"],
    "undecided": ["programming_fundamentals", "arrays_hashing", "computer_science"],
}

LEVEL_PATH: List[dict] = [
    {"id": 0, "label": "Foundation", "min_score": 0},
    {"id": 1, "label": "Beginner", "min_score": 35},
    {"id": 2, "label": "Developing", "min_score": 60},
    {"id": 3, "label": "Competent", "min_score": 75},
    {"id": 4, "label": "Proficient", "min_score": 90},
    {"id": 5, "label": "Master", "min_score": 100},
]

LESSON_BY_DOMAIN: Dict[str, str] = {
    "programming_fundamentals": "c-l01-01",
    "arrays_hashing": "c-l05-01",
    "sql": "c-l09-01",
    "system_design": "system_design_basics",
    "debugging": "debugging_intro",
    "testing": "testing_intro",
    "computer_science": "cs_intro",
}

DOMAIN_PREREQUISITES: Dict[str, List[str]] = {
    "arrays_hashing": ["programming_fundamentals"],
    "sql": ["programming_fundamentals"],
    "system_design": ["arrays_hashing", "computer_science"],
    "debugging": ["programming_fundamentals"],
    "testing": ["programming_fundamentals"],
}

ASSESSMENT_BLUEPRINTS: Dict[str, dict] = {
    "service_company_core": {"sections": ["aptitude", "logical", "verbal", "coding"], "total_questions": 50},
    "product_company": {"sections": ["coding", "system_design", "behavioral"], "total_questions": 30},
}

ASSESSMENT_TRACK_LABELS: Dict[str, str] = {
    "service_company_core": "Service Company Core",
    "product_company": "Product Company",
}

router = APIRouter(prefix="/api/v1/academy/plan", tags=["academy-plan"])


def _get_diagnostic_repo(session):
    from app.repositories.learning import AcademyDiagnosticSessionRepository
    return AcademyDiagnosticSessionRepository(session)

def _get_plan_repo(session):
    from app.repositories.learning import AcademyLearningPlanRepository
    return AcademyLearningPlanRepository(session)


def _level_path(diagnostic: Dict[str, Any] | None, scores: Dict[str, int]) -> tuple[int, List[dict]]:
    observed = [score for score in scores.values() if score >= 0]
    overall = (diagnostic or {}).get("overall_score")
    average = int(overall) if overall is not None else (sum(observed) // len(observed) if observed else -1)
    current = 0 if average < 0 else 1 if average < 35 else 2 if average < 60 else 3 if average < 75 else 5
    return current, [
        {**level, "status": "complete" if level["id"] < current else "current" if level["id"] == current else "locked"}
        for level in LEVEL_PATH
    ]


def build_plan(profile: Dict[str, Any], diagnostic: Dict[str, Any] | None, company_tracks: List[dict] | None = None, adaptive_skills: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Prioritize weak prerequisite skills, then role-specific skills."""
    skills = (diagnostic or {}).get("skills", [])
    diagnostic_scores = {item.get("domain"): int(item.get("score", 0)) for item in skills}
    adaptive_skills = adaptive_skills or {}
    scores = {
        domain: int(evidence.get("score", 0)) if int(evidence.get("total_attempts", 0) or 0) > 0 else diagnostic_scores.get(domain, -1)
        for domain, evidence in adaptive_skills.items()
    }
    for domain, score in diagnostic_scores.items():
        scores.setdefault(domain, score)
    role = profile.get("target_role", "undecided")
    desired = list(dict.fromkeys(ROLE_SKILLS.get(role, ROLE_SKILLS["undecided"])))
    for item in skills:
        domain = item.get("domain")
        if domain and domain not in desired:
            desired.append(domain)

    prioritized = sorted(
        desired,
        key=lambda domain: (scores.get(domain, -1), desired.index(domain)),
    )

    ordered: List[str] = []
    remaining = list(prioritized)
    while remaining:
        progressed = False
        for domain in list(remaining):
            prerequisites = [
                prerequisite
                for prerequisite in DOMAIN_PREREQUISITES.get(domain, [])
                if prerequisite in remaining
                and scores.get(prerequisite, -1) < 60
            ]
            if prerequisites and not all(item in ordered for item in prerequisites):
                continue
            ordered.append(domain)
            remaining.remove(domain)
            progressed = True
            break
        if not progressed:
            ordered.extend(remaining)
            break
    prioritized = ordered
    tasks: List[dict] = []
    for domain in prioritized:
        score = scores.get(domain)
        if score is None or score < 0:
            state = "not_assessed"
        elif score < 35:
            state = "foundation_needed"
        elif score < 60:
            state = "beginner"
        elif score < 80:
            state = "developing"
        else:
            state = "strong"
        tasks.append({
            "domain": domain,
            "title": domain.replace("_", " ").title(),
            "lesson_slug": LESSON_BY_DOMAIN.get(domain),
            "estimated_minutes": 20 if state in {"foundation_needed", "not_assessed"} else 15,
            "priority": "high" if state in {"foundation_needed", "not_assessed"} else "normal",
            "skill_level": state,
            "diagnostic_score": diagnostic_scores.get(domain),
            "adaptive_score": scores.get(domain) if domain in adaptive_skills and int(adaptive_skills[domain].get("total_attempts", 0) or 0) > 0 else None,
            "effective_score": None if scores.get(domain, -1) < 0 else scores[domain],
            "prerequisites": DOMAIN_PREREQUISITES.get(domain, []),
            "reason": (
                "Build this foundation before moving to dependent topics."
                if state in {"foundation_needed", "not_assessed"}
                else "Build consistency and improve problem-solving accuracy."
                if state in {"beginner", "developing"}
                else "Maintain this skill with mixed company-style practice."
            ),
            "prerequisite_status": (
                "complete"
                if all(scores.get(item, -1) >= 60 for item in DOMAIN_PREREQUISITES.get(domain, []))
                else "needs_foundation"
                if DOMAIN_PREREQUISITES.get(domain)
                else "none"
            ),
        })

    target_companies = set(profile.get("target_companies", []))
    matched_tracks = [
        {"id": track["id"], "company_id": track["company_id"], "name": track["name"], "description": track.get("description", "")}
        for track in (company_tracks or [])
        if track.get("company_id") in target_companies
    ]
    daily_minutes = int(profile.get("daily_minutes", 60))
    budget = max(15, daily_minutes)
    selected = []
    used = 0
    for task in tasks:
        if used + task["estimated_minutes"] <= budget or not selected:
            selected.append(task)
            used += task["estimated_minutes"]

    # Sprint overlay: ordered focus tasks for service-company learners.
    weak_domains = [
        t["domain"] for t in selected
        if t.get("skill_level") in {"foundation_needed", "not_assessed", "beginner", "developing"}
    ]
    sprint_focus = daily_focus_plan(weak_domains=weak_domains, mock_ready=False)

    learning_preference = str(profile.get("learning_preference", "mixed") or "mixed").lower()
    routine_labels = {
        "mixed": ["Review previous mistakes", "Learn the next concept", "Solve guided and independent problems", "Check understanding and revise"],
        "examples_first": ["Recall one previous example", "Study a worked example", "Solve a similar problem independently", "Compare your reasoning and revise"],
        "hands_on": ["Warm up with a recall prompt", "Attempt a guided exercise", "Build or debug a small solution", "Review feedback and note the lesson"],
        "visual": ["Recall the last concept", "Trace a diagram, state or code path", "Practise with a visual trace", "Summarize the pattern you observed"],
        "reading": ["Review notes and revision cards", "Read the concept explanation", "Work through examples and exercises", "Write a short summary from memory"],
    }
    routine = routine_labels.get(learning_preference, routine_labels["mixed"])
    review_minutes = min(10, max(5, budget // 6))
    concept_minutes = max(5, budget // 3)
    practice_minutes = max(5, budget // 3)
    routine_minutes = [review_minutes, concept_minutes, practice_minutes, max(0, budget - review_minutes - concept_minutes - practice_minutes)]
    learning_strategy = {
        "mixed": "Combine clear explanations, worked examples and independent practice.",
        "examples_first": "Start with a solved example, understand each decision, then solve a similar problem yourself.",
        "hands_on": "Attempt guided tasks early, use hints progressively and read the explanation after each attempt.",
        "visual": "Follow concrete traces, state changes and step-by-step examples before generalizing the rule.",
        "reading": "Read the concept guide, key terms and common misconceptions, then recall and apply the idea.",
    }.get(learning_preference, "Combine clear explanations, worked examples and independent practice.")
    current_level, level_path = _level_path(diagnostic, scores)
    assessment_track = str(profile.get("assessment_track", "service_company_core") or "service_company_core").lower()
    assessment_blueprint = ASSESSMENT_BLUEPRINTS.get(assessment_track, ASSESSMENT_BLUEPRINTS["service_company_core"])
    readiness_actions = [
        "Complete your baseline diagnostic before attempting a full mock.",
        "Repair your weakest foundations, then use short sectional practice.",
        "Mix core skills and add edge-case and debugging practice.",
        "Start timed sectional mocks and review speed, accuracy and unanswered items.",
        "Run employer-format mocks, then practise communication and interview answers.",
        "Maintain with mixed transfer practice and rehearse your interview evidence.",
    ]

    return {
        "target_role": role,
        "experience_level": profile.get("experience_level", "absolute_beginner"),
        "learning_preference": learning_preference,
        "learning_strategy": learning_strategy,
        "target_companies": profile.get("target_companies", []),
        "assessment_track": assessment_track,
        "assessment_track_label": ASSESSMENT_TRACK_LABELS.get(assessment_track, ASSESSMENT_TRACK_LABELS["service_company_core"]),
        "assessment_date": profile.get("assessment_date"),
        "assessment_blueprint": assessment_blueprint,
        "readiness_actions": {
            "stage": "diagnostic" if current_level == 0 else "build" if current_level < 3 else "timed" if current_level < 5 else "interview",
            "action": readiness_actions[current_level],
            "mock_ready": current_level >= 3,
        },
        "weekly_minutes": int(profile.get("daily_minutes", 60)) * int(profile.get("weekly_days", 5)),
        "current_level": current_level,
        "level_path": level_path,
        "company_preparation": matched_tracks,
        "preferred_language": profile.get("preferred_language", "cpp"),
        "daily_minutes": daily_minutes,
        "diagnostic_completed": bool(diagnostic),
        "overall_diagnostic_score": (diagnostic or {}).get("overall_score"),
        "daily_tasks": selected,
        "next_action": selected[0] if selected else {"title": "Complete your diagnostic", "to": "/academy", "reason": "We need evidence before choosing the next level."},
        "curriculum": tasks,
        "sprint_focus": sprint_focus,
        "study_routine": [
            {"label": label, "minutes": minutes}
            for label, minutes in zip(routine, routine_minutes)
        ],
        "personalization_note": (
            "Complete the baseline diagnostic to replace self-reported levels with skill evidence."
            if not diagnostic else
            "Tasks follow diagnostic evidence and the service-company sprint order. "
            "Your learning preference shapes presentation; skill order follows assessed evidence."
        ),
    }


def _academy_horizon_view(horizon: Dict[str, Any]) -> Dict[str, Any]:
    """Adapt the canonical study horizon for the Academy roadmap card."""
    tracker = horizon.get("tracker") or {}
    curriculum = []
    status_labels = {
        "mastered": "strong",
        "developing": "developing",
        "learning": "beginner",
        "unmeasured": "not_assessed",
    }
    for domain in tracker.get("domains", []):
        for skill in domain.get("skills", []):
            blockers = skill.get("unmet_prerequisites") or []
            reasons = []
            if skill.get("status") == "unmeasured":
                reasons.append("No independent skill evidence has been recorded yet.")
            if blockers:
                reasons.append("Prerequisites to revisit: " + ", ".join(blockers))
            if skill.get("review_due"):
                reasons.append("A spaced retrieval review is due.")
            if skill.get("repair_open"):
                reasons.append("An evidence-linked repair is open.")
            inventory = skill.get("inventory_status")
            if inventory == "no_release":
                reasons.append("No released activity is currently available for this skill.")
            curriculum.append({
                "domain": skill.get("skill_id"),
                "title": str(skill.get("skill_id", "Skill")).replace(".", " · ").replace("_", " ").title(),
                "skill_level": status_labels.get(skill.get("status"), "not_assessed"),
                "reason": " ".join(reasons) or "Tracked from canonical mastery evidence and released activity inventory.",
                "prerequisite_status": "needs_foundation" if blockers else None,
                "independent_count": skill.get("independent_count", 0),
                "inventory_status": inventory,
            })

    pathway = horizon.get("pathway") or {}
    return {
        "target_role": pathway.get("goal", "learning"),
        "target_company_count": int(pathway.get("target_count", 0) or 0),
        "weekly_minutes": int(pathway.get("weekly_minutes", 0) or 0),
        "curriculum": curriculum,
        "curriculum_summary": tracker.get("summary") or {},
        "personalization_note": (
            "Priorities use saved study preferences, canonical evidence, prerequisites, and released activity inventory. "
            "This view is a progress projection, not a completion record."
        ),
        "as_of": horizon.get("as_of"),
    }


@router.get("")
async def get_personalized_plan(user=Depends(get_current_user)):
    """Return the canonical study horizon in the Academy roadmap view."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")
    from app.routes.study import get_study_horizon

    horizon = await get_study_horizon({"id": str(uid)})
    return {"success": True, "plan": _academy_horizon_view(horizon), "source": "study_horizon"}
