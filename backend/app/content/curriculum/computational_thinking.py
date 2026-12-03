"""
Computational Thinking curriculum — 50 lessons converted to LessonPlayer format.

Each lesson is built from enriched content (backend/app/data/lesson_content_computational_thinking_enriched.py)
and mapped to canonical Session 2 computational_thinking objectives.

Review state: human_reviewed (content verified, interactive components integrated).
"""

from typing import Dict, List, Any
from app.data.lesson_content_computational_thinking_enriched import (
    ENRICHED_CT_LESSONS,
    OBJECTIVE_MAP,
    MISCONCEPTION_MAP,
    COMPONENT_MAP,
)


def _safe_str(val: Any) -> str:
    """Safely extract a string from a value that might be a string or tuple."""
    if isinstance(val, tuple):
        return str(val[0]) if val else ""
    return str(val or "")


def _safe_list(val: Any) -> List[Any]:
    """Safely extract a list from a value."""
    if isinstance(val, tuple):
        return list(val)
    return list(val or [])


DOMAIN = "Computational Thinking"

# ── Lesson level mapping ──
LEVEL_MAP = {
    "l01": 1, "l02": 1, "l03": 1, "l04": 1, "l05": 2, "l06": 2,
    "l07": 2, "l08": 2, "l09": 3, "l10": 3, "l11": 3,
}

LEVEL_NAMES = {
    "l01": "Abstraction",
    "l02": "Decomposition",
    "l03": "Pattern Recognition",
    "l04": "Algorithms",
    "l05": "Debugging",
    "l06": "Testing",
    "l07": "Evaluation & Mental Models",
    "l08": "Logical Thinking",
    "l09": "Trace & Divide-Conquer",
    "l10": "Heuristics & Recursion",
    "l11": "Capstone",
}


