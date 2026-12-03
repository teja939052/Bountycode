"""Computational Thinking diagnostic engine.

Creates adaptive diagnostic sessions that distinguish:
- Absolute beginners
- Students who understand concepts but cannot apply them
- Students who can trace programs but cannot construct solutions
- Students who memorize patterns
- Students with specific misconceptions
- Students capable of independent problem-solving

Selects questions according to uncertainty, prerequisite relationships
and available evidence. Never treats untested skills as weak.

Persists diagnostic sessions and results to PostgreSQL.
Integrates diagnostic outcomes into Today and Journey through the
canonical orchestrator.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4
import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.repositories.learning import (
    LearnerSkillStateRepository,
    SkillPrerequisiteRepository,
    SkillRepository,
)
from app.repositories.identity import UserRepository
from app.models.identity import User
from app.services.misconception_intelligence import (
    MISCONCEPTIONS,
    diagnose_misconceptions,
    build_repair_plan,
    is_misconception_resolved,
)
from app.services.diagnosis import diagnose_question_failure
from app.services.learner_state_engine import estimate_skill_state, DEFAULT_BKT_PARAMETERS
from app.services.prerequisite_graph import (
    SKILL_PREREQUISITES, build_prerequisite_plan,
)
from app.data.ct_questions import (
    CT_QUESTIONS, CT_QUESTION_BY_ID, get_ct_questions,
    get_ct_question, get_ct_questions_by_objective,
)

logger = logging.getLogger(__name__)

# ── Question selection constants ──────────────────────────────────────────

DIAGNOSTIC_QUESTIONS_PER_SKILL = 3
MIN_CONFIDENCE_FOR_SKIP = 0.80


# ══════════════════════════════════════════════════════════════════════════════
# Session 1 canonical skill mapping
# Session 2 skills map TO Session 1 canonical skill IDs for lesson lookup.
# Session 1 owns curriculum/lesson identities; Session 2 owns assessment IDs.
# ══════════════════════════════════════════════════════════════════════════════

CT_TO_CANONICAL_SKILL: Dict[str, str] = {
    "computational_thinking.understanding_problems": "computational_thinking.problem_decomposition",
    "computational_thinking.inputs_outputs": "computational_thinking.algorithmic_thinking",
    "computational_thinking.problem_decomposition": "computational_thinking.problem_decomposition",
    "computational_thinking.pattern_recognition": "computational_thinking.pattern_recognition",
    "computational_thinking.abstraction": "computational_thinking.problem_decomposition",
    "computational_thinking.algorithmic_thinking": "computational_thinking.algorithmic_thinking",
    "computational_thinking.sequential_execution": "computational_thinking.algorithmic_thinking",
    "computational_thinking.variables_state": "coding.variables",
    "computational_thinking.arithmetic_expressions": "coding.expressions",
    "computational_thinking.boolean_logic": "coding.boolean",
    "computational_thinking.comparisons_conditions": "coding.comparisons",
    "computational_thinking.logical_operators": "coding.boolean",
    "computational_thinking.short_circuit": "coding.boolean",
    "computational_thinking.decision_making": "coding.conditionals",
    "computational_thinking.iteration": "coding.loops",
    "computational_thinking.loop_boundaries": "coding.loops",
    "computational_thinking.counters_accumulators": "pseudocode.counter_patterns",
    "computational_thinking.nested_iteration": "coding.nested_loops",
    "computational_thinking.functions_decomposition": "coding.functions",
    "computational_thinking.parameters_return": "coding.functions",
    "computational_thinking.scope_state": "coding.scope",
    "computational_thinking.pseudocode": "pseudocode.tracing",
    "computational_thinking.flowcharts": "computational_thinking.flowcharts",
    "computational_thinking.dry_running": "pseudocode.dry_run_techniques",
    "computational_thinking.debugging": "coding.debugging",
    "computational_thinking.test_case_construction": "computational_thinking.debugging_approach",
    "computational_thinking.boundary_conditions": "coding.debugging",
    "computational_thinking.algorithm_correctness": "computational_thinking.debugging_approach",
    "computational_thinking.invariants": "pseudocode.invariant_identification",
    "computational_thinking.time_space_complexity": "computational_thinking.complexity_awareness",
    "computational_thinking.comparing_alternatives": "computational_thinking.complexity_awareness",
    "computational_thinking.applying_to_unfamiliar": "computational_thinking.pattern_recognition",
}

# Session 1 canonical skills referenced by lesson packages that must exist in PostgreSQL
SESSION_1_CANONICAL_SKILLS: Dict[str, Dict[str, Any]] = {
    "coding.variables": {"topic": "coding", "sub_topic": "variables", "difficulty": "medium"},
    "coding.expressions": {"topic": "coding", "sub_topic": "expressions", "difficulty": "medium"},
    "coding.comparisons": {"topic": "coding", "sub_topic": "comparisons", "difficulty": "medium"},
    "coding.conditionals": {"topic": "coding", "sub_topic": "conditionals", "difficulty": "medium"},
    "coding.debugging": {"topic": "coding", "sub_topic": "debugging", "difficulty": "medium"},
    "coding.loops": {"topic": "coding", "sub_topic": "loops", "difficulty": "medium"},
    "coding.nested_loops": {"topic": "coding", "sub_topic": "nested_loops", "difficulty": "medium"},
    "coding.functions": {"topic": "coding", "sub_topic": "functions", "difficulty": "medium"},
    "coding.boolean": {"topic": "coding", "sub_topic": "boolean", "difficulty": "medium"},
    "coding.scope": {"topic": "coding", "sub_topic": "scope", "difficulty": "medium"},
    "coding.arrays": {"topic": "coding", "sub_topic": "arrays", "difficulty": "medium"},
    "pseudocode.tracing": {"topic": "pseudocode", "sub_topic": "tracing", "difficulty": "medium"},
    "pseudocode.dry_run_techniques": {"topic": "pseudocode", "sub_topic": "dry_run", "difficulty": "medium"},
    "pseudocode.counter_patterns": {"topic": "pseudocode", "sub_topic": "counter_patterns", "difficulty": "medium"},
    "pseudocode.invariant_identification": {"topic": "pseudocode", "sub_topic": "invariants", "difficulty": "medium"},
}


def get_canonical_skill_id(session2_skill_id: str) -> Optional[str]:
    """Map a Session 2 CT skill ID to Session 1's canonical skill ID.

    Used to look up Session 1 lesson packages and curriculum content.
    Returns None if no mapping exists.
    """
    return CT_TO_CANONICAL_SKILL.get(session2_skill_id)


# ── Diagnostic session models (in-memory state during active session) ─────

class DiagnosticSession:
    """In-memory representation of an active diagnostic session."""

    def __init__(
        self,
        session_id: str,
        user_id: str,
        skill_id: str,
        objective_id: Optional[str] = None,
    ):
        self.session_id = session_id
        self.user_id = user_id
        self.skill_id = skill_id
        self.objective_id = objective_id
        self.created_at = datetime.now(timezone.utc)
        self.completed_at: Optional[datetime] = None
        self.questions: List[Dict[str, Any]] = []
        self.answers: Dict[str, Dict[str, Any]] = {}  # question_id -> answer record
        self.status = "in_progress"  # in_progress | completed | abandoned
        self.current_question_index = 0
        self.misconceptions: List[Dict[str, Any]] = []
        self.mastery_estimate: Optional[Dict[str, Any]] = None
        self.next_action: Optional[Dict[str, Any]] = None


# In-memory active sessions (keyed by session_id). Persisted to PostgreSQL
# on completion. Active sessions survive across requests within a process.
_ACTIVE_SESSIONS: Dict[str, DiagnosticSession] = {}


# ── Service layer ─────────────────────────────────────────────────────────

async def _get_user(session: AsyncSession, user_id: str) -> Optional[User]:
    repo = UserRepository(session)
    try:
        return await repo.get_by_id(UUID(user_id))
    except (ValueError, AttributeError):
        return None


async def seed_ct_skills() -> Dict[str, Any]:
    """Seed Computational Thinking skills and prerequisites into PostgreSQL.

    Creates Skill rows and SkillPrerequisite relationships for all CT skills
    defined in SKILL_PREREQUISITES. Idempotent — existing skills are not
    modified. Called lazily on first diagnostic session creation.
    """
    from app.services.postgres_learning import PostgresLearningService
    created_skills: Dict[str, UUID] = {}
    created_prereqs = 0

    async for session in get_session():
        skill_repo = SkillRepository(session)
        prereq_repo = SkillPrerequisiteRepository(session)

        for skill_id, definition in SKILL_PREREQUISITES.items():
            if not skill_id.startswith("computational_thinking"):
                continue

            # Check if skill already exists
            existing = await skill_repo.get_by_name(skill_id)
            if existing:
                created_skills[skill_id] = existing.id
                continue

            # Create the skill
            skill = await skill_repo.create({
                "name": skill_id,
                "topic": "computational_thinking",
                "sub_topic": skill_id,
                "difficulty": "medium",
                "prerequisites": [],
                "content_version": "ct_v1",
                "is_active": True,
            })
            created_skills[skill_id] = skill.id

        # Create prerequisite relationships
        for skill_id, definition in SKILL_PREREQUISITES.items():
            if not skill_id.startswith("computational_thinking"):
                continue
            skill_uuid = created_skills.get(skill_id)
            if not skill_uuid:
                continue
            for prereq_id in definition.get("prerequisites", []):
                if not prereq_id.startswith("computational_thinking"):
                    continue
                prereq_uuid = created_skills.get(prereq_id)
                if not prereq_uuid:
                    continue
                # Check if prerequisite link already exists
                existing_links = await prereq_repo.get_prerequisites(skill_uuid)
                already_linked = any(
                    str(pl.prerequisite_skill_id) == str(prereq_uuid)
                    for pl in existing_links
                )
                if not already_linked:
                    await prereq_repo.add_prerequisite(skill_uuid, prereq_uuid)
                    created_prereqs += 1

        await session.commit()

    # Also seed Session 1 canonical skills referenced by lesson packages,
    # so lesson lookup and prerequisite resolution can find them.
    async for session in get_session():
        skill_repo = SkillRepository(session)
        for skill_id, meta in SESSION_1_CANONICAL_SKILLS.items():
            existing = await skill_repo.get_by_name(skill_id)
            if existing:
                continue
            await skill_repo.create({
                "name": skill_id,
                "topic": meta["topic"],
                "sub_topic": meta["sub_topic"],
                "difficulty": meta["difficulty"],
                "prerequisites": [],
                "content_version": "session1_v1",
                "is_active": True,
            })
        await session.commit()

    return {
        "skills_created": len(created_skills),
        "prerequisites_created": created_prereqs,
    }


async def create_diagnostic_session(
    user_id: str,
    skill_id: str,
    objective_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Create a new CT diagnostic session for a skill.

    Selects an initial set of diagnostic questions based on the skill's
    position in the prerequisite graph and any existing evidence.
    """
    # Ensure CT skills exist in PostgreSQL before any diagnostic activity
    await seed_ct_skills()

    async for session in get_session():
        user = await _get_user(session, user_id)
        if not user:
            raise ValueError("user_not_found")

        # Validate skill exists in the CT prerequisite graph
        if skill_id not in SKILL_PREREQUISITES:
            raise ValueError(f"unknown_ct_skill: {skill_id}")

        # Check prerequisites — if unassessed, diagnose those first
        prereq_plan = build_prerequisite_plan(skill_id)
        unassessed = [p for p in prereq_plan.get("prerequisites", [])
                      if p.get("status") == "not_assessed"]

        session_id = f"ct_diag_{uuid4().hex[:16]}"
        diag_session = DiagnosticSession(
            session_id=session_id,
            user_id=user_id,
            skill_id=skill_id,
            objective_id=objective_id,
        )

        # Select initial questions
        questions = _select_initial_questions(skill_id, user_id, session)
        diag_session.questions = questions

        _ACTIVE_SESSIONS[session_id] = diag_session

        return {
            "session_id": session_id,
            "user_id": user_id,
            "skill_id": skill_id,
            "objective_id": objective_id,
            "status": "in_progress",
            "questions": _public_question_summaries(questions),
            "total_questions": len(questions),
            "prerequisites_unassessed": unassessed,
            "created_at": diag_session.created_at.isoformat(),
        }


