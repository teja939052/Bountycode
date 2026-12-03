"""Universal interactive learning runtime — PostgreSQL-backed session service.

Manages lesson sessions with server-authoritative evaluation.
All session state is persisted to PostgreSQL via LearningSessionRepository.
Runtime states: presenting → acting → submitting → feedback → transitioning.

Preserves existing canonical learning services (auth, session ownership,
content trust, idempotency, transaction atomicity, mastery rules, BKT, SRS).
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from pydantic import BaseModel, Field

from app.content.curriculum_manifest import (
    CURRICULUM_MANIFEST,
    FRONTEND_STEP_TYPES,
    INSTRUCTIONAL_INTENT,
    SIMULATION_ENGINE_TYPES,
    WIDGET_TYPES,
    validate_manifest,
)
from app.content.curriculum.registry import get_lesson_dict
from app.content.curriculum_quarantine import is_servable
from app.content.world_registry import (
    ALL_WORLDS,
    get_world,
    all_lessons,
    get_lesson_by_id,
    total_lesson_count,
    world_count,
)
from app.content.representative_examples import EXAMPLE_BY_ID

from app.database import AsyncSession, get_session_factory
from app.repositories.learning import (
    LearningSessionRepository,
    LearningAttemptRepository,
    LearningEvidenceRepository,
    LearnerSkillStateRepository,
    ReviewCardRepository,
    RepairMissionRepository,
    SkillRepository,
)

# ─── Runtime States ───────────────────────────────────────────────────────


class LessonState(str, Enum):
    PRESENTING = "presenting"
    ACTING = "acting"
    SUBMITTING = "submitting"
    FEEDBACK = "feedback"
    TRANSITIONING = "transitioning"
    COMPLETED = "completed"
    ERROR = "error"
    OFFLINE = "offline"


# ─── Models ───────────────────────────────────────────────────────────────


class InteractionResult(BaseModel):
    """Result of a student interaction with a widget."""
    correct: Optional[bool] = None
    score: float = 0.0
    max_score: float = 1.0
    feedback: str = ""
    misconception_id: Optional[str] = None
    hint: Optional[str] = None
    next_state: LessonState = LessonState.FEEDBACK
    private_data: Dict[str, Any] = Field(default_factory=dict)  # never sent to client


class SubmissionRecord(BaseModel):
    """Idempotent submission record."""
    submission_id: str
    step_id: str
    student_id: str
    lesson_id: str
    attempt_number: int
    payload: Dict[str, Any]
    result: InteractionResult
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# ─── Widget Registry ──────────────────────────────────────────────────────


class WidgetDefinition(BaseModel):
    """Reusable interaction primitive definition."""
    widget_id: str
    label: str
    widget_type: str  # must be in WIDGET_TYPES
    public_property_schema: Dict[str, Any] = Field(default_factory=dict)
    allowed_actions: List[str] = Field(default_factory=list)
    submission_payload_schema: Dict[str, Any] = Field(default_factory=dict)
    accessibility: Dict[str, Any] = Field(default_factory=dict)
    error_handling: Dict[str, Any] = Field(default_factory=dict)


# In-memory widget registry (production would use a database)
WIDGET_REGISTRY: Dict[str, WidgetDefinition] = {}


def register_widget(widget: WidgetDefinition) -> None:
    """Register a reusable interaction primitive."""
    if widget.widget_type not in WIDGET_TYPES:
        raise ValueError(f"Unknown widget type: {widget.widget_type}")
    WIDGET_REGISTRY[widget.widget_id] = widget


def get_widget(widget_id: str) -> Optional[WidgetDefinition]:
    return WIDGET_REGISTRY.get(widget_id)


# ─── Simulation Engine Interface ─────────────────────────────────────────


class SimulationEngine:
    """Base interface for deterministic simulation engines."""

    engine_id: str
    label: str
    subject: str

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        raise NotImplementedError

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        raise NotImplementedError

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        raise NotImplementedError

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        raise NotImplementedError

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        raise NotImplementedError

    def evaluate_submission(
        self,
        submission: Dict[str, Any],
        private_context: Dict[str, Any],
    ) -> InteractionResult:
        raise NotImplementedError


SIMULATION_ENGINES: Dict[str, SimulationEngine] = {}


def register_simulation_engine(engine: SimulationEngine) -> None:
    SIMULATION_ENGINES[engine.engine_id] = engine


def get_simulation_engine(engine_id: str) -> Optional[SimulationEngine]:
    return SIMULATION_ENGINES.get(engine_id)


# ─── Dynamic Activity Families ───────────────────────────────────────────


class ActivityFamily(BaseModel):
    """Parameterized activity family with deterministic generation."""
    family_id: str
    label: str
    canonical_skill_ids: List[str]
    parameter_constraints: Dict[str, Any] = Field(default_factory=dict)
    generator_id: str
    evaluator_id: str
    difficulty_parameters: Dict[str, Any] = Field(default_factory=dict)
    misconception_mapping: Dict[str, str] = Field(default_factory=dict)
    hint_progression: List[str] = Field(default_factory=list)
    feedback_rules: Dict[str, str] = Field(default_factory=dict)
    transfer_eligible: bool = False
    version: str = "1.0.0"


ACTIVITY_FAMILIES: Dict[str, ActivityFamily] = {}


def register_activity_family(family: ActivityFamily) -> None:
    ACTIVITY_FAMILIES[family.family_id] = family


def get_activity_family(family_id: str) -> Optional[ActivityFamily]:
    return ACTIVITY_FAMILIES.get(family_id)


# ─── Session Manager ─────────────────────────────────────────────────────


class LessonRuntime:
    """Manages lesson sessions with server-authoritative evaluation.

    All session state is persisted to PostgreSQL via LearningSessionRepository.
    No in-memory session storage — sessions survive process restarts.
    """

    def __init__(self) -> None:
        self._session_factory = get_session_factory()

    # ── Session lifecycle ──────────────────────────────────────────

    async def start_session(
        self,
        student_id: str,
        lesson_id: str,
        version: str = "1.0.0",
    ) -> dict:
        """Start a new lesson session. Idempotent — returns existing if in progress."""
        async with self._session_factory() as session:
            repo = LearningSessionRepository(session)

            # Check for existing incomplete session
            existing = await repo.get_by_user_and_lesson(
                UUID(student_id), lesson_id
            )
            if existing:
                return {
                    "session_id": str(existing.id),
                    "lesson_id": existing.lesson_id,
                    "student_id": str(existing.user_id),
                    "version": existing.content_version,
                    "current_step_index": existing.current_step_index,
                    "state": existing.state,
                    "step_results": existing.step_results,
                    "submissions": existing.submissions,
                    "hints_used": existing.hints_used,
                    "simulation_states": existing.simulation_states,
                    "completed": existing.completed,
                }

            # Validate lesson is servable (not quarantined)
            if not is_servable(lesson_id):
                raise ValueError(f"Lesson {lesson_id} is quarantined and cannot be served")

            lesson = get_lesson_by_id(lesson_id)
            if lesson is None:
                lesson = EXAMPLE_BY_ID.get(lesson_id)
            if lesson is None:
                lesson = get_lesson_dict(lesson_id)
            if lesson is None:
                raise ValueError(f"Lesson {lesson_id} not found")

            new_session = await repo.create({
                "user_id": UUID(student_id),
                "lesson_id": lesson_id,
                "content_version": version,
                "current_step_index": 0,
                "state": LessonState.PRESENTING.value,
                "step_results": {},
                "submissions": [],
                "hints_used": {},
                "simulation_states": {},
                "max_retries_per_step": 3,
                "completed": False,
            })
            await session.commit()
            await session.refresh(new_session)

            return {
                "session_id": str(new_session.id),
                "lesson_id": new_session.lesson_id,
                "student_id": str(new_session.user_id),
                "version": new_session.content_version,
                "current_step_index": new_session.current_step_index,
                "state": new_session.state,
                "step_results": new_session.step_results,
                "submissions": new_session.submissions,
                "hints_used": new_session.hints_used,
                "simulation_states": new_session.simulation_states,
                "completed": new_session.completed,
            }

    async def get_session(self, session_id: str) -> Optional[dict]:
        async with self._session_factory() as session:
            repo = LearningSessionRepository(session)
            db_session = await repo.get_by_id(UUID(session_id))
            if db_session is None:
                return None
            return {
                "session_id": str(db_session.id),
                "lesson_id": db_session.lesson_id,
                "student_id": str(db_session.user_id),
                "version": db_session.content_version,
                "current_step_index": db_session.current_step_index,
                "state": db_session.state,
                "step_results": db_session.step_results,
                "submissions": db_session.submissions,
                "hints_used": db_session.hints_used,
                "simulation_states": db_session.simulation_states,
                "completed": db_session.completed,
            }

    # ── Step access ──────────────────────────────────────────────

    async def get_current_step(
        self,
        session_id: str,
    ) -> Tuple[Optional[dict], Optional[Any], Optional[str]]:
        """Return (session_dict, step, error)."""
        async with self._session_factory() as session:
            repo = LearningSessionRepository(session)
            db_session = await repo.get_by_id(UUID(session_id))
            if db_session is None:
                return None, None, "session_not_found"

            lesson = get_lesson_by_id(db_session.lesson_id)
            if lesson is None:
                lesson = EXAMPLE_BY_ID.get(db_session.lesson_id)
            if lesson is None:
                return {
                    "session_id": str(db_session.id),
                    "lesson_id": db_session.lesson_id,
                    "student_id": str(db_session.user_id),
                    "version": db_session.content_version,
                    "current_step_index": db_session.current_step_index,
                    "state": db_session.state,
                    "step_results": db_session.step_results,
                    "submissions": db_session.submissions,
                    "hints_used": db_session.hints_used,
                    "simulation_states": db_session.simulation_states,
                    "completed": db_session.completed,
                }, None, "lesson_not_found"

            steps = lesson.steps
            if db_session.current_step_index >= len(steps):
                return {
                    "session_id": str(db_session.id),
                    "lesson_id": db_session.lesson_id,
                    "student_id": str(db_session.user_id),
                    "version": db_session.content_version,
                    "current_step_index": db_session.current_step_index,
                    "state": db_session.state,
                    "step_results": db_session.step_results,
                    "submissions": db_session.submissions,
                    "hints_used": db_session.hints_used,
                    "simulation_states": db_session.simulation_states,
                    "completed": db_session.completed,
                }, None, "no_more_steps"

            step = steps[db_session.current_step_index]
            return {
                "session_id": str(db_session.id),
                "lesson_id": db_session.lesson_id,
                "student_id": str(db_session.user_id),
                "version": db_session.content_version,
                "current_step_index": db_session.current_step_index,
                "state": db_session.state,
                "step_results": db_session.step_results,
                "submissions": db_session.submissions,
                "hints_used": db_session.hints_used,
                "simulation_states": db_session.simulation_states,
                "completed": db_session.completed,
            }, step, None

    # ── Interaction handling ─────────────────────────────────────

    async def submit_interaction(
        self,
        session_id: str,
        student_id: str,
        action: str,
        action_payload: Dict[str, Any],
    ) -> Tuple[Optional[InteractionResult], Optional[str]]:
        """Process a student interaction. Server-authoritative evaluation.

        All state is persisted to PostgreSQL. Enforces session ownership.
        """
        async with self._session_factory() as session:
            repo = LearningSessionRepository(session)
            db_session = await repo.get_by_id(UUID(session_id))
            if db_session is None:
                return None, "session_not_found"

            # Enforce session ownership
            if str(db_session.user_id) != student_id:
                return None, "session_ownership_mismatch"

            if db_session.completed:
                return None, "lesson_completed"

            # Content trust — validate lesson is servable before any interaction
            if not is_servable(db_session.lesson_id):
                return None, "lesson_quarantined"

            lesson = get_lesson_by_id(db_session.lesson_id)
            if lesson is None:
                lesson = EXAMPLE_BY_ID.get(db_session.lesson_id)
            if lesson is None:
                lesson = get_lesson_dict(db_session.lesson_id)
            if lesson is None:
                return None, "lesson_not_found"

            # Normalize lesson access (object or dict)
            lesson_id_val = lesson.get("id", db_session.lesson_id) if isinstance(lesson, dict) else getattr(lesson, "id", db_session.lesson_id)
            if not is_servable(lesson_id_val):
                return None, "lesson_quarantined"
            steps = lesson.get("steps", []) if isinstance(lesson, dict) else getattr(lesson, "steps", [])
            if db_session.current_step_index >= len(steps):
                return None, "no_more_steps"

            step = steps[db_session.current_step_index]
            step_id = f"{db_session.lesson_id}_step_{db_session.current_step_index}"
            attempt_number = len([s for s in (db_session.submissions or [])
                                  if s.get("step_id") == step_id and (s.get("result") or {}).get("correct") is not None]) + 1

            # Idempotency check — reject duplicate submission IDs
            submission_id = action_payload.get("submission_id")
            if submission_id:
                for existing in db_session.submissions:
                    if existing.get("submission_id") == submission_id:
                        # Return previous result without re-recording
                        return InteractionResult.model_validate({**existing["result"], "private_data": {}}), None

            # Evaluate using simulation engine if attached, else default evaluator
            engine_id = getattr(step, "simulation_engine_id", step.get("simulation_engine_id") if isinstance(step, dict) else None)
            if engine_id:
                result = self._evaluate_simulation_step(
                    step, action, action_payload, db_session, step_id, engine_id
                )
            else:
                result = self._evaluate_default_step(step, action, action_payload)

            if result.correct is not None and attempt_number > db_session.max_retries_per_step:
                return None, "max_retries_exceeded"

            # Deliver misconception-specific feedback when authored and result is incorrect
            if not result.correct and result.misconception_id:
                step_feedback = (
                    step.get("misconception_feedback", {})
                    if isinstance(step, dict)
                    else (getattr(step, "misconception_feedback", {}) or {})
                )
                authored = step_feedback.get(result.misconception_id)
                if authored:
                    result.feedback = authored

            # Record submission (single authoritative path — idempotent)
            submission = SubmissionRecord(
                submission_id=submission_id or str(uuid.uuid4()),
                step_id=step_id,
                student_id=student_id,
                lesson_id=db_session.lesson_id,
                attempt_number=attempt_number,
                payload=action_payload,
                result=result,
            )

            # Persist submission to DB session state
            submissions = list(db_session.submissions or [])
            submissions.append(submission.model_dump())

            # Persist scored evidence to PostgreSQL when result is scored
            if result.correct is not None:
                try:
                    skill_id_val = (
                        step.get("canonical_skill_id")
                        if isinstance(step, dict)
                        else getattr(step, "canonical_skill_id", None)
                    ) or (
                        (
                            step.get("canonical_skill_ids", [None])[0]
                            if isinstance(step, dict)
                            else getattr(step, "canonical_skill_ids", [None])[0]
                        )
                        if (
                            step.get("canonical_skill_ids")
                            if isinstance(step, dict)
                            else getattr(step, "canonical_skill_ids", None)
                        )
                        else None
                    )
                    skill_id_uuid = None
                    if skill_id_val:
                        try:
                            skill_id_uuid = UUID(skill_id_val)
                        except (ValueError, AttributeError):
                            skill_id_uuid = None
                    await self._persist_scored_evidence(
                        session=session,
                        user_id=db_session.user_id,
                        skill_id=skill_id_uuid,
                        question_id=step_id,
                        submission_id=submission.submission_id,
                        action_payload=action_payload,
                        content_version="1.0",
                        grading_version="1.0",
                        language=(
                            step.get("language", "python")
                            if isinstance(step, dict)
                            else getattr(step, "language", "python")
                        ),
                        passed=bool(result.correct),
                        hints_used=db_session.hints_used.get(step_id, 0),
                        attempt_number=attempt_number,
                        score=result.score,
                    )
                except Exception:  # pragma: no cover - PostgreSQL may be unavailable
                    pass  # In-memory submission is still recorded

            # Update session state
            db_session.submissions = submissions
            db_session.step_results[step_id] = result.model_dump()
            db_session.hints_used = db_session.hints_used or {}
            db_session.simulation_states = dict(db_session.simulation_states or {})

            await repo.update(str(db_session.id), {
                "submissions": submissions,
                "step_results": db_session.step_results,
                "hints_used": db_session.hints_used,
                "simulation_states": db_session.simulation_states,
                "updated_at": datetime.now(timezone.utc),
            })

            # Transition state
            new_state = result.next_state
            if new_state == LessonState.TRANSITIONING:
                db_session.current_step_index += 1
                new_state = LessonState.PRESENTING

            # Check completion using the actual lesson definition
            if db_session.current_step_index >= len(steps):
                db_session.completed = True
                new_state = LessonState.COMPLETED

            await repo.update(str(db_session.id), {
                "current_step_index": db_session.current_step_index,
                "state": new_state.value,
                "completed": db_session.completed,
                "updated_at": datetime.now(timezone.utc),
            })

            # Strip private_data before returning to client — never leak server-side data
            result.private_data = {}
            await session.commit()

            return result, None

    # ── Persistence ──────────────────────────────────────────────────────

    async def _persist_scored_evidence(
        self,
        session: AsyncSession,
        user_id: UUID,
        skill_id: Optional[UUID],
        question_id: str,
        submission_id: str,
        action_payload: Dict[str, Any],
        content_version: str,
        grading_version: str,
        language: str,
        passed: bool,
        hints_used: int,
        attempt_number: int,
        score: float,
    ) -> None:
        """Persist scored activity evidence through PostgresLearningService."""
        from app.services.postgres_learning import PostgresLearningService

        service = PostgresLearningService(session)
        await service.record_activity(
            session=session,
            user_id=user_id,
            activity_type="practice",
            score=score,
            activity_data={
                "idempotency_key": submission_id,
                "skill_id": str(skill_id) if skill_id else None,
                "question_id": question_id,
                "content_version": content_version,
                "grading_version": grading_version,
                "language": language,
                "submitted_answer": str(action_payload),
                "passed": passed,
                "hints_used": hints_used,
                "attempt_number": attempt_number,
                "time_spent_seconds": 0,
                "diagnosis_codes": [],
            },
            award_reward=True,
            encounter_id=None,
            assessment_session_id=None,
        )

    async def get_simulation_public_view(
        self,
        session_id: str,
        student_id: str,
        step_id: str,
    ) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        """Return the public view of simulation state for a step.

        Used by the frontend to render the current visualization state.
        Never returns private data. Enforces session ownership.
        """
        async with self._session_factory() as session:
            repo = LearningSessionRepository(session)
            db_session = await repo.get_by_id(UUID(session_id))
            if db_session is None:
                return None, "session_not_found"

            # Enforce session ownership
            if str(db_session.user_id) != student_id:
                return None, "session_ownership_mismatch"

            state = db_session.simulation_states.get(step_id)
            if state is None:
                return None, "no_simulation_state"

            lesson = get_lesson_by_id(db_session.lesson_id)
            if lesson is None:
                lesson = EXAMPLE_BY_ID.get(db_session.lesson_id)
            if lesson is None:
                return None, "lesson_not_found"

            steps = lesson.steps
            try:
                step_index = int(step_id.rsplit("_", 1)[-1])
            except (ValueError, IndexError):
                return None, "invalid_step_id"

            if step_index >= len(steps):
                return None, "step_not_found"

            step = steps[step_index]
            engine_id = getattr(step, "simulation_engine_id", None)
            if engine_id is None:
                return None, "no_simulation_engine"

            engine = get_simulation_engine(engine_id)
            if engine is None:
                return None, "engine_not_available"

            return engine.public_view(state), None

    # ── Evaluation ───────────────────────────────────────────────

    def _evaluate_default_step(
        self,
        step: Any,
        action: str,
        action_payload: Dict[str, Any],
    ) -> InteractionResult:
        """Default evaluation for steps without a simulation engine."""
        step_type = getattr(step, "step_type", "explain")

        if step_type in ("predict_output", "fill_blank", "debug_choice"):
            return self._evaluate_choice_step(step, action_payload)
        if step_type in ("code_lab", "sql_lab"):
            return self._evaluate_code_step(step, action_payload)
        if step_type == "order_steps":
            return self._evaluate_order_step(step, action_payload)

        # Teaching interaction — no mastery awarded
        return InteractionResult(
            correct=None,
            score=0.0,
            max_score=0.0,
            feedback="Teaching interaction recorded.",
            next_state=LessonState.TRANSITIONING,
        )

    async def get_hint(
        self,
        session_id: str,
        step_id: str,
    ) -> Tuple[Optional[str], Optional[str]]:
        """Get progressive hint for a step. Returns (hint, error)."""
        async with self._session_factory() as session:
            repo = LearningSessionRepository(session)
            db_session = await repo.get_by_id(UUID(session_id))
            if db_session is None:
                return None, "session_not_found"

            lesson = get_lesson_by_id(db_session.lesson_id)
            if lesson is None:
                lesson = EXAMPLE_BY_ID.get(db_session.lesson_id)
            if lesson is None:
                return None, "lesson_not_found"

            # Parse step index from step_id (format: lesson_id_step_index)
            try:
                step_index = int(step_id.rsplit("_", 1)[-1])
            except (ValueError, IndexError):
                return None, "invalid_step_id"

            if step_index >= len(lesson.steps):
                return None, "step_not_found"

            step = lesson.steps[step_index]

            # LessonStep has singular 'hint' for manipulate steps; use empty list otherwise
            hints = getattr(step, "hints", None) or (
                [step.hint] if getattr(step, "hint", None) else []
            )
            current_hints_used = db_session.hints_used.get(step_id, 0)

            if current_hints_used >= len(hints):
                return None, "no_more_hints"

            hint = hints[current_hints_used]

            # Update hints_used
            db_session.hints_used = db_session.hints_used or {}
            db_session.hints_used[step_id] = current_hints_used + 1
            await repo.update(str(db_session.id), {
                "hints_used": db_session.hints_used,
                "updated_at": datetime.now(timezone.utc),
            })

            return hint, None

    # ── Evaluation ───────────────────────────────────────────────

    def _evaluate_simulation_step(
        self,
        step: Any,
        action: str,
        action_payload: Dict[str, Any],
        db_session: Any,
        step_id: str,
        engine_id: str,
    ) -> InteractionResult:
        """Evaluate a step that uses a deterministic simulation engine."""
        engine = get_simulation_engine(engine_id)
        if engine is None:
            return InteractionResult(
                correct=None,
                score=0.0,
                max_score=1.0,
                feedback=f"Simulation engine '{engine_id}' not available.",
                next_state=LessonState.ERROR,
            )

        # Initialize simulation state if this is the first interaction with this step.
        # Seed is generated server-side; client-supplied seeds are ignored.
        simulation_states = db_session.simulation_states or {}
        if step_id not in simulation_states:
            parameters = (step.get("simulation_parameters", {}) if isinstance(step, dict) else getattr(step, "simulation_parameters", {})) or {}
            seed = uuid.uuid4().int & 0xFFFFFFFF
            simulation_states[step_id] = engine.initialize(parameters, seed)
            db_session.simulation_states = simulation_states

        state = simulation_states[step_id]

        # ── Determine if this is a submission (scored) or exploration (teaching) ──
        submission_actions = {"predict_variable", "submit_answer", "submit_array",
                              "submit_assignment", "submit_query", "check_constraint"}
        is_submission = action in submission_actions

        if is_submission:
            # Server-authoritative evaluation — never trust client results.
            # Private context is built exclusively from trusted step definition
            # and server-owned simulation state.
            private_context = self._build_private_context(engine, state, step, action_payload)
            result = engine.evaluate_submission(action_payload, private_context)

            # Deliver misconception-specific feedback when authored
            if not result.correct and result.misconception_id:
                step_feedback = getattr(step, "misconception_feedback", {}) or {}
                authored = step_feedback.get(result.misconception_id)
                if authored:
                    result.feedback = authored

            return result
        else:
            # Exploration action — apply deterministic state transition.
            # No submission is recorded here; submit_interaction handles recording.
            allowed = engine.allowed_actions(state)
            if action not in allowed:
                return InteractionResult(
                    correct=None,
                    score=0.0,
                    max_score=1.0,
                    feedback=f"Action '{action}' not allowed in current state.",
                    next_state=LessonState.FEEDBACK,
                )

            new_state = engine.transition(state, action, action_payload)
            simulation_states[step_id] = new_state
            db_session.simulation_states = simulation_states

            # Return public view — no private data leaks to client
            public_view = engine.public_view(new_state)
            return InteractionResult(
                correct=None,
                score=0.0,
                max_score=0.0,
                feedback="State updated.",
                next_state=LessonState.ACTING,
                private_data={"simulation_public_view": public_view},
            )

    def _build_private_context(
        self,
        engine: Any,
        state: Dict[str, Any],
        step: Any,
        action_payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Build private context for server-authoritative evaluation.

        Private context contains expected results that must never be sent
        to the client. Derived from the step definition and simulation state.
        """
        private_context: Dict[str, Any] = {}

        # Expected answer from step definition
        if hasattr(step, "answer") and step.answer:
            private_context["expected_answer"] = step.answer
        if hasattr(step, "correct_index") and step.correct_index is not None:
            private_context["correct_index"] = step.correct_index
        if hasattr(step, "correct_order") and step.correct_order:
            private_context["correct_order"] = step.correct_order
        if hasattr(step, "expected_output") and step.expected_output:
            private_context["expected_output"] = step.expected_output

        # Simulation-derived expected values
        engine_id = getattr(step, "simulation_engine_id", None)
        if engine_id == "programming_state_v1":
            private_context["actual_variables"] = state.get("variables", {})
            private_context["expected_output"] = state.get("output", [])
        elif engine_id == "array_algorithm_v1":
            private_context["actual_array"] = state.get("array", [])
        elif engine_id == "mathematical_v1":
            private_context["expected_value"] = state.get("current_value", 0)
            private_context["tolerance"] = 0.01
        elif engine_id == "relational_table_v1":
            private_context["expected_result"] = state.get("current_result")
        elif engine_id == "constraint_v1":
            # Expected assignment must come from trusted step definition only,
            # never from the client payload.
            expected = getattr(step, "expected_assignment", None)
            private_context["expected_assignment"] = dict(expected) if expected else {}

        return private_context

    def _evaluate_choice_step(
        self,
        step: Any,
        payload: Dict[str, Any],
    ) -> InteractionResult:
        selected = payload.get("selected_index")
        correct_index = getattr(step, "correct_index", None)
        options = getattr(step, "options", [])
        explanation = getattr(step, "explanation", "")

        if selected is None or correct_index is None:
            return InteractionResult(
                correct=None,
                score=0.0,
                max_score=1.0,
                feedback="No selection made.",
                next_state=LessonState.FEEDBACK,
            )

        correct = selected == correct_index
        misconception_id = None if correct else "incorrect_choice"

        # Deliver misconception-specific feedback when authored
        feedback = explanation
        if not correct:
            step_feedback = getattr(step, "misconception_feedback", {}) or {}
            authored = step_feedback.get(misconception_id)
            if authored:
                feedback = authored
            elif not feedback:
                feedback = "Incorrect."

        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback=feedback,
            misconception_id=misconception_id,
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )

    def _evaluate_code_step(self, step: Any, payload: Dict[str, Any]) -> InteractionResult:
        # Server-authoritative: code is evaluated by the compiler service,
        # not trusted from client. Returns pending for async evaluation.
        return InteractionResult(
            correct=None,
            score=0.0,
            max_score=1.0,
            feedback="Code submitted for server evaluation.",
            next_state=LessonState.FEEDBACK,
            private_data={"pending_evaluation": True},
        )

    def _evaluate_order_step(self, step: Any, payload: Dict[str, Any]) -> InteractionResult:
        order = payload.get("order", [])
        correct_order = getattr(step, "correct_order", [])
        correct = order == correct_order
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback="Correct ordering." if correct else "Incorrect ordering.",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )

    def _evaluate_sql_step(self, step: Any, payload: Dict[str, Any]) -> InteractionResult:
        # SQL evaluated server-side against simulated tables
        return InteractionResult(
            correct=None,
            score=0.0,
            max_score=1.0,
            feedback="SQL query submitted for server evaluation.",
            next_state=LessonState.FEEDBACK,
            private_data={"pending_evaluation": True},
        )


