"""Historical Academy baseline DTOs and compatibility boundary.

The old raw-bank session protocol had no canonical release reservation or
independent-family eligibility. Preserve historical source and tests, but
do not allow its routes to grade, reveal questions, or create evidence.
"""
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.middleware.auth import get_current_user

DOMAIN_ALIASES: Dict[str, str] = {
    "arrays": "arrays_hashing",
    "array": "arrays_hashing",
    "hashing": "arrays_hashing",
    "two_pointer": "two_pointers",
    "sliding_window": "sliding_window",
    "binary_search": "binary_search",
    "linked_list": "linked_list",
    "tree": "trees",
    "trie": "tries",
    "graph": "graph",
    "dp": "dp",
    "dynamic_programming": "dp",
    "greedy": "greedy",
    "backtracking": "backtracking",
    "math": "math_geometry",
    "geometry": "math_geometry",
    "bit": "bit_manipulation",
    "system_design": "system_design",
    "behavioral": "behavioral",
    "aptitude": "aptitude",
    "quantitative_aptitude": "quantitative_aptitude",
    "logical_reasoning": "logical_reasoning",
    "verbal_ability": "verbal_ability",
    "programming_fundamentals": "programming_fundamentals",
    "programming_logic": "programming_fundamentals",
    "computer_science": "computer_science",
    "sql": "sql",
    "c": "language_c",
    "cpp": "language_cpp",
    "java": "language_java",
    "python": "language_python",
}

DOMAIN_LABELS: Dict[str, str] = {
    "arrays_hashing": "Arrays & Hashing",
    "two_pointers": "Two Pointers",
    "sliding_window": "Sliding Window",
    "stack": "Stacks",
    "binary_search": "Binary Search",
    "linked_list": "Linked Lists",
    "trees": "Trees",
    "tries": "Tries",
    "heap": "Heaps",
    "graph": "Graphs",
    "dp": "Dynamic Programming",
    "greedy": "Greedy",
    "backtracking": "Backtracking",
    "math_geometry": "Math & Geometry",
    "bit_manipulation": "Bit Manipulation",
    "system_design": "System Design",
    "behavioral": "Behavioral",
    "aptitude": "Aptitude",
    "quantitative_aptitude": "Quantitative Aptitude",
    "logical_reasoning": "Logical Reasoning",
    "verbal_ability": "Verbal Ability",
    "programming_fundamentals": "Programming Fundamentals",
    "computer_science": "Computer Science Fundamentals",
    "sql": "SQL & Databases",
    "language_c": "C Programming",
    "language_cpp": "C++",
    "language_java": "Java",
    "language_python": "Python",
}


def canonical_domain(question: Dict[str, Any]) -> Optional[str]:
    for field in ("domain", "sub_topic", "topic", "pattern"):
        raw = str(question.get(field) or "").strip().lower()
        if not raw:
            continue
        normalized = raw.replace("-", "_").replace(" ", "_")
        if raw in DOMAIN_ALIASES:
            return DOMAIN_ALIASES[raw]
        if normalized in DOMAIN_LABELS:
            return normalized
        if normalized in {"array", "arrays_hashing", "hashing"}:
            return "arrays_hashing"
        if normalized in {"programming_fundamentals", "programming_logic"}:
            return "programming_fundamentals"
        if normalized in {"quantitative_aptitude", "logical_reasoning", "verbal_ability", "computer_science", "sql"}:
            return normalized
    return None


def has_deterministic_key(question: Dict[str, Any]) -> bool:
    return (
        question.get("correct_index") is not None and bool(question.get("options"))
    ) or bool(str(question.get("correct_answer") or "").strip())


def grade_diagnostic_answer(question: Dict[str, Any], answer: str) -> bool:
    """Historical test helper only; no official session or evidence authority."""
    if question.get("correct_index") is not None and question.get("options"):
        try:
            selected = int(answer)
            return selected == int(question["correct_index"])
        except (TypeError, ValueError):
            return False
    expected = str(question.get("correct_answer") or "").strip().casefold()
    return bool(expected) and str(answer).strip().casefold() == expected


def skill_level(score: float, attempts: int) -> str:
    if attempts == 0:
        return "not_assessed"
    if score < 35:
        return "foundation_needed"
    if score < 60:
        return "beginner"
    if score < 80:
        return "developing"
    return "strong"


router = APIRouter(prefix="/api/v1/academy/diagnostic", tags=["academy-diagnostic"])


class DiagnosticStart(BaseModel):
    questions_per_domain: int = Field(default=4, ge=2, le=8)


class DiagnosticAnswer(BaseModel):
    question_id: str = Field(min_length=1, max_length=160)
    answer: str = Field(max_length=2000)
    time_taken_seconds: int = Field(default=0, ge=0, le=3600)
    confidence: int | None = Field(default=None, ge=1, le=5)


BLOCKED = "Academy baseline unavailable pending canonical reviewed assessment integration."


@router.post("/start", deprecated=True)
async def start_diagnostic(payload: DiagnosticStart, user=Depends(get_current_user)):
    raise HTTPException(503, detail=BLOCKED)


@router.post("/{diagnostic_id}/answer", deprecated=True)
async def answer_diagnostic(diagnostic_id: str, payload: DiagnosticAnswer,
                            user=Depends(get_current_user)):
    # Uniform denial for every ID, without revealing another user's session.
    raise HTTPException(503, detail=BLOCKED)


@router.post("/{diagnostic_id}/complete", deprecated=True)
async def complete_diagnostic(diagnostic_id: str, user=Depends(get_current_user)):
    raise HTTPException(503, detail=BLOCKED)


@router.get("/latest", deprecated=True)
async def latest_diagnostic(user=Depends(get_current_user)):
    # Historical scores have no verified canonical provenance. Preserve the
    # records in storage; do not present them as current verified evidence.
    return {"success": True, "result": None, "status": "unavailable",
            "reason": BLOCKED}