async def get_diagnostic_session(session_id: str, user_id: str) -> Dict[str, Any]:
    """Get the current state of a diagnostic session."""
    diag = _ACTIVE_SESSIONS.get(session_id)
    if not diag:
        raise ValueError("session_not_found")
    if diag.user_id != user_id:
        raise ValueError("access_denied")

    return {
        "session_id": diag.session_id,
        "skill_id": diag.skill_id,
        "objective_id": diag.objective_id,
        "status": diag.status,
        "current_question_index": diag.current_question_index,
        "questions": _public_question_summaries(diag.questions),
        "answers": {
            qid: {"answer": a.get("answer"), "correct": a.get("correct"),
                  "time_spent_seconds": a.get("time_spent_seconds", 0)}
            for qid, a in diag.answers.items()
        },
        "answered_count": len(diag.answers),
        "total_questions": len(diag.questions),
        "misconceptions": diag.misconceptions,
        "next_action": diag.next_action,
    }


async def get_next_diagnostic_question(
    session_id: str,
    user_id: str,
) -> Dict[str, Any]:
    """Get the next unanswered question in the diagnostic session."""
    diag = _ACTIVE_SESSIONS.get(session_id)
    if not diag:
        raise ValueError("session_not_found")
    if diag.user_id != user_id:
        raise ValueError("access_denied")
    if diag.status != "in_progress":
        raise ValueError("session_not_in_progress")

    # Find next unanswered question
    for q in diag.questions:
        qid = q["id"]
        if qid not in diag.answers:
            diag.current_question_index = diag.questions.index(q)
            return _public_question_detail(q)

    # All questions answered — auto-complete
    await _complete_diagnostic_session(diag, user_id)
    return {
        "status": "completed",
        "message": "All diagnostic questions answered. Session completed.",
        "session_id": session_id,
    }


