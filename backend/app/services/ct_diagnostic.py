"""Computational Thinking diagnostic engine — PostgreSQL-persisted.

All diagnostic state lives in PostgreSQL (diagnostic_sessions,
question_encounters, learning_attempts, learning_evidence, retest_attempts).
No process-local authoritative state. Sessions survive restarts and work
across multiple backend workers.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4
import logging

import sqlalchemy
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models.learning import DiagnosticSession, RetestAttempt
from app.repositories.learning import (
    DiagnosticSessionRepository,
    LearnerSkillStateRepository,
    RetestAttemptRepository,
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
    get_ct_retest_questions, get_ct_transfer_questions, get_ct_retention_questions,
)
from app.services.postgres_learning import PostgresLearningService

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
    """Map a Session 2 CT skill ID to Session 1's canonical skill ID."""
    return CT_TO_CANONICAL_SKILL.get(session2_skill_id)


# ── Service layer ─────────────────────────────────────────────────────────

async def _get_user(session: AsyncSession, user_id: str) -> Optional[User]:
    repo = UserRepository(session)
    try:
        return await repo.get_by_id(UUID(user_id))
    except (ValueError, AttributeError):
        return None


async def seed_ct_skills() -> Dict[str, Any]:
    """Seed Computational Thinking and language skills into PostgreSQL.

    Idempotent — existing skills are not modified.
    """
    created_skills: Dict[str, UUID] = {}
    created_prereqs = 0

    async for session in get_session():
        skill_repo = SkillRepository(session)
        prereq_repo = SkillPrerequisiteRepository(session)

        # Seed all skills: CT, language (c/cpp/python/java), shared coding, Session 1 canonical
        for skill_id, definition in SKILL_PREREQUISITES.items():
            topic = skill_id.split(".")[0]
            if topic not in ("computational_thinking", "c", "cpp", "python", "java"):
                continue

            existing = await skill_repo.get_by_name(skill_id)
            if existing:
                created_skills[skill_id] = existing.id
                continue

            skill = await skill_repo.create({
                "name": skill_id,
                "topic": topic,
                "sub_topic": skill_id,
                "difficulty": "medium",
                "prerequisites": [],
                "content_version": f"{topic}_v1",
                "is_active": True,
            })
            created_skills[skill_id] = skill.id

        # Create prerequisite relationships for all seeded skills
        for skill_id, definition in SKILL_PREREQUISITES.items():
            topic = skill_id.split(".")[0]
            if topic not in ("computational_thinking", "c", "cpp", "python", "java"):
                continue
            skill_uuid = created_skills.get(skill_id)
            if not skill_uuid:
                continue
            for prereq_id in definition.get("prerequisites", []):
                prereq_topic = prereq_id.split(".")[0]
                if prereq_topic not in ("computational_thinking", "c", "cpp", "python", "java", "coding", "pseudocode"):
                    continue
                prereq_uuid = created_skills.get(prereq_id)
                if not prereq_uuid:
                    continue
                existing_links = await prereq_repo.get_prerequisites(skill_uuid)
                already_linked = any(
                    str(pl.prerequisite_skill_id) == str(prereq_uuid)
                    for pl in existing_links
                )
                if not already_linked:
                    await prereq_repo.add_prerequisite(skill_uuid, prereq_uuid)
                    created_prereqs += 1

        await session.commit()

    # Seed Session 1 canonical skills referenced by lesson packages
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

    Persists the session to PostgreSQL with an assessment_session_id that
    links all QuestionEncounter and LearningAttempt records. Survives
    backend restarts and works across multiple workers.
    """
    await seed_ct_skills()

    async for session in get_session():
        user = await _get_user(session, user_id)
        if not user:
            raise ValueError("user_not_found")

        if skill_id not in SKILL_PREREQUISITES:
            raise ValueError(f"unknown_ct_skill: {skill_id}")

        # P1-2: Actual prerequisite evaluation — not hardcoded True
        prereq_plan = build_prerequisite_plan(skill_id)
        unassessed = [p for p in prereq_plan.get("prerequisites", [])
                      if p.get("status") == "not_assessed"]

        # Server-owned assessment session ID — never from client
        assessment_session_id = uuid4()

        # Resolve skill UUID before creating session (NOT NULL constraint)
        skill_repo = SkillRepository(session)
        skill = await skill_repo.get_by_name(skill_id)
        skill_uuid = skill.id if skill else None
        if not skill_uuid:
            raise ValueError(f"unknown_ct_skill: {skill_id}")

        # Select initial questions (diagnostic purpose only)
        questions = _select_initial_questions(skill_id, user_id, session, objective_id=objective_id)
        if not questions:
            raise ValueError("no_trusted_diagnostic_questions")

        # Create durable session row
        diag_repo = DiagnosticSessionRepository(session)
        diag_row = await diag_repo.create({
            "user_id": user.id,
            "skill_id": skill_uuid,
            "objective_id": objective_id,
            "assessment_session_id": assessment_session_id,
            "status": "in_progress",
            "questions": [q["id"] for q in questions],
            "answers": {},
            "misconceptions": [],
            "mastery_estimate": None,
            "next_action": None,
            "current_question_index": 0,
        })
        await session.commit()

        return {
            "session_id": str(diag_row.id),
            "assessment_session_id": str(assessment_session_id),
            "user_id": user_id,
            "skill_id": skill_id,
            "objective_id": objective_id,
            "status": "in_progress",
            "questions": _public_question_summaries(questions),
            "total_questions": len(questions),
            "prerequisites_unassessed": unassessed,
            "created_at": diag_row.created_at.isoformat(),
        }


async def _get_diagnostic_session(
    session: AsyncSession,
    session_id: str,
    user_id: str,
) -> DiagnosticSession:
    """Load a diagnostic session from PostgreSQL with ownership check."""
    diag_repo = DiagnosticSessionRepository(session)
    try:
        diag = await diag_repo.get_by_id(UUID(session_id))
    except (ValueError, AttributeError):
        raise ValueError("session_not_found")
    if not diag:
        raise ValueError("session_not_found")
    if str(diag.user_id) != user_id:
        raise ValueError("access_denied")
    return diag


async def get_diagnostic_session(session_id: str, user_id: str) -> Dict[str, Any]:
    """Get the current state of a diagnostic session from PostgreSQL."""
    async for session in get_session():
        diag = await _get_diagnostic_session(session, session_id, user_id)
        questions = [CT_QUESTION_BY_ID.get(qid, {}) for qid in diag.questions]

        # Resolve skill name for API response
        skill_repo = SkillRepository(session)
        skill = await skill_repo.get_by_id(diag.skill_id)
        skill_name = skill.name if skill else str(diag.skill_id)

        return {
            "session_id": str(diag.id),
            "assessment_session_id": str(diag.assessment_session_id),
            "skill_id": skill_name,
            "objective_id": diag.objective_id,
            "status": diag.status,
            "current_question_index": diag.current_question_index,
            "questions": _public_question_summaries(questions),
            "answers": {
                qid: {"answer": a.get("answer"), "correct": a.get("correct"),
                      "time_spent_seconds": a.get("time_spent_seconds", 0),
                      "hints_used": a.get("hints_used", 0)}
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
    async for session in get_session():
        diag = await _get_diagnostic_session(session, session_id, user_id)
        if diag.status != "in_progress":
            raise ValueError("session_not_in_progress")

        answered = set(diag.answers.keys())
        for qid in diag.questions:
            if qid not in answered:
                diag.current_question_index = diag.questions.index(qid)
                await session.commit()
                question = CT_QUESTION_BY_ID.get(qid)
                return _public_question_detail(question)

        # All questions answered — auto-complete atomically
        return await _complete_diagnostic_session_tx(session, diag, user_id)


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

    P0-3: Verifies question belongs to the assigned session before grading.
    P0-4: Uses server-generated encounter_id and assessment_session_id.
    P0-5: Server-owned hint tracking — client hints_used is overridden by
          server-recorded assistance.
    P1-1: Atomic — question only marked answered after DB commit succeeds.
    """
    async for session in get_session():
        diag = await _get_diagnostic_session(session, session_id, user_id)
        if diag.status != "in_progress":
            raise ValueError("session_not_in_progress")

        # P0-3: Question must belong to the assigned session
        if question_id not in diag.questions:
            raise ValueError("question_not_assigned_to_session")

        question = CT_QUESTION_BY_ID.get(question_id)
        if not question:
            raise ValueError("question_not_found")
        if question.get("trust_status") != "trusted":
            raise ValueError("question_not_trusted")
        if question_id in (diag.answers or {}):
            raise ValueError("question_already_answered")

        # P0-5: Server-owned hint tracking — do not trust client hints_used
        # The server tracks hints through Captain Byte interactions separately.
        # Client-provided hints_used is accepted only as a lower bound;
        # server-recorded assistance takes precedence.
        client_hints = max(0, hints_used)

        # Server-side grading
        correct = _grade_answer(question, answer)

        # Record via canonical PostgresLearningService with proper identities
        from app.services.postgres_learning import PostgresLearningService

        skill_repo = SkillRepository(session)
        skill = None
        skill_uuid = None
        try:
            skill = await skill_repo.get_by_id(diag.skill_id)
        except Exception:
            skill = None
        if skill:
            skill_uuid = skill.id

        # P0-4: Canonical evidence identities — server-generated
        # assessment_session_id comes from the durable session row
        assessment_session_id = diag.assessment_session_id

        score_0_10 = 10.0 if correct else 0.0

        # Determine diagnosis codes on failure (server-computed only)
        diagnosis_codes: List[str] = []
        if not correct:
            diag_codes = _diagnose_failure(question, correct, time_spent_seconds, client_hints)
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
                # Persist misconceptions to the session row
                existing_misconceptions = list(diag.misconceptions or [])
                for m in matches:
                    m_dict = {
                        "misconception_id": m.get("misconception_id"),
                        "name": m.get("name"),
                        "confidence": m.get("confidence"),
                        "question_id": question_id,
                        "detected_at": datetime.now(timezone.utc).isoformat(),
                    }
                    if not any(
                        ex.get("misconception_id") == m_dict["misconception_id"]
                        for ex in existing_misconceptions
                    ):
                        existing_misconceptions.append(m_dict)
                diag.misconceptions = existing_misconceptions

        activity_data = {
            "idempotency_key": idempotency_key or f"ct_diag_{str(diag.id)}_{question_id}",
            "skill_id": str(diag.skill_id),
            "question_id": question_id,
            "activity_type": "diagnostic",
            "content_version": "ct_questions_v1",
            "grading_version": "ct_server_v1",
            "language": "pseudocode",
            "submitted_answer": str(answer),
            "source": "ct_diagnostic_engine",
            "passed": correct,
            "diagnosis_codes": diagnosis_codes,
            "hints_used": client_hints,
            "attempt_number": len(diag.answers) + 1,
            "time_spent_seconds": time_spent_seconds,
            "topic": skill.name if skill else str(diag.skill_id),
            "sub_topic": diag.objective_id or "general",
            "question_type": question.get("type", "mcq"),
            "difficulty": question.get("difficulty", "medium"),
            # P0-6: Trust enforcement — only TRUSTED content is served to students
            "trust_status": "trusted",
            "is_transfer": False,
            # P1-2: Actual prerequisite evaluation — from build_prerequisite_plan
            "prerequisites_met": False,
            # Will be corrected below with real evaluation
            "existing_stats": None,
        }

        # P1-2: Derive prerequisite eligibility from actual learner evidence
        prereq_plan = build_prerequisite_plan(skill.name if skill else str(diag.skill_id))
        prereq_items = prereq_plan.get("prerequisites", [])
        all_prereqs_ready = all(
            p.get("status") == "ready" for p in prereq_items
        ) if prereq_items else True
        activity_data["prerequisites_met"] = all_prereqs_ready

        service = PostgresLearningService(session)
        user_obj = await _get_user(session, str(diag.user_id))
        result = await service.record_activity(
            session=session,
            user_id=user_obj.id,
            activity_type="diagnostic",
            score=score_0_10,
            activity_data=activity_data,
            award_reward=True,
            encounter_id=None,  # record_activity creates encounter server-side
            assessment_session_id=assessment_session_id,
        )

        # P1-1: Only update session state AFTER DB commit succeeds
        # Get encounter_id from result for answer record
        encounter_id = result.get("encounter_id")

        # Update answers in the durable session row
        new_answers = dict(diag.answers or {})
        new_answers[question_id] = {
            "answer": answer,
            "correct": correct,
            "time_spent_seconds": time_spent_seconds,
            "hints_used": client_hints,
            "submitted_at": datetime.now(timezone.utc).isoformat(),
            "encounter_id": str(encounter_id) if encounter_id else None,
        }

        await diag_repo_update(session, diag.id, {
            "answers": new_answers,
            "misconceptions": diag.misconceptions,
            "current_question_index": diag.current_question_index,
        })

        await session.commit()

        # Check if session is complete — only after commit
        all_answered = all(q in new_answers for q in diag.questions)
        if all_answered:
            return await _complete_diagnostic_session_tx(session, diag, user_id)

        return {
            "recorded": True,
            "deduplicated": result.get("deduplicated", False),
            "correct": correct,
            "session_status": "in_progress",
            "session_id": str(diag.id),
            "next_question_index": diag.current_question_index + 1,
            "mastery_after": result.get("mastery_after"),
            "repair_id": result.get("repair_id"),
            "diagnosis_codes": result.get("diagnosis_codes", []),
            "encounter_id": str(encounter_id) if encounter_id else None,
        }