# ─── Global runtime instance ─────────────────────────────────────────────

LESSON_RUNTIME = LessonRuntime()

# Ensure manifest is valid at import time
_manifest_errors = validate_manifest(CURRICULUM_MANIFEST)
if _manifest_errors:
    raise RuntimeError(f"Curriculum manifest validation failed: {_manifest_errors}")


# ─── Built-in widget definitions ─────────────────────────────────────────


def _register_builtin_widgets() -> None:
    register_widget(WidgetDefinition(
        widget_id="decision_card",
        label="Decision Card",
        widget_type="decision_card",
        public_property_schema={
            "question": "string",
            "options": "array[{id: string, text: string}]",
        },
        allowed_actions=["select_option"],
        submission_payload_schema={"selected_option_id": "string"},
        accessibility={"aria_label": "decision_card", "keyboard_nav": True},
        error_handling={"invalid_selection": "show_error"},
    ))
    register_widget(WidgetDefinition(
        widget_id="numerical_entry",
        label="Numerical Entry",
        widget_type="numerical_entry",
        public_property_schema={
            "question": "string",
            "unit": "string?",
            "tolerance": "number?",
        },
        allowed_actions=["enter_value", "adjust_value"],
        submission_payload_schema={"value": "number"},
        accessibility={"aria_label": "numerical_entry", "keyboard_nav": True},
        error_handling={"out_of_range": "show_error"},
    ))
    register_widget(WidgetDefinition(
        widget_id="slider",
        label="Slider / Mathematical Manipulation",
        widget_type="slider",
        public_property_schema={
            "min": "number",
            "max": "number",
            "step": "number",
            "initial": "number",
        },
        allowed_actions=["move_slider"],
        submission_payload_schema={"value": "number"},
        accessibility={"aria_label": "slider", "keyboard_nav": True},
        error_handling={"out_of_bounds": "clamp"},
    ))
    register_widget(WidgetDefinition(
        widget_id="parsons_puzzle",
        label="Parsons Code-Ordering Puzzle",
        widget_type="parsons_puzzle",
        public_property_schema={
            "code_blocks": "array[{id: string, code: string}]",
            "target_language": "string",
        },
        allowed_actions=["reorder_block", "submit_order"],
        submission_payload_schema={"order": "array[string]"},
        accessibility={"aria_label": "parsons_puzzle", "keyboard_nav": True},
        error_handling={"invalid_order": "show_error"},
    ))
    register_widget(WidgetDefinition(
        widget_id="cloze_tokens",
        label="Cloze Tokens",
        widget_type="cloze_tokens",
        public_property_schema={
            "text": "string",
            "tokens": "array[{id: string, text: string, options: array[string]}]",
        },
        allowed_actions=["select_token_option"],
        submission_payload_schema={"token_selections": "object"},
        accessibility={"aria_label": "cloze_tokens", "keyboard_nav": True},
        error_handling={"missing_selection": "show_error"},
    ))
    register_widget(WidgetDefinition(
        widget_id="execution_stepper",
        label="Execution Stepper",
        widget_type="execution_stepper",
        public_property_schema={
            "code_lines": "array[{line_number: number, code: string}]",
            "language": "string",
        },
        allowed_actions=["step_forward", "step_backward", "predict_variable"],
        submission_payload_schema={"predicted_state": "object"},
        accessibility={"aria_label": "execution_stepper", "keyboard_nav": True},
        error_handling={"invalid_step": "show_error"},
    ))
    register_widget(WidgetDefinition(
        widget_id="array_manipulation",
        label="Array Manipulation",
        widget_type="array_manipulation",
        public_property_schema={
            "array": "array",
            "pointers": "object",
            "operations": "array[string]",
        },
        allowed_actions=["move_pointer", "compare", "swap", "advance"],
        submission_payload_schema={"actions": "array"},
        accessibility={"aria_label": "array_manipulation", "keyboard_nav": True},
        error_handling={"out_of_bounds": "show_error"},
    ))
    register_widget(WidgetDefinition(
        widget_id="table_manipulation",
        label="Table Manipulation",
        widget_type="table_manipulation",
        public_property_schema={
            "tables": "object",
            "operations": "array[string]",
        },
        allowed_actions=["filter", "project", "join", "aggregate", "sort", "limit"],
        submission_payload_schema={"query": "object"},
        accessibility={"aria_label": "table_manipulation", "keyboard_nav": True},
        error_handling={"invalid_query": "show_error"},
    ))
    register_widget(WidgetDefinition(
        widget_id="code_sandbox",
        label="Code Sandbox",
        widget_type="code_sandbox",
        public_property_schema={
            "language": "string",
            "starter_code": "string?",
            "test_cases": "array",
        },
        allowed_actions=["write_code", "run_tests", "submit"],
        submission_payload_schema={"code": "string"},
        accessibility={"aria_label": "code_sandbox", "keyboard_nav": True},
        error_handling={"compilation_error": "show_error"},
    ))
    register_widget(WidgetDefinition(
        widget_id="constraint_puzzle",
        label="Constraint Puzzle",
        widget_type="constraint_puzzle",
        public_property_schema={
            "entities": "array[string]",
            "positions": "array",
            "constraints": "array[object]",
        },
        allowed_actions=["assign_entity", "unassign_entity", "check_constraint"],
        submission_payload_schema={"assignment": "object"},
        accessibility={"aria_label": "constraint_puzzle", "keyboard_nav": True},
        error_handling={"invalid_assignment": "show_error"},
    ))