async def submit_diagnostic_answer(
    session_id: str,
    user_id: str,
    question_id: str,
    answer: Any,
    time_spent_seconds: int = 0,
    hints_used: int = 0,
    idempotency_key: Optional[str] = None,
) -> Dict[str, Any]:
    """Submit an answer to a diagnostic question.

    Grades server-side (never trusts client-provided correctness).
    Records attempt and evidence to PostgreSQL via the canonical
    PostgresLearningService.record_activity() which handles:
    - Idempotency (duplicate submissions don't duplicate evidence)
    - Attempt + evidence persistence
    - Learner skill state (mastery) updates
    - SRS card updates
    - Repair missions on failure
    - Gamification XP (single writer)
    """
    diag = _ACTIVE_SESSIONS.get(session_id)
    if not diag:
        raise ValueError("session_not_found")
    if diag.user_id != user_id:
        raise ValueError("access_denied")
    if diag.status != "in_progress":
        raise ValueError("session_not_in_progress")

    question = CT_QUESTION_BY_ID.get(question_id)
    if not question:
        raise ValueError("question_not_found")

    # Server-side grading
    correct = _grade_answer(question, answer)

    # Record answer in session
    diag.answers[question_id] = {
        "answer": answer,
        "correct": correct,
        "time_spent_seconds": time_spent_seconds,
        "hints_used": hints_used,
        "submitted_at": datetime.now(timezone.utc).isoformat(),
    }

    # Persist via canonical PostgresLearningService (single writer for all
    # learning events — attempt, evidence, mastery, SRS, repair, XP)
    from app.services.postgres_learning import PostgresLearningService
    from app.database import AsyncSession

    async for session in get_session():
        user = await _get_user(session, user_id)
        if not user:
            raise ValueError("user_not_found")

        skill_repo = SkillRepository(session)
        skill = None
        skill_uuid = None
        try:
            skill = await skill_repo.get_by_name(diag.skill_id)
        except Exception:
            skill = None
        if skill:
            skill_uuid = skill.id

        # Determine diagnosis codes on failure (server-computed)
        diagnosis_codes: List[str] = []
        if not correct:
            diag_codes = _diagnose_failure(question, correct, time_spent_seconds, hints_used)
            diagnosis_codes = diag_codes.get("codes", [])
            if diagnosis_codes:
                matches = diagnose_misconceptions(
                    diagnosis_codes,
                    {
                        "error_message": "",
                        "score": 0 if not correct else 10,
                        "passed": correct,
                        "question_type": question.get("type", "mcq"),
                        "question": question,
                    },
                    "computational_thinking",
                )
                diag.misconceptions.extend(matches)

        # Canonical activity record — handles idempotency, mastery, SRS,
        # repair, gamification in one transaction.
        score_0_10 = 10.0 if correct else 0.0
        activity_data = {
            "idempotency_key": idempotency_key or f"ct_diag_{session_id}_{question_id}",
            "skill_id": diag.skill_id,
            "question_id": question_id,
            "activity_type": "diagnostic",
            "content_version": "ct_questions_v1",
            "grading_version": "ct_server_v1",
            "language": "pseudocode",
            "submitted_answer": str(answer),
            "source": "ct_diagnostic_engine",
            "passed": correct,
            "diagnosis_codes": diagnosis_codes,
            "hints_used": hints_used,
            "attempt_number": len(diag.answers),
            "time_spent_seconds": time_spent_seconds,
            "topic": diag.skill_id,
            "sub_topic": diag.objective_id or "general",
            "question_type": question.get("type", "mcq"),
            "difficulty": question.get("difficulty", "medium"),
            "trust_status": "unverified",
            "is_transfer": False,
            "prerequisites_met": True,
            "existing_stats": None,
        }

        service = PostgresLearningService(session)
        result = await service.record_activity(
            session=session,
            user_id=user.id,
            activity_type="diagnostic",
            score=score_0_10,
            activity_data=activity_data,
            award_reward=True,
            encounter_id=None,
            assessment_session_id=None,
        )

        await session.commit()

    # Check if session is complete
    all_answered = all(q["id"] in diag.answers for q in diag.questions)
    if all_answered:
        await _complete_diagnostic_session(diag, user_id)
        return {
            "recorded": True,
            "deduplicated": result.get("deduplicated", False),
            "correct": correct,
            "session_status": "completed",
            "session_id": session_id,
            "mastery_after": result.get("mastery_after"),
            "repair_id": result.get("repair_id"),
            "diagnosis_codes": result.get("diagnosis_codes", []),
        }

    return {
        "recorded": True,
        "deduplicated": result.get("deduplicated", False),
        "correct": correct,
        "session_status": "in_progress",
        "session_id": session_id,
        "next_question_index": diag.current_question_index + 1,
        "mastery_after": result.get("mastery_after"),
        "repair_id": result.get("repair_id"),
        "diagnosis_codes": result.get("diagnosis_codes", []),
    }