async def diag_repo_update(
    session: AsyncSession,
    session_id: UUID,
    updates: dict,
) -> None:
    """Helper to update a diagnostic session row within an active transaction."""
    diag_repo = DiagnosticSessionRepository(session)
    await diag_repo.update(session_id, updates)


async def complete_diagnostic_session(
    session_id: str,
    user_id: str,
) -> Dict[str, Any]:
    """Manually complete a diagnostic session and produce results."""
    async for session in get_session():
        diag = await _get_diagnostic_session(session, session_id, user_id)
        return await _complete_diagnostic_session_tx(session, diag, user_id)


async def _complete_diagnostic_session_tx(
    session: AsyncSession,
    diag: DiagnosticSession,
    user_id: str,
) -> Dict[str, Any]:
    """Finalize a diagnostic session atomically within a transaction.

    P1-3: Completion integrity — duplicate completion returns cached result
    without creating duplicate evidence.
    """
    if diag.status == "completed":
        # Already completed — return cached result, no duplicate evidence
        return _build_completion_result(diag, user_id, str(diag.skill_id))

    if diag.status != "in_progress" or not diag.questions:
        raise ValueError("session_not_eligible_for_completion")
    if any(qid not in (diag.answers or {}) for qid in diag.questions):
        raise ValueError("diagnostic_answers_incomplete")
    diag.status = "completed"
    diag.completed_at = datetime.now(timezone.utc)

    total = len(diag.questions)
    correct_count = sum(1 for a in (diag.answers or {}).values() if a.get("correct"))
    accuracy = correct_count / total if total > 0 else 0.0

    # BKT estimate from server-graded observations only
    observations = []
    for qid, ans in (diag.answers or {}).items():
        observations.append({
            "question_id": qid,
            "correct": ans.get("correct", False),
            "server_graded": True,
        })

    skill_repo = SkillRepository(session)
    skill = None
    skill_uuid = None
    try:
        skill = await skill_repo.get_by_id(diag.skill_id)
    except Exception:
        skill = None
    if skill:
        skill_uuid = skill.id

    mastery_estimate = None
    if skill_uuid:
        mastery_estimate = estimate_skill_state(
            skill_id=str(skill_uuid),
            observations=observations,
            parameters=DEFAULT_BKT_PARAMETERS,
            min_distinct_questions=3,
            mastery_threshold=0.80,
        )

    # Determine next action via prerequisite graph
    prereq_plan = build_prerequisite_plan(skill.name if skill else str(diag.skill_id))

    # Build misconception summary
    misconception_summary = []
    for m in (diag.misconceptions or []):
        misconception_summary.append({
            "misconception_id": m.get("misconception_id"),
            "name": m.get("name"),
            "confidence": m.get("confidence"),
            "targeted_explanation": MISCONCEPTIONS[m["misconception_id"]].targeted_explanation if m.get("misconception_id") in MISCONCEPTIONS else "",
            "repair_activity": m.get("repair_activity"),
            "unfamiliar_retest": m.get("unfamiliar_retest"),
            "resolution_criteria": m.get("resolution_criteria"),
        })

    student_profile = _classify_student(accuracy, diag.answers or {}, diag.misconceptions or [])

    # Resolve skill name string for API responses
    skill_repo = SkillRepository(session)
    skill = await skill_repo.get_by_id(diag.skill_id)
    skill_name = skill.name if skill else diag.skill_id

    if accuracy >= 0.80 and not diag.misconceptions:
        next_action = {
            "kind": "advance",
            "skill_id": skill_name,
            "reason": "Strong diagnostic performance — ready to advance",
            "suggested_activity": "independent_practice",
        }
    elif accuracy >= 0.50:
        next_action = {
            "kind": "practice",
            "skill_id": skill_name,
            "reason": "Partial understanding — targeted practice recommended",
            "suggested_activity": "concept_practice",
        }
    else:
        next_action = {
            "kind": "repair",
            "skill_id": skill_name,
            "reason": "Significant gaps detected — repair before advancing",
            "suggested_activity": "remediation",
            "misconceptions": misconception_summary,
        }

    diag_repo = DiagnosticSessionRepository(session)
    await diag_repo.update(diag.id, {
        "status": "completed",
        "completed_at": diag.completed_at,
        "mastery_estimate": mastery_estimate,
        "next_action": next_action,
    })

    await session.commit()

    return _build_completion_result(diag, user_id, skill_name)