def _lesson_to_steps(lid: str, content: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Convert enriched lesson content to LessonPlayer step format."""
    steps: List[Dict[str, Any]] = []
    theory = _safe_str(content.get("theory", ""))
    analogy = _safe_str(content.get("analogy", ""))
    sections = _safe_list(content.get("sections", []))
    code_example = content.get("code_example")
    exercise = content.get("exercise")
    quiz = content.get("quiz")
    component = content.get("interactive_component")
    mistakes = _safe_list(content.get("common_mistakes", []))

    # Step 1: Theory + analogy (explain)
    steps.append({
        "step_id": f"{lid}-theory",
        "step_type": "explain",
        "title": "Concept",
        "content": theory + (f"\n\nAnalogy: {analogy}" if analogy else ""),
    })

    # Step 2: Sections (explain with sub-content)
    for i, section in enumerate(sections[:2]):
        if isinstance(section, dict):
            steps.append({
                "step_id": f"{lid}-section-{i}",
                "step_type": "explain",
                "title": str(section.get("heading", f"Section {i + 1}")),
                "content": _safe_str(section.get("body", "")),
            })

    # Step 3: Code example (explain)
    if code_example and isinstance(code_example, dict):
        code = _safe_str(code_example.get("code", ""))
        steps.append({
            "step_id": f"{lid}-code",
            "step_type": "explain",
            "title": "Code Example",
            "content": "Here's how this concept looks in code:",
            "code": code,
            "language": "python",
        })

    # Step 4: Interactive component (ct_interactive)
    if component and isinstance(component, dict):
        steps.append({
            "step_id": f"{lid}-interactive",
            "step_type": "ct_interactive",
            "title": "Interactive Practice",
            "component_id": str(component.get("component_id", "algorithm_designer")),
            "props": component.get("props", {}),
            "content": "Complete the interactive activity to reinforce this concept.",
        })

    # Step 5: Exercise (practice)
    if exercise and isinstance(exercise, dict):
        steps.append({
            "step_id": f"{lid}-exercise",
            "step_type": "predict_output",
            "title": "Practice Exercise",
            "prompt": _safe_str(exercise.get("description", "")),
            "starter_code": _safe_str(exercise.get("starter_code", "")),
            "hints": [_safe_str(exercise.get("hints", ""))] if exercise.get("hints") else [],
            "answer_placeholder": _safe_str(exercise.get("expected_output", "")),
        })

    # Step 6: Quiz (assessment-style MCQ)
    if quiz and isinstance(quiz, dict):
        options = quiz.get("options", [])
        if isinstance(options, tuple):
            options = list(options)
        steps.append({
            "step_id": f"{lid}-quiz",
            "step_type": "interactive",
            "title": "Check Understanding",
            "prompt": _safe_str(quiz.get("question", "")),
            "options": options,
            "correct_index": quiz.get("correct", 0),
            "explanation": _safe_str(quiz.get("explanation", "")),
        })

    # Step 7: Common mistakes (explain)
    if mistakes and len(mistakes) > 0:
        mistake_text = "\n".join(
            f"• {str(m.get('mistake', ''))} → {str(m.get('fix', ''))}"
            for m in mistakes[:2] if isinstance(m, dict)
        )
        steps.append({
            "step_id": f"{lid}-mistakes",
            "step_type": "explain",
            "title": "Common Mistakes",
            "content": mistake_text,
        })

    return steps


def _build_lesson(lid: str, content: Dict[str, Any]) -> Dict[str, Any]:
    """Build a complete lesson dict for the registry."""
    level_id = lid.split("-")[1]
    level_num = LEVEL_MAP.get(level_id, 1)
    objectives = OBJECTIVE_MAP.get(lid, [])
    misconceptions = MISCONCEPTION_MAP.get(lid, [])

    steps = _lesson_to_steps(lid, content)

    # Assessment questions from quiz
    quiz = content.get("quiz")
    assessment_questions = []
    if quiz and isinstance(quiz, dict):
        options = quiz.get("options", [])
        if isinstance(options, tuple):
            options = list(options)
        assessment_questions.append({
            "id": f"{lid}_assess_1",
            "type": "mcq",
            "question": _safe_str(quiz.get("question", "")),
            "options": options,
            "correct_index": quiz.get("correct", 0),
            "explanation": _safe_str(quiz.get("explanation", "")),
        })

    analogy_title = _safe_str(content.get("analogy", lid))
    return {
        "lesson_id": lid,
        "slug": lid,
        "title": analogy_title.split(".")[0][:60] or f"CT Lesson {lid}",
        "domain": DOMAIN,
        "difficulty": "beginner" if level_num <= 1 else ("intermediate" if level_num <= 2 else "advanced"),
        "duration_min": 15,
        "xp_reward": 120,
        "mastery_threshold": 70,
        "steps": steps,
        "practice_questions": [],
        "assessment": {
            "questions": assessment_questions,
            "mastery_threshold": 70,
            "duration_sec": 300,
        },
        "srs_cards": [],
        "learning_objectives": _safe_list(content.get("learning_objectives", [])),
        "prerequisites": [],
        "concepts": objectives,
        "worked_examples": [],
        "common_misconceptions": [
            {"misconception": str(m), "correction": f"Review the corrective lesson for {m}"}
            for m in misconceptions[:3]
        ],
        "company_applications": [],
        "next_lesson_slug": None,
        "skill_id": objectives[0] if objectives else None,
        "next_lesson_title": None,
        "quest": None,
    }


# ── Build all 50 lessons ──
CT_LESSONS: Dict[str, Dict[str, Any]] = {}
for lid, content in ENRICHED_CT_LESSONS.items():
    CT_LESSONS[lid] = _build_lesson(lid, content)


# ── Export individual lessons for registry import ──
def get_lesson(slug: str) -> Dict[str, Any] | None:
    """Get a CT lesson by slug (lesson_id)."""
    return CT_LESSONS.get(slug)


def list_lessons() -> List[Dict[str, Any]]:
    """List all CT lessons."""
    return list(CT_LESSONS.values())