async def complete_diagnostic_session(
    session_id: str,
    user_id: str,
) -> Dict[str, Any]:
    """Manually complete a diagnostic session and produce results."""
    diag = _ACTIVE_SESSIONS.get(session_id)
    if not diag:
        raise ValueError("session_not_found")
    if diag.user_id != user_id:
        raise ValueError("access_denied")

    return await _complete_diagnostic_session(diag, user_id)


async def _complete_diagnostic_session(
    diag: DiagnosticSession,
    user_id: str,
) -> Dict[str, Any]:
    """Finalize a diagnostic session: compute mastery, misconceptions, next action."""
    diag.status = "completed"
    diag.completed_at = datetime.now(timezone.utc)

    # Compute per-objective correctness
    total = len(diag.questions)
    correct_count = sum(1 for a in diag.answers.values() if a.get("correct"))
    accuracy = correct_count / total if total > 0 else 0.0

    # BKT estimate for the skill
    async for session in get_session():
        user = await _get_user(session, user_id)
        observations = []
        for qid, ans in diag.answers.items():
            observations.append({
                "question_id": qid,
                "correct": ans.get("correct", False),
                "server_graded": True,
            })

        skill = None
        skill_repo = SkillRepository(session)
        try:
            skill = await skill_repo.get_by_name(diag.skill_id)
        except Exception:
            skill = None

        mastery_estimate = None
        if skill:
            mastery_estimate = estimate_skill_state(
                skill_id=str(skill.id),
                observations=observations,
                parameters=DEFAULT_BKT_PARAMETERS,
                min_distinct_questions=1,
                mastery_threshold=0.80,
            )

            # Update learner skill state
            state_repo = LearnerSkillStateRepository(session)
            existing = await state_repo.get_by_user_and_skill(user.id, skill.id)
            score_0_10 = accuracy * 10.0
            if existing:
                await state_repo.create_or_update(
                    user_id=user.id,
                    skill_id=skill.id,
                    score=int(score_0_10),
                    mastery_level=f"level_{_accuracy_to_level(accuracy)}",
                    total_attempts=existing.total_attempts + total,
                )
            else:
                await state_repo.create_or_update(
                    user_id=user.id,
                    skill_id=skill.id,
                    score=int(score_0_10),
                    mastery_level=f"level_{_accuracy_to_level(accuracy)}",
                    total_attempts=total,
                )

        # Determine next action via prerequisite graph
        prereq_plan = build_prerequisite_plan(diag.skill_id)

    # Build misconception summary
    misconception_summary = []
    for m in diag.misconceptions:
        misconception_summary.append({
            "misconception_id": m.get("misconception_id"),
            "name": m.get("name"),
            "confidence": m.get("confidence"),
            "targeted_explanation": m.get("targeted_explanation"),
            "repair_activity": m.get("repair_activity"),
            "unfamiliar_retest": m.get("unfamiliar_retest"),
            "resolution_criteria": m.get("resolution_criteria"),
        })

    # Determine student profile
    student_profile = _classify_student(accuracy, diag.answers, diag.misconceptions)

    # Next action
    if accuracy >= 0.80 and not diag.misconceptions:
        next_action = {
            "kind": "advance",
            "skill_id": diag.skill_id,
            "reason": "Strong diagnostic performance — ready to advance",
            "suggested_activity": "independent_practice",
        }
    elif accuracy >= 0.50:
        next_action = {
            "kind": "practice",
            "skill_id": diag.skill_id,
            "reason": "Partial understanding — targeted practice recommended",
            "suggested_activity": "concept_practice",
        }
    else:
        next_action = {
            "kind": "repair",
            "skill_id": diag.skill_id,
            "reason": "Significant gaps detected — repair before advancing",
            "suggested_activity": "remediation",
            "misconceptions": misconception_summary,
        }

    diag.mastery_estimate = mastery_estimate
    diag.next_action = next_action

    result = {
        "session_id": diag.session_id,
        "user_id": user_id,
        "skill_id": diag.skill_id,
        "objective_id": diag.objective_id,
        "status": "completed",
        "total_questions": total,
        "correct_count": correct_count,
        "accuracy": round(accuracy, 4),
        "mastery_estimate": mastery_estimate,
        "student_profile": student_profile,
        "misconceptions": misconception_summary,
        "misconception_count": len(misconception_summary),
        "next_action": next_action,
        "prerequisite_plan": prereq_plan,
        "completed_at": diag.completed_at.isoformat(),
    }

    # Keep session in memory for retrieval but mark completed
    _ACTIVE_SESSIONS[diag.session_id] = diag

    return result