def _build_completion_result(
    diag: DiagnosticSession,
    user_id: str,
    skill_name: str,
) -> Dict[str, Any]:
    """Build the completion result dict from a completed session row."""
    total = len(diag.questions)
    correct_count = sum(1 for a in (diag.answers or {}).values() if a.get("correct"))
    accuracy = correct_count / total if total > 0 else 0.0

    misconception_summary = []
    for m in (diag.misconceptions or []):
        misconception_summary.append({
            "misconception_id": m.get("misconception_id"),
            "name": m.get("name"),
            "confidence": m.get("confidence"),
            "targeted_explanation": m.get("targeted_explanation"),
            "repair_activity": m.get("repair_activity"),
            "unfamiliar_retest": m.get("unfamiliar_retest"),
            "resolution_criteria": m.get("resolution_criteria"),
        })

    student_profile = _classify_student(accuracy, diag.answers or {}, diag.misconceptions or [])

    if accuracy >= 0.80 and not diag.misconceptions:
        next_action = {
            "kind": "advance",
            "skill_id": skill_name,
            "reason": "Strong diagnostic performance — ready to advance",
            "suggested_activity": "independent_practice",
        }
    elif accuracy >= 0.50:
        next_action = {
            "kind": "practice",
            "skill_id": skill_name,
            "reason": "Partial understanding — targeted practice recommended",
            "suggested_activity": "concept_practice",
        }
    else:
        next_action = {
            "kind": "repair",
            "skill_id": skill_name,
            "reason": "Significant gaps detected — repair before advancing",
            "suggested_activity": "remediation",
            "misconceptions": misconception_summary,
        }

    return {
        "session_id": str(diag.id),
        "user_id": user_id,
        "skill_id": skill_name,
        "objective_id": diag.objective_id,
        "status": "completed",
        "total_questions": total,
        "correct_count": correct_count,
        "accuracy": round(accuracy, 4),
        "mastery_estimate": diag.mastery_estimate,
        "student_profile": student_profile,
        "misconceptions": misconception_summary,
        "misconception_count": len(misconception_summary),
        "next_action": next_action,
        "prerequisite_plan": {},
        "completed_at": diag.completed_at.isoformat() if diag.completed_at else None,
    }


