"""Deterministic prerequisite-aware learning plans.

The graph is deliberately explicit and conservative: missing evidence is
"not_assessed", never silently treated as mastery. Evidence must be supplied
by a trusted server-side assessment aggregator.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping, Set


MASTERY_THRESHOLD = 70.0
MIN_INDEPENDENT_ATTEMPTS = 3

SKILL_PREREQUISITES: Dict[str, Dict[str, Any]] = {
    # Foundational nodes are explicit leaves so graph validation can detect
    # misspelled references instead of treating every unknown node as a root.
    "coding.variables": {"title": "Variables and assignment", "prerequisites": []},
    "coding.types": {"title": "Data types", "prerequisites": []},
    "coding.conditions": {"title": "Conditions and Boolean logic", "prerequisites": []},
    "cs_fundamentals.databases": {"title": "Database fundamentals", "prerequisites": []},
    "system_design.caching": {"title": "Caching fundamentals", "prerequisites": []},
    "coding.functions": {
        "title": "Functions and scope",
        "prerequisites": ["coding.variables", "coding.types", "coding.conditions"],
    },
    "coding.parameters": {
        "title": "Function parameters",
        "prerequisites": ["coding.variables", "coding.types"],
    },
    "coding.return": {
        "title": "Return values",
        "prerequisites": ["coding.functions", "coding.conditions"],
    },
    "coding.loops": {
        "title": "Loops and iteration",
        "prerequisites": ["coding.variables", "coding.conditions"],
    },
    "coding.lists": {
        "title": "Lists and arrays",
        "prerequisites": ["coding.loops", "coding.variables"],
    },
    "dsa.recursion": {
        "title": "Recursion",
        "prerequisites": [
            "coding.functions",
            "coding.parameters",
            "coding.return",
            "coding.conditions",
        ],
    },
    "dsa.backtracking": {
        "title": "Backtracking",
        "prerequisites": ["dsa.recursion", "coding.conditions"],
    },
    "dsa.arrays": {
        "title": "Arrays",
        "prerequisites": ["coding.loops", "coding.variables"],
    },
    "dsa.trees": {
        "title": "Trees",
        "prerequisites": ["dsa.recursion", "dsa.arrays"],
    },
    "dsa.graph": {
        "title": "Graph fundamentals",
        "prerequisites": ["dsa.trees", "dsa.arrays"],
    },
    "dsa.bfs": {
        "title": "Breadth-first search",
        "prerequisites": ["dsa.graph"],
    },
    "dsa.dfs": {
        "title": "Depth-first search",
        "prerequisites": ["dsa.graph", "dsa.recursion"],
    },
    "dsa.dp": {
        "title": "Dynamic programming",
        "prerequisites": ["dsa.recursion", "dsa.arrays"],
    },
    "cs_fundamentals.complexity": {
        "title": "Complexity analysis",
        "prerequisites": ["coding.loops", "dsa.arrays"],
    },
    "system_design.scalability": {
        "title": "Scalability",
        "prerequisites": ["cs_fundamentals.databases", "system_design.caching"],
    },

    # ═══════════════════════════════════════════════════════════════════════
    # COMPUTATIONAL THINKING SKILLS
    # ═══════════════════════════════════════════════════════════════════════
    "computational_thinking.problem_decomposition": {
        "title": "Problem Decomposition",
        "prerequisites": [],
    },
    "computational_thinking.understanding_problems": {
        "title": "Understanding Problems",
        "prerequisites": [],
    },
    "computational_thinking.inputs_outputs": {
        "title": "Identifying Inputs and Outputs",
        "prerequisites": ["computational_thinking.understanding_problems"],
    },
    "computational_thinking.pattern_recognition": {
        "title": "Pattern Recognition",
        "prerequisites": ["computational_thinking.understanding_problems"],
    },
    "computational_thinking.abstraction": {
        "title": "Abstraction",
        "prerequisites": ["computational_thinking.pattern_recognition"],
    },
    "computational_thinking.algorithmic_thinking": {
        "title": "Algorithmic Thinking",
        "prerequisites": ["computational_thinking.inputs_outputs", "computational_thinking.abstraction"],
    },
    "computational_thinking.sequential_execution": {
        "title": "Sequential Execution",
        "prerequisites": ["computational_thinking.algorithmic_thinking"],
    },
    "computational_thinking.variables_state": {
        "title": "Values, Variables and State",
        "prerequisites": ["computational_thinking.sequential_execution"],
    },
    "computational_thinking.arithmetic_expressions": {
        "title": "Arithmetic Expressions",
        "prerequisites": ["computational_thinking.variables_state"],
    },
    "computational_thinking.boolean_logic": {
        "title": "Boolean Logic",
        "prerequisites": ["computational_thinking.arithmetic_expressions"],
    },
    "computational_thinking.comparisons_conditions": {
        "title": "Comparisons and Conditions",
        "prerequisites": ["computational_thinking.boolean_logic"],
    },
    "computational_thinking.logical_operators": {
        "title": "Logical Operators",
        "prerequisites": ["computational_thinking.comparisons_conditions"],
    },
    "computational_thinking.short_circuit": {
        "title": "Short-Circuit Evaluation",
        "prerequisites": ["computational_thinking.logical_operators"],
    },
    "computational_thinking.decision_making": {
        "title": "Decision-Making",
        "prerequisites": ["computational_thinking.short_circuit"],
    },
    "computational_thinking.iteration": {
        "title": "Iteration and Repetition",
        "prerequisites": ["computational_thinking.decision_making"],
    },
    "computational_thinking.loop_boundaries": {
        "title": "Loop Boundaries",
        "prerequisites": ["computational_thinking.iteration"],
    },
    "computational_thinking.counters_accumulators": {
        "title": "Counters and Accumulators",
        "prerequisites": ["computational_thinking.loop_boundaries"],
    },
    "computational_thinking.nested_iteration": {
        "title": "Nested Iteration",
        "prerequisites": ["computational_thinking.counters_accumulators"],
    },
    "computational_thinking.functions_decomposition": {
        "title": "Functions and Decomposition",
        "prerequisites": ["computational_thinking.nested_iteration"],
    },
    "computational_thinking.parameters_return": {
        "title": "Parameters and Return Values",
        "prerequisites": ["computational_thinking.functions_decomposition"],
    },
    "computational_thinking.scope_state": {
        "title": "Scope and State Changes",
        "prerequisites": ["computational_thinking.parameters_return"],
    },
    "computational_thinking.pseudocode": {
        "title": "Pseudocode",
        "prerequisites": ["computational_thinking.scope_state"],
    },
    "computational_thinking.flowcharts": {
        "title": "Flowcharts",
        "prerequisites": ["computational_thinking.pseudocode"],
    },
    "computational_thinking.dry_running": {
        "title": "Dry Running and Tracing",
        "prerequisites": ["computational_thinking.flowcharts"],
    },
    "computational_thinking.debugging": {
        "title": "Debugging",
        "prerequisites": ["computational_thinking.dry_running"],
    },
    "computational_thinking.test_case_construction": {
        "title": "Test-Case Construction",
        "prerequisites": ["computational_thinking.debugging"],
    },
    "computational_thinking.boundary_conditions": {
        "title": "Boundary Conditions",
        "prerequisites": ["computational_thinking.test_case_construction"],
    },
    "computational_thinking.algorithm_correctness": {
        "title": "Algorithm Correctness",
        "prerequisites": ["computational_thinking.boundary_conditions"],
    },
    "computational_thinking.invariants": {
        "title": "Invariants",
        "prerequisites": ["computational_thinking.algorithm_correctness"],
    },
    "computational_thinking.time_space_complexity": {
        "title": "Introductory Time and Space Complexity",
        "prerequisites": ["computational_thinking.nested_iteration", "computational_thinking.invariants"],
    },
    "computational_thinking.comparing_alternatives": {
        "title": "Comparing Alternative Solutions",
        "prerequisites": ["computational_thinking.time_space_complexity"],
    },
    "computational_thinking.applying_to_unfamiliar": {
        "title": "Applying Computational Thinking to Unfamiliar Problems",
        "prerequisites": ["computational_thinking.comparing_alternatives"],
    },
}


def validate_prerequisite_graph(
    graph: Mapping[str, Mapping[str, Any]] = SKILL_PREREQUISITES,
) -> List[str]:
    """Return graph integrity errors (unknown references and dependency cycles)."""
    errors: List[str] = []
    for skill, definition in graph.items():
        for prerequisite in definition.get("prerequisites", []):
            if prerequisite not in graph:
                errors.append(f"{skill} references unknown prerequisite {prerequisite}")

    visiting: Set[str] = set()
    visited: Set[str] = set()

    def visit(skill: str, trail: List[str]) -> None:
        if skill in visiting:
            errors.append("dependency cycle: " + " -> ".join(trail + [skill]))
            return
        if skill in visited:
            return
        visiting.add(skill)
        for prerequisite in graph.get(skill, {}).get("prerequisites", []):
            if prerequisite in graph:
                visit(prerequisite, trail + [skill])
        visiting.remove(skill)
        visited.add(skill)

    for skill in graph:
        visit(skill, [])
    return errors


def _ordered_prerequisites(target_skill_id: str) -> List[str]:
    ordered: List[str] = []
    visited: Set[str] = set()
    visiting: Set[str] = set()

    def visit(skill: str) -> None:
        if skill in visiting:
            raise ValueError(f"Prerequisite cycle detected at {skill}")
        if skill in visited:
            return
        visiting.add(skill)
        for prerequisite in SKILL_PREREQUISITES.get(skill, {}).get("prerequisites", []):
            if prerequisite not in SKILL_PREREQUISITES:
                raise ValueError(f"Unknown prerequisite {prerequisite} for {skill}")
            visit(prerequisite)
            if prerequisite not in ordered:
                ordered.append(prerequisite)
        visiting.remove(skill)
        visited.add(skill)

    visit(target_skill_id)
    return ordered


def build_prerequisite_plan(
    target_skill_id: str,
    evidence: Mapping[str, Mapping[str, Any]] | None = None,
    *,
    mastery_threshold: float = MASTERY_THRESHOLD,
    min_attempts: int = MIN_INDEPENDENT_ATTEMPTS,
) -> Dict[str, Any]:
    """Explain whether a target can be taught and what to assess or repair first.

    Evidence shape: {canonical_skill_id: {score, total_attempts}}.
    Unassessed prerequisites are surfaced for diagnostics; they are not
    represented as known weaknesses.
    """
    definition = SKILL_PREREQUISITES.get(target_skill_id)
    if not definition:
        return {
            "target_skill_id": target_skill_id,
            "target_title": target_skill_id,
            "status": "unknown_skill",
            "prerequisites": [],
            "next_action": "map_curriculum_skill",
        }

    graph_errors = validate_prerequisite_graph()
    if graph_errors:
        return {
            "target_skill_id": target_skill_id,
            "target_title": definition["title"],
            "status": "invalid_graph",
            "next_action": "repair_curriculum_graph",
            "graph_errors": graph_errors,
            "prerequisites": [],
        }

    evidence = evidence or {}
    items: List[Dict[str, Any]] = []
    for skill_id in _ordered_prerequisites(target_skill_id):
        item = evidence.get(skill_id) or {}
        attempts = max(0, int(item.get("total_attempts", 0) or 0))
        score = float(item.get("score", 0) or 0)
        if attempts < min_attempts:
            status = "not_assessed"
        elif score < mastery_threshold:
            status = "needs_review"
        else:
            status = "ready"
        items.append({
            "skill_id": skill_id,
            "title": SKILL_PREREQUISITES[skill_id]["title"],
            "status": status,
            "score": round(score, 1) if attempts else None,
            "attempts": attempts,
        })

    blockers = [item for item in items if item["status"] != "ready"]
    if any(item["status"] == "needs_review" for item in blockers):
        next_action = "teach_and_reassess"
        status = "prerequisite_gap"
    elif blockers:
        next_action = "diagnostic_assessment"
        status = "prerequisites_unassessed"
    else:
        next_action = "teach_target"
        status = "ready"

    return {
        "target_skill_id": target_skill_id,
        "target_title": definition["title"],
        "status": status,
        "next_action": next_action,
        "mastery_threshold": mastery_threshold,
        "minimum_independent_attempts": min_attempts,
        "prerequisites": items,
        "blockers": [item["skill_id"] for item in blockers],
    }



def aggregate_prerequisite_evidence(
    events: List[Mapping[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    """Aggregate latest outcomes per distinct question into skill evidence.

    Callers must provide persisted server-graded events ordered newest first.
    """
    from collections import defaultdict

    grouped: Dict[str, Dict[str, float]] = defaultdict(dict)
    for event in events:
        skill_id = str(event.get("skill_id") or "")
        question_id = str(event.get("question_id") or "")
        if not skill_id or not question_id:
            continue
        grouped[skill_id].setdefault(
            question_id, float(event.get("score", 0) or 0)
        )

    evidence: Dict[str, Dict[str, Any]] = {}
    for skill_id, question_scores in grouped.items():
        scores = list(question_scores.values())
        evidence[skill_id] = {
            "score": sum(scores) / len(scores) if scores else 0,
            "total_attempts": len(scores),
        }
    return evidence


async def get_user_prerequisite_learning_step(
    user_id: str,
    target_skill_id: str,
) -> Dict[str, Any]:
    """Build the next teach/diagnose/reassess step from persisted quiz evidence.

    Only distinct, persisted question-bank events count as independent
    attempts. Lesson completion, XP and broad subject scores cannot certify
    prerequisite mastery.
    """
    from app.database import get_session
    from app.repositories.learning import LearningAttemptRepository
    from uuid import UUID

    async with get_session() as session:
        repo = LearningAttemptRepository(session)
        evidence_rows = await repo.get_practice_evidence_by_user(
            UUID(user_id), limit=5000
        )
    evidence = aggregate_prerequisite_evidence(evidence_rows)

    plan = build_prerequisite_plan(target_skill_id, evidence)
    if plan.get("status") in {"unknown_skill", "invalid_graph"}:
        return {"plan": plan, "next_step": None}

    blocker = next(
        (item for item in plan.get("prerequisites", []) if item["status"] != "ready"),
        None,
    )
    if blocker is None:
        return {
            "plan": plan,
            "next_step": {
                "kind": "teach_target",
                "skill_id": target_skill_id,
                "title": plan["target_title"],
                "content_status": "find_curriculum_lesson",
            },
        }

    step_kind = (
        "teach_and_reassess"
        if blocker["status"] == "needs_review"
        else "diagnostic_assessment"
    )
    lesson = None
    lesson_id = None
    try:
        from app.data.worlds_data import WORLD_REGISTRY
        from app.services.curriculum_quality import score_lesson_content
        from app.services.skill_taxonomy import canonical_skill_id
        from app.services.study_engine import _get_lesson_content

        for world in WORLD_REGISTRY.values():
            for town in world.towns:
                for level in town.levels:
                    canonical = str(getattr(level, "canonical_skill", "") or "")
                    if canonical_skill_id(canonical) != blocker["skill_id"]:
                        continue
                    candidate = _get_lesson_content(level.id)
                    if not candidate:
                        continue
                    quality = score_lesson_content(candidate)
                    if quality["status"] == "ready":
                        lesson = candidate
                        lesson_id = level.id
                        break
                if lesson:
                    break
            if lesson:
                break
    except Exception:
        lesson = None

    next_step: Dict[str, Any] = {
        "kind": step_kind,
        "skill_id": blocker["skill_id"],
        "title": blocker["title"],
        "reason": (
            "Your persisted results show this prerequisite needs reinforcement."
            if blocker["status"] == "needs_review"
            else "We need to check this prerequisite before moving ahead."
        ),
        "required_evidence": {
            "minimum_distinct_questions": MIN_INDEPENDENT_ATTEMPTS,
            "mastery_score": MASTERY_THRESHOLD,
        },
        "content_status": "ready" if lesson else "lesson_authoring_required",
    }
    if lesson:
        next_step["lesson_id"] = lesson_id
        next_step["lesson"] = lesson

    return {"plan": plan, "next_step": next_step}


async def SKILL_PREREQUISITES_stub(user_id: str) -> dict:
    """Stub for SKILL_PREREQUISITES."""
    return {"user_id": user_id}