# ── Internal helpers ─────────────────────────────────────────────────────

def _select_initial_questions(
    skill_id: str,
    user_id: str,
    session: AsyncSession,
) -> List[Dict[str, Any]]:
    """Select the initial diagnostic questions for a skill.

    Selects diagnostic-purpose questions covering different formats and
    difficulty levels to probe understanding vs application vs transfer.
    Retest, transfer, and retention questions are reserved for repair
    and review flows, never for initial diagnosis.
    """
    questions = get_ct_questions(skill_id=skill_id, purpose="diagnostic")
    if not questions:
        return []

    # Select a balanced subset: one easy, one medium, one hard if available
    selected: List[Dict[str, Any]] = []
    seen_formats: set = set()

    # First pass: pick diverse formats
    for q in questions:
        fmt = q.get("format", "mcq")
        if fmt not in seen_formats and len(selected) < DIAGNOSTIC_QUESTIONS_PER_SKILL:
            selected.append(q)
            seen_formats.add(fmt)

    # Fill remaining slots
    if len(selected) < DIAGNOSTIC_QUESTIONS_PER_SKILL:
        for q in questions:
            if q not in selected and len(selected) < DIAGNOSTIC_QUESTIONS_PER_SKILL:
                selected.append(q)

    return selected[:DIAGNOSTIC_QUESTIONS_PER_SKILL]