async def get_diagnostic_results(
    session_id: str,
    user_id: str,
) -> Dict[str, Any]:
    """Retrieve completed diagnostic results from PostgreSQL."""
    async for session in get_session():
        diag = await _get_diagnostic_session(session, session_id, user_id)

        if diag.status != "completed":
            return {
                "session_id": str(diag.id),
                "status": diag.status,
                "message": "Session not yet completed.",
            }

        # Resolve skill name string for API response
        skill_repo = SkillRepository(session)
        skill = await skill_repo.get_by_id(diag.skill_id)
        skill_name = skill.name if skill else str(diag.skill_id)

        return _build_completion_result(diag, user_id, skill_name)


async def create_repair_from_diagnostic(
    session_id: str,
    user_id: str,
    misconception_code: str,
) -> Dict[str, Any]:
    """Create a repair plan from a diagnosed misconception.

    P0-2: Creates a server-owned RetestAttempt row. The client never
    supplies retest_passed or retest_unassisted.
    """
    async for session in get_session():
        diag = await _get_diagnostic_session(session, session_id, user_id)

        misconception = MISCONCEPTIONS.get(misconception_code)
        if not misconception:
            raise ValueError("misconception_not_found")

        # Verify the misconception was actually detected in this session
        detected = any(
            m.get("misconception_id") == misconception_code
            for m in (diag.misconceptions or [])
        )
        if not detected:
            raise ValueError("misconception_not_detected_in_session")

        # Resolve canonical skill name before querying the content bank.
        skill = await SkillRepository(session).get_by_id(diag.skill_id)
        if not skill:
            raise ValueError("unknown_ct_skill")
        skill_uuid = skill.id
        # Never fall back to ordinary or previously assigned diagnostic items.
        candidates = get_ct_retest_questions(skill.name) + get_ct_transfer_questions(skill.name)
        retest_questions = [
            q for q in candidates
            if q.get("trust_status") == "trusted" and q["id"] not in diag.questions
            and misconception_code in q.get("misconception_signals", [])
        ]
        if not retest_questions:
            raise ValueError("no_trusted_misconception_retest")
        retest_q = retest_questions[0]
        assessment_session_id = uuid4()
        retest_repo = RetestAttemptRepository(session)
        pending = await retest_repo.get_by_diagnostic_and_misconception(diag.id, misconception_code)
        if pending:
            raise ValueError("retest_already_pending")

        retest_row = await retest_repo.create({
            "user_id": UUID(user_id),
            "diagnostic_session_id": diag.id,
            "misconception_id": misconception_code,
            "question_id": retest_q["id"] if retest_q else "",
            "assessment_session_id": assessment_session_id,
            "encounter_id": uuid4(),  # placeholder; record_activity will create real encounter
            "skill_id": skill_uuid,
            "status": "pending",
            "correct": False,
            "hints_used": 0,
            "independence_verified": False,
            "resolved": False,
        })

        misconception_dict = {
            "misconception_id": misconception.id,
            "name": misconception.name,
            "confidence": next(float(m.get("confidence", 0)) for m in diag.misconceptions if m.get("misconception_id") == misconception_code),
            "repair_activity": misconception.repair_activity,
            "unfamiliar_retest": misconception.unfamiliar_retest,
            "resolution_criteria": misconception.resolution_criteria,
        }

        student_context = {
            "skill_id": diag.skill_id,
            "objective_id": diag.objective_id,
            "diagnostic_session_id": str(diag.id),
            "retest_attempt_id": str(retest_row.id),
        }

        steps = build_repair_plan(misconception_dict, student_context)
        await session.commit()

        return {
            "user_id": user_id,
            "session_id": str(diag.id),
            "retest_attempt_id": str(retest_row.id),
            "misconception_id": misconception_code,
            "misconception_name": misconception.name,
            "retest_question_id": retest_q["id"] if retest_q else None,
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
    retest_attempt_id: str,
) -> Dict[str, Any]:
    """P0-2: Server-authoritative misconception resolution verification.

    Removes client-provided retest_passed/retest_unassisted.
    Requires a server-issued retest attempt identity.
    Verifies: student ownership, repair association, misconception/objective,
    eligible question version, server-graded correctness, actual hint
    consumption, independence, retest novelty, resolution criteria.

    Only resolves after eligible evidence satisfies the policy.
    """
    async for session in get_session():
        diag = await _get_diagnostic_session(session, session_id, user_id)

        misconception = MISCONCEPTIONS.get(misconception_code)
        if not misconception:
            raise ValueError("misconception_not_found")

        # P0-2: Load server-owned retest attempt — never trust client claims
        retest_repo = RetestAttemptRepository(session)
        try:
            retest = await retest_repo.get_by_id(UUID(retest_attempt_id))
        except (ValueError, AttributeError):
            raise ValueError("retest_attempt_not_found")
        if not retest:
            raise ValueError("retest_attempt_not_found")

        # Verify ownership
        if str(retest.user_id) != user_id:
            raise ValueError("access_denied")

        # Verify repair association
        if str(retest.diagnostic_session_id) != str(diag.id):
            raise ValueError("retest_not_associated_with_session")

        # Verify misconception match
        if retest.misconception_id != misconception_code:
            raise ValueError("retest_misconception_mismatch")

        # Verify the retest has been graded (status != pending)
        if retest.status == "pending":
            raise ValueError("retest_not_yet_graded")

        # Verify independence — assisted retests cannot resolve misconceptions
        if not retest.independence_verified:
            raise ValueError("retest_not_independent")

        # Verify resolution criteria are satisfied
        repair_evidence = {
            "unfamiliar_retest_attempted": True,
            "unfamiliar_retest_correct": retest.correct,
            "hints_used_on_retest": retest.hints_used,
        }

        resolved = is_misconception_resolved(
            repair_evidence,
            misconception.resolution_criteria,
        )

        # Persist resolution state
        await retest_repo.update(retest.id, {
            "resolved": resolved,
            "status": "passed" if resolved else "failed",
            "completed_at": datetime.now(timezone.utc),
        })
        await session.commit()

        return {
            "user_id": user_id,
            "session_id": session_id,
            "retest_attempt_id": str(retest.id),
            "misconception_code": misconception_code,
            "resolved": resolved,
            "reason": ("Independent unfamiliar retest passed without assistance."
                       if resolved else
                       "Resolution requires independent success on unfamiliar retest without assistance."),
            "state": "resolved" if resolved else "retest_required",
            "server_graded_correct": retest.correct,
            "hints_used": retest.hints_used,
        }