# ─── Built-in activity families ─────────────────────────────────────────


def _register_builtin_activity_families() -> None:
    register_activity_family(ActivityFamily(
        family_id="variable_state_prediction",
        label="Variable State Prediction",
        canonical_skill_ids=["coding.variables", "coding.memory_model"],
        parameter_constraints={"num_variables": {"min": 1, "max": 5}},
        generator_id="variable_state_generator_v1",
        evaluator_id="programming_state_evaluator_v1",
        difficulty_parameters={"num_variables": 3, "operation_types": ["assign", "arithmetic"]},
        misconception_mapping={"wrong_value": "assignment_misconception"},
        hint_progression=[
            "Check what value was assigned to each variable.",
            "Remember: the last assignment wins.",
            "Trace through each line in order.",
        ],
        feedback_rules={"correct": "Correct state prediction!", "incorrect": "Actual state: {actual}"},
        transfer_eligible=False,
        version="1.0.0",
    ))
    register_activity_family(ActivityFamily(
        family_id="two_pointer_traversal",
        label="Two Pointers Traversal",
        canonical_skill_ids=["dsa.two_pointers", "dsa.arrays"],
        parameter_constraints={"array_size": {"min": 4, "max": 20}},
        generator_id="two_pointer_generator_v1",
        evaluator_id="array_algorithm_evaluator_v1",
        difficulty_parameters={"array_size": 10, "sorted": True},
        misconception_mapping={"wrong_pointer_move": "pointer_misconception"},
        hint_progression=[
            "Start with pointers at both ends.",
            "Move the pointer that makes progress toward the target.",
            "Stop when pointers meet.",
        ],
        feedback_rules={"correct": "Correct traversal!", "incorrect": "Array state mismatch."},
        transfer_eligible=True,
        version="1.0.0",
    ))
    register_activity_family(ActivityFamily(
        family_id="percentage_change",
        label="Percentage Change",
        canonical_skill_ids=["aptitude.percentage_fundamentals"],
        parameter_constraints={"base_value": {"min": 10, "max": 1000}},
        generator_id="percentage_generator_v1",
        evaluator_id="mathematical_evaluator_v1",
        difficulty_parameters={"base_value": 100, "percentage_range": [10, 50]},
        misconception_mapping={"symmetric_error": "percentage_symmetry_misconception"},
        hint_progression=[
            "Calculate the percentage of the base value.",
            "Add or subtract from the base value.",
            "Check your arithmetic.",
        ],
        feedback_rules={"correct": "Correct!", "incorrect": "Expected: {expected}"},
        transfer_eligible=False,
        version="1.0.0",
    ))
    register_activity_family(ActivityFamily(
        family_id="pseudocode_trace",
        label="Pseudocode Execution Trace",
        canonical_skill_ids=["pseudocode.tracing", "coding.variables", "coding.loops"],
        parameter_constraints={"num_lines": {"min": 3, "max": 10}},
        generator_id="trace_generator_v1",
        evaluator_id="programming_state_evaluator_v1",
        difficulty_parameters={"num_lines": 5, "has_loop": True},
        misconception_mapping={"off_by_one": "loop_boundary_misconception"},
        hint_progression=[
            "Trace variable values line by line.",
            "Watch how loop variables change.",
            "Check the loop termination condition.",
        ],
        feedback_rules={"correct": "Correct trace!", "incorrect": "Variable values differ at line {line}"},
        transfer_eligible=False,
        version="1.0.0",
    ))
    register_activity_family(ActivityFamily(
        family_id="sql_filter_join",
        label="SQL Filter and Join",
        canonical_skill_ids=["sql.where_filtering", "sql.inner_join"],
        parameter_constraints={"num_tables": {"min": 1, "max": 3}},
        generator_id="sql_generator_v1",
        evaluator_id="relational_table_evaluator_v1",
        difficulty_parameters={"num_tables": 2, "has_join": True},
        misconception_mapping={"wrong_join_type": "join_misconception"},
        hint_progression=[
            "Filter rows first with WHERE.",
            "Join tables on matching columns.",
            "Select only needed columns.",
        ],
        feedback_rules={"correct": "Correct query result!", "incorrect": "Expected {expected_rows} rows"},
        transfer_eligible=False,
        version="1.0.0",
    ))
    register_activity_family(ActivityFamily(
        family_id="constraint_arrangement",
        label="Constraint Arrangement",
        canonical_skill_ids=["reasoning.constraint_satisfaction", "reasoning.seating_arrangements"],
        parameter_constraints={"num_entities": {"min": 3, "max": 6}},
        generator_id="constraint_generator_v1",
        evaluator_id="constraint_evaluator_v1",
        difficulty_parameters={"num_entities": 4, "num_constraints": 3},
        misconception_mapping={"constraint_violation": "constraint_misconception"},
        hint_progression=[
            "List all entities and positions.",
            "Apply each constraint one at a time.",
            "Eliminate impossible placements.",
        ],
        feedback_rules={"correct": "Correct arrangement!", "incorrect": "Constraint violated."},
        transfer_eligible=True,
        version="1.0.0",
    ))