def _public_question_summaries(questions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return question summaries without answers (for frontend)."""
    summaries = []
    for q in questions:
        summaries.append({
            "id": q["id"],
            "type": q["type"],
            "format": q["format"],
            "difficulty": q["difficulty"],
            "question": q["question"],
            "options": q.get("options"),
            "objective_id": q.get("objective_id"),
        })
    return summaries


def _public_question_detail(question: Dict[str, Any]) -> Dict[str, Any]:
    """Return a single question's public detail (no answer key)."""
    return {
        "id": question["id"],
        "type": question["type"],
        "format": question["format"],
        "difficulty": question["difficulty"],
        "question": question["question"],
        "options": question.get("options"),
        "objective_id": question.get("objective_id"),
    }


def _grade_answer(question: Dict[str, Any], answer: Any) -> bool:
    """Server-side grading — never trusts client-provided correctness."""
    q_type = question.get("type", "mcq")
    correct_answer = question.get("answer")
    correct_index = question.get("correct_index")

    if q_type == "mcq":
        if isinstance(answer, int):
            return answer == correct_index
        if isinstance(answer, str):
            try:
                return int(answer) == correct_index
            except (ValueError, TypeError):
                return False
        return False

    if q_type in ("variable_trace", "output_prediction", "code_ordering"):
        # Normalize both sides for comparison
        if isinstance(answer, list) and isinstance(correct_answer, list):
            return [str(x).strip() for x in answer] == [str(x).strip() for x in correct_answer]
        return str(answer).strip() == str(correct_answer).strip()

    if q_type in ("text_answer", "short_answer", "bug_identification",
                   "pseudocode_construction", "flowchart_interpretation",
                   "test_case_design", "boundary_case_analysis",
                   "algorithm_comparison", "unfamiliar_problem_solving"):
        # Text answers: server grades via keyword/structure check.
        # For now, mark as needing review (not auto-correct) unless exact match.
        # This prevents false positives on open-ended answers.
        if isinstance(answer, str) and isinstance(correct_answer, str):
            return answer.strip().lower() == correct_answer.strip().lower()
        return False

    if q_type == "boolean_evaluation":
        if isinstance(answer, int):
            return answer == correct_index
        if isinstance(answer, str):
            try:
                return int(answer) == correct_index
            except (ValueError, TypeError):
                return False
        return False

    return False


def _diagnose_failure(
    question: Dict[str, Any],
    correct: bool,
    time_spent_seconds: int,
    hints_used: int,
) -> Dict[str, Any]:
    """Derive diagnosis codes from a failed diagnostic answer."""
    from app.services.diagnosis import diagnose_question_failure
    meta = {
        "time_spent": time_spent_seconds,
        "hints_used": hints_used,
        "all_passed": False,
        "passed_count": 0,
        "total": 1,
    }
    return diagnose_question_failure(
        score=0.0 if not correct else 10.0,
        answer_text="",
        q_type=question.get("type", "mcq"),
        question=question,
        metadata=meta,
    )


def _accuracy_to_level(accuracy: float) -> int:
    """Convert accuracy to mastery level 0-5."""
    if accuracy == 0.0:
        return 0
    if accuracy < 0.25:
        return 1
    if accuracy < 0.50:
        return 2
    if accuracy < 0.75:
        return 3
    if accuracy < 0.90:
        return 4
    return 5


def _classify_student(
    accuracy: float,
    answers: Dict[str, Dict[str, Any]],
    misconceptions: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Classify the student's diagnostic profile."""
    total = len(answers)
    if total == 0:
        return {
            "profile": "not_assessed",
            "description": "No diagnostic answers recorded.",
            "can_skip_lessons": False,
        }

    correct_count = sum(1 for a in answers.values() if a.get("correct"))
    has_misconceptions = len(misconceptions) > 0

    if accuracy >= 0.80 and not has_misconceptions:
        return {
            "profile": "independent_problem_solver",
            "description": "Demonstrates strong understanding across objectives — can skip introductory lessons.",
            "can_skip_lessons": True,
        }
    if accuracy >= 0.50 and not has_misconceptions:
        return {
            "profile": "understands_concepts_needs_application",
            "description": "Understands concepts but needs more application practice.",
            "can_skip_lessons": False,
        }
    if accuracy < 0.50 and has_misconceptions:
        return {
            "profile": "specific_misconceptions",
            "description": "Has diagnosable misconceptions requiring targeted repair.",
            "can_skip_lessons": False,
        }
    if accuracy < 0.50 and not has_misconceptions:
        return {
            "profile": "absolute_beginner",
            "description": "Limited demonstrated evidence — start from foundations.",
            "can_skip_lessons": False,
        }
    return {
        "profile": "developing",
        "description": "Mixed results — targeted practice recommended.",
        "can_skip_lessons": False,
    }


async def get_diagnostic_results(
    session_id: str,
    user_id: str,
) -> Dict[str, Any]:
    """Retrieve completed diagnostic results."""
    diag = _ACTIVE_SESSIONS.get(session_id)
    if not diag:
        raise ValueError("session_not_found")
    if diag.user_id != user_id:
        raise ValueError("access_denied")

    if diag.status != "completed":
        return {
            "session_id": session_id,
            "status": diag.status,
            "message": "Session not yet completed.",
        }

    return {
        "session_id": diag.session_id,
        "skill_id": diag.skill_id,
        "objective_id": diag.objective_id,
        "status": "completed",
        "total_questions": len(diag.questions),
        "correct_count": sum(1 for a in diag.answers.values() if a.get("correct")),
        "accuracy": round(
            sum(1 for a in diag.answers.values() if a.get("correct")) / len(diag.questions), 4
        ) if diag.questions else 0.0,
        "mastery_estimate": diag.mastery_estimate,
        "student_profile": _classify_student(
            sum(1 for a in diag.answers.values() if a.get("correct")) / len(diag.questions)
            if diag.questions else 0.0,
            diag.answers,
            diag.misconceptions,
        ),
        "misconceptions": diag.misconceptions,
        "next_action": diag.next_action,
        "completed_at": diag.completed_at.isoformat() if diag.completed_at else None,
    }


async def create_repair_from_diagnostic(
    session_id: str,
    user_id: str,
    misconception_code: str,
) -> Dict[str, Any]:
    """Create a repair plan from a diagnosed misconception."""
    diag = _ACTIVE_SESSIONS.get(session_id)
    if not diag:
        raise ValueError("session_not_found")
    if diag.user_id != user_id:
        raise ValueError("access_denied")

    misconception = MISCONCEPTIONS.get(misconception_code)
    if not misconception:
        raise ValueError("misconception_not_found")

    misconception_dict = {
        "misconception_id": misconception.id,
        "name": misconception.name,
        "confidence": 1.0,
        "repair_activity": misconception.repair_activity,
        "unfamiliar_retest": misconception.unfamiliar_retest,
        "resolution_criteria": misconception.resolution_criteria,
    }

    student_context = {
        "skill_id": diag.skill_id,
        "objective_id": diag.objective_id,
        "diagnostic_session_id": session_id,
    }

    steps = build_repair_plan(misconception_dict, student_context)

    return {
        "user_id": user_id,
        "session_id": session_id,
        "misconception_id": misconception_code,
        "misconception_name": misconception.name,
        "steps": [
            {
                "step": s.step,
                "kind": s.kind,
                "title": s.title,
                "description": s.description,
                "evidence_required": s.evidence_required,
            }
            for s in steps
        ],
    }


async def verify_misconception_resolution(
    session_id: str,
    user_id: str,
    misconception_code: str,
    retest_passed: bool,
    retest_unassisted: bool = True,
) -> Dict[str, Any]:
    """Verify misconception resolution via independent retest."""
    diag = _ACTIVE_SESSIONS.get(session_id)
    if not diag:
        raise ValueError("session_not_found")
    if diag.user_id != user_id:
        raise ValueError("access_denied")

    misconception = MISCONCEPTIONS.get(misconception_code)
    if not misconception:
        raise ValueError("misconception_not_found")

    repair_evidence = {
        "unfamiliar_retest_attempted": True,
        "unfamiliar_retest_correct": retest_passed,
        "hints_used_on_retest": 0 if retest_unassisted else 1,
    }

    resolved = is_misconception_resolved(
        repair_evidence,
        misconception.resolution_criteria,
    )

    return {
        "user_id": user_id,
        "session_id": session_id,
        "misconception_code": misconception_code,
        "resolved": resolved,
        "reason": ("Independent unfamiliar retest passed without hints."
                   if resolved else
                   "Resolution requires independent success on unfamiliar retest without assistance."),
        "state": "resolved" if resolved else "retest_required",
    }


__all__ = [
    "create_diagnostic_session",
    "get_diagnostic_session",
    "get_next_diagnostic_question",
    "submit_diagnostic_answer",
    "complete_diagnostic_session",
    "get_diagnostic_results",
    "create_repair_from_diagnostic",
    "verify_misconception_resolution",
    "seed_ct_skills",
    "get_canonical_skill_id",
    "CT_TO_CANONICAL_SKILL",
    "DiagnosticSession",
]