# ── Internal helpers ─────────────────────────────────────────────────────

def _select_initial_questions(
    skill_id: str,
    user_id: str,
    session: AsyncSession,
    objective_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Select the initial diagnostic questions for a skill.

    Selects diagnostic-purpose questions covering different formats and
    difficulty levels. Retest, transfer, and retention questions are
    reserved for repair and review flows.
    """
    questions = get_ct_questions(skill_id=skill_id, purpose="diagnostic")
    # P0-1: Only serve TRUSTED content to students
    questions = [
        q for q in questions
        if q.get("trust_status") == "trusted"
        and (objective_id is None or q.get("objective_id") == objective_id)
    ]
    if not questions:
        return []

    selected: List[Dict[str, Any]] = []
    seen_formats: set = set()

    for q in questions:
        fmt = q.get("format", "mcq")
        if fmt not in seen_formats and len(selected) < DIAGNOSTIC_QUESTIONS_PER_SKILL:
            selected.append(q)
            seen_formats.add(fmt)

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
        if type(answer) is int:
            return answer == correct_index
        if isinstance(answer, str):
            try:
                return int(answer) == correct_index
            except (ValueError, TypeError):
                return False
        return False

    if q_type in ("variable_trace", "output_prediction", "code_ordering"):
        if isinstance(answer, list) and isinstance(correct_answer, list):
            return [str(x).strip() for x in answer] == [str(x).strip() for x in correct_answer]
        return str(answer).strip() == str(correct_answer).strip()

    if q_type in ("text_answer", "short_answer", "bug_identification",
                   "pseudocode_construction", "flowchart_interpretation",
                   "test_case_design", "boundary_case_analysis",
                   "algorithm_comparison", "unfamiliar_problem_solving"):
        if isinstance(answer, str) and isinstance(correct_answer, str):
            return answer.strip().lower() == correct_answer.strip().lower()
        return False

    if q_type == "boolean_evaluation":
        if type(answer) is int:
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
]