# Run registrations
_register_builtin_widgets()
_register_builtin_activity_families()

# Import simulation engines to trigger registration
from app.services import simulation_engines  # noqa: F401


# Package teaching adapters. Keep the existing programming_state_v1 engine
# intact: its authored instruction format differs from the bounded machine IR.
class ProgramMachineEngine(SimulationEngine):
    engine_id = "program_machine_v1"
    label = "Program State Machine"
    subject = "programming"

    def initialize(self, parameters, seed):
        from app.services.program_machine import initialize
        return initialize(parameters["program"], parameters.get("variables"))

    def public_view(self, state):
        from app.services.program_machine import public_view
        return public_view(state)

    def allowed_actions(self, state):
        return self.public_view(state)["allowed_actions"]

    def transition(self, state, action, action_payload):
        from app.services.program_machine import transition
        if action not in self.allowed_actions(state):
            raise ValueError("Action not allowed")
        return transition(state, action)

    def completion_condition(self, state):
        return self.public_view(state)["status"] == "halted"

    def evaluate_submission(self, submission, private_context):
        # A teaching experiment is not an independent assessment.
        return InteractionResult(correct=None, score=0.0, max_score=0.0,
                                 feedback="Use the separate reviewed assessment to demonstrate understanding.",
                                 next_state=LessonState.ACTING)


class DomainLaboratoryEngine(SimulationEngine):
    def __init__(self, engine_id, kind, subject):
        self.engine_id, self.kind, self.subject = engine_id, kind, subject
        self.label = kind.replace("_", " ").title()

    def initialize(self, parameters, seed):
        from copy import deepcopy
        from app.services.domain_laboratories import laboratory_view
        laboratory_view(self.kind, parameters, 0)
        return {"parameters": deepcopy(parameters), "cursor": 0}

    def public_view(self, state):
        from app.services.domain_laboratories import laboratory_view
        return laboratory_view(self.kind, state["parameters"], state["cursor"])

    def allowed_actions(self, state):
        return self.public_view(state)["allowed_actions"]

    def transition(self, state, action, action_payload):
        from app.services.domain_laboratories import laboratory_action
        view = laboratory_action(self.kind, state["parameters"], state["cursor"], action)
        return {"parameters": state["parameters"], "cursor": view["cursor"]}

    def completion_condition(self, state):
        view = self.public_view(state)
        return view["cursor"] + 1 == view["total"]

    def evaluate_submission(self, submission, private_context):
        return InteractionResult(correct=None, score=0.0, max_score=0.0,
                                 feedback="Use the separate reviewed assessment to demonstrate understanding.",
                                 next_state=LessonState.ACTING)


register_simulation_engine(ProgramMachineEngine())
for _engine_id, _kind, _subject in (
    ("bfs_v1", "bfs", "dsa"),
    ("round_robin_v1", "round_robin", "os"),
    ("join_v1", "join", "sql"),
    ("percentage_v1", "percentage", "aptitude"),
):
    register_simulation_engine(DomainLaboratoryEngine(_engine_id, _kind, _subject))
