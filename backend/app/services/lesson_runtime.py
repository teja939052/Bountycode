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
from functools import lru_cache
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
from app.content.lesson_access import lesson_available, preview_enabled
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
    current_step_index: Optional[int] = None  # authoritative persisted cursor
    completed: Optional[bool] = None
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

# ``join_v1`` was emitted by an older intake package. Keep it as a read-only
# compatibility alias; there is still exactly one relational implementation.
SIMULATION_ENGINE_ALIASES = {
    "join_v1": "relational_table_v1",
}

# Actions that submit an answer for grading. Exploration actions are persisted
# for resume/idempotency, but they must not consume the answer retry budget.
_SCORING_ACTIONS = frozenset({
    "predict_variable",
    "submit_answer",
    "submit_array",
    "submit_assignment",
    "submit_query",
    "check_constraint",
    "select_option",
    "check_answer",
})


def _step_value(step: Any, field: str, default: Any = None) -> Any:
    """Read a lesson-step field from either a model-backed or dict-backed step."""
    if isinstance(step, dict):
        return step.get(field, default)
    return getattr(step, field, default)


def _lesson_steps(lesson: Any) -> List[Any]:
    """Read lesson steps without assuming the source is a Pydantic model."""
    if isinstance(lesson, dict):
        return lesson.get("steps", [])
    return getattr(lesson, "steps", [])


def _is_scored_submission(record: Dict[str, Any]) -> bool:
    """Classify persisted records, including records written before this flag."""
    if "is_submission" in record:
        return bool(record["is_submission"])
    return record.get("action") in _SCORING_ACTIONS


def register_simulation_engine(engine: SimulationEngine) -> None:
    SIMULATION_ENGINES[engine.engine_id] = engine


def get_simulation_engine(engine_id: str) -> Optional[SimulationEngine]:
    if not isinstance(engine_id, str):
        return None
    canonical_id = SIMULATION_ENGINE_ALIASES.get(engine_id, engine_id)
    return SIMULATION_ENGINES.get(canonical_id)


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



def _available_runtime_lesson(lesson_id: str):
    # Runtime and direct lesson routes share the same metadata gate.
    if lesson_id.startswith("released-practice:"):
        return None
    # Candidate lessons are available only in the explicitly enabled review
    # environment. They are adapted into the existing runtime shape so an
    # authenticated reviewer can step through real simulations, while they
    # remain outside the production cache and publication registry.
    if lesson_id.startswith("kinetic.") and preview_enabled():
        from app.content.curriculum.candidate_preview import load_candidate_package
        from app.content.lesson_package import package_to_lesson_definition

        candidate = load_candidate_package(lesson_id)
        if candidate is not None:
            return package_to_lesson_definition(candidate)
    lesson = get_lesson_by_id(lesson_id) or EXAMPLE_BY_ID.get(lesson_id) or get_lesson_dict(lesson_id)
    if lesson is None:
        lesson = _canonical_package_lesson(lesson_id)
        if lesson is None:
            return None
    raw = lesson if isinstance(lesson, dict) else lesson.model_dump()
    return lesson if lesson_available(raw, lesson_id, preview=preview_enabled()) else None


def _runtime_version(lesson, fallback="1.0.0"):
    raw = lesson if isinstance(lesson, dict) else lesson.model_dump()
    return str(raw.get("content_version") or raw.get("version") or fallback)


class LessonSessionVersionChanged(ValueError):
    """An owned, unfinished session needs an explicit content migration."""


@lru_cache(maxsize=512)
def _canonical_package_lesson(lesson_id: str) -> Optional[Dict[str, Any]]:
    """Adapt a validated canonical LessonPackage for the existing server runtime.

    Keep the package source authoritative and preserve private assessment refs
    only on the server-side step definition. The public content route still
    returns its own redacted projection.
    """
    if not isinstance(lesson_id, str) or not lesson_id or "/" in lesson_id or "\\" in lesson_id:
        return None
    from pathlib import Path
    from app.content.lesson_package import LessonPackage, package_to_lesson_definition

    package_dir = Path(__file__).resolve().parent.parent / "content" / "lesson_packages"
    path = (package_dir / f"{lesson_id}.json").resolve()
    if path.parent != package_dir.resolve():
        return None
    try:
        package = LessonPackage.model_validate_json(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    if package.lesson_id != lesson_id:
        return None
    return package_to_lesson_definition(package)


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
        lesson = _available_runtime_lesson(lesson_id)
        if lesson is None:
            raise ValueError("Lesson is unavailable")
        version = _runtime_version(lesson)
        async with self._session_factory() as session:
            repo = LearningSessionRepository(session)

            # Check for existing incomplete session
            existing = await repo.get_by_user_and_lesson(
                UUID(student_id), lesson_id
            )
            if existing:
                if existing.content_version != version:
                    raise LessonSessionVersionChanged("Lesson version changed; session migration required")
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

            lesson = _available_runtime_lesson(db_session.lesson_id)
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

            steps = lesson.get("steps", []) if isinstance(lesson, dict) else lesson.steps
            if not 0 <= db_session.current_step_index < len(steps):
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
        requested_step_id: Optional[str] = None,
    ) -> Tuple[Optional[InteractionResult], Optional[str]]:
        """Process a student interaction. Server-authoritative evaluation.

        All state is persisted to PostgreSQL. Enforces session ownership.
        """
        if not isinstance(action_payload, dict):
            return None, "invalid_action_payload"
        async with self._session_factory() as session:
            repo = LearningSessionRepository(session)
            db_session = await repo.get_by_id_for_update(UUID(session_id))
            if db_session is None:
                return None, "session_not_found"

            # Enforce session ownership
            if str(db_session.user_id) != student_id:
                return None, "session_ownership_mismatch"

            lesson = _available_runtime_lesson(db_session.lesson_id)
            if lesson is None:
                return None, "lesson_quarantined"
            if _runtime_version(lesson) != db_session.content_version:
                return None, "lesson_version_changed"

            submission_id = action_payload.get("submission_id")
            if submission_id:
                for existing in db_session.submissions or []:
                    if existing.get("submission_id") == submission_id:
                        if (
                            existing.get("payload") != action_payload
                            or existing.get("action") != action
                            or (
                                requested_step_id is not None
                                and existing.get("step_id") != requested_step_id
                            )
                        ):
                            return None, "submission_conflict"
                        return InteractionResult.model_validate(existing["result"]).model_copy(update={
                            "private_data": {},
                            "current_step_index": db_session.current_step_index,
                            "completed": db_session.completed,
                        }), None

            if db_session.completed:
                return None, "lesson_completed"

            # Content trust — validate lesson is servable before any interaction
            if not is_servable(db_session.lesson_id):
                return None, "lesson_quarantined"

            lesson = _available_runtime_lesson(db_session.lesson_id)
            if lesson is None:
                return None, "lesson_not_found"

            # Normalize lesson access (object or dict)
            lesson_id_val = lesson.get("id", db_session.lesson_id) if isinstance(lesson, dict) else getattr(lesson, "id", db_session.lesson_id)
            if not is_servable(lesson_id_val):
                return None, "lesson_quarantined"
            steps = lesson.get("steps", []) if isinstance(lesson, dict) else getattr(lesson, "steps", [])
            if db_session.current_step_index >= len(steps):
                return None, "no_more_steps"

            current_step_index = db_session.current_step_index
            target_step_index = current_step_index
            out_of_order = False
            if requested_step_id is not None:
                prefix = f"{db_session.lesson_id}_step_"
                if not requested_step_id.startswith(prefix):
                    return None, "invalid_step_id"
                try:
                    target_step_index = int(requested_step_id[len(prefix):])
                except (TypeError, ValueError):
                    return None, "invalid_step_id"
                if not 0 <= target_step_index < len(steps):
                    return None, "invalid_step_id"
                out_of_order = target_step_index != current_step_index

            step = steps[target_step_index]
            engine_id = _step_value(step, "simulation_engine_id")
            if out_of_order and (not engine_id or _step_value(step, "assessment_ref")):
                return None, "step_not_current"
            step_id = f"{db_session.lesson_id}_step_{target_step_index}"
            is_formative_decision_card = self._is_formative_decision_card(step)
            is_formative_choice = is_formative_decision_card and action == "select_option"
            is_submission = (action in _SCORING_ACTIONS or (
                bool(_step_value(step, "assessment_ref")) and action in {"run_tests", "submit"}
            )) and not is_formative_choice
            scored_attempts = [
                s
                for s in (db_session.submissions or [])
                if s.get("step_id") == step_id and _is_scored_submission(s)
            ]
            attempt_number = len(scored_attempts) + 1

            if is_submission and attempt_number > db_session.max_retries_per_step:
                return None, "max_retries_exceeded"

            # Evaluate using simulation engine if attached, else default evaluator
            is_authored_choice = (
                _step_value(step, "step_type") in {"predict_output", "fill_blank", "debug_choice", "practice", "predict", "quiz", "assessment", "retrieve", "transfer"}
                and action in {"submit_answer", "select_option", "check_answer"}
                and ("selected_index" in action_payload or "selected_option_id" in action_payload)
                and bool(_step_value(step, "options", []))
            )
            if _step_value(step, "assessment_ref"):
                result = await self._evaluate_released_code_step(
                    session, lesson, step, action, action_payload, db_session
                )
                if result is None:
                    # Unavailable releases, invalid contracts and infrastructure failures
                    # are not student mistakes and must not consume retries or progress.
                    return None, "lesson_grader_unavailable"
            elif is_formative_decision_card:
                result = self._evaluate_formative_decision_card(
                    step, action, action_payload, db_session, step_id
                )
            elif engine_id and not is_authored_choice:
                result = self._evaluate_simulation_step(
                    step, action, action_payload, db_session, step_id, engine_id
                )
            else:
                result = self._evaluate_default_step(step, action, action_payload)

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

            # Transition state
            new_state = result.next_state
            if new_state == LessonState.TRANSITIONING and not out_of_order:
                db_session.current_step_index += 1
                new_state = LessonState.PRESENTING

            # Check completion using the actual lesson definition
            if not out_of_order and db_session.current_step_index >= len(steps):
                db_session.completed = True
                db_session.completed_at = datetime.now(timezone.utc)
                new_state = LessonState.COMPLETED
            elif out_of_order and new_state == LessonState.TRANSITIONING:
                new_state = LessonState.PRESENTING

            # Return the same authoritative state persisted for this request.
            result.next_state = new_state
            result.current_step_index = db_session.current_step_index
            result.completed = db_session.completed

            # Store the final authoritative transition for deterministic replay.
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
            submissions.append({
                **submission.model_dump(mode="json"),
                "action": action,
                "is_submission": is_submission and (not _step_value(step, "assessment_ref") or result.correct is not None),
            })

            # Teaching runtime scores are formative, not independent encounters.
            # Persist the session result below, not a second evidence or reward event.
            # Independent assessment must use the canonical graded encounter writer.

            # Update session state
            db_session.submissions = submissions
            db_session.step_results = {**(db_session.step_results or {}), step_id: result.model_dump(mode="json")}
            db_session.hints_used = db_session.hints_used or {}
            db_session.simulation_states = db_session.simulation_states or {}

            await repo.update(db_session.id, {
                "submissions": submissions,
                "current_step_index": db_session.current_step_index,
                "state": new_state.value,
                "completed": db_session.completed,
                **({"completed_at": db_session.completed_at} if db_session.completed else {}),
                "step_results": db_session.step_results,
                "hints_used": db_session.hints_used,
                "simulation_states": db_session.simulation_states,
                "updated_at": datetime.now(timezone.utc),
            })

            # Strip private_data before returning to client — never leak server-side data
            await session.commit()
            result.private_data = {}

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
            db_session = await repo.get_by_id_for_update(UUID(session_id))
            if db_session is None:
                return None, "session_not_found"

            # Enforce session ownership
            if str(db_session.user_id) != student_id:
                return None, "session_ownership_mismatch"

            lesson = _available_runtime_lesson(db_session.lesson_id)
            if lesson is None:
                return None, "lesson_not_found"
            if _runtime_version(lesson) != db_session.content_version:
                return None, "lesson_version_changed"

            steps = _lesson_steps(lesson)
            try:
                step_index = int(step_id.rsplit("_", 1)[-1])
            except (ValueError, IndexError):
                return None, "invalid_step_id"

            if step_index < 0 or step_index >= len(steps):
                return None, "step_not_found"
            if step_id != f"{db_session.lesson_id}_step_{step_index}":
                return None, "invalid_step_id"

            step = steps[step_index]
            engine_id = _step_value(step, "simulation_engine_id")
            if engine_id is None:
                return None, "no_simulation_engine"

            engine = get_simulation_engine(engine_id)
            if engine is None:
                return None, "engine_not_available"

            simulation_states = dict(db_session.simulation_states or {})
            state = simulation_states.get(step_id)
            if state is None:
                if db_session.completed:
                    return None, "no_simulation_state"
                try:
                    state = engine.initialize(
                        _step_value(step, "simulation_parameters", {}) or {},
                        uuid.uuid4().int & 0xFFFFFFFF,
                    )
                except (TypeError, ValueError, KeyError):
                    return None, "invalid_simulation_configuration"
                simulation_states[step_id] = state
                await repo.update(db_session.id, {
                    "simulation_states": simulation_states,
                    "updated_at": datetime.now(timezone.utc),
                })
                await session.commit()
            return engine.public_view(state), None

    # ── Evaluation ───────────────────────────────────────────────

    async def _evaluate_released_code_step(
        self, session, lesson, step, action, payload, db_session,
    ) -> Optional[InteractionResult]:
        """Grade a teaching Build only against a version-pinned released question.

        Independent assessments remain in released_assessment; never consume
        reserved questions, emit independent evidence, or award mastery here.
        """
        from app.services.question_store import get_grading_question
        from app.services.compiler_contracts import (
            CompilerContractError, normalize_question_contract,
            normalize_test_cases, safe_execution_result,
        )
        from app.services.code_executor import CodeExecutionEngine
        from app.services.cognitive_evidence import record_exposure

        params = _step_value(step, "simulation_parameters", {}) or {}
        ref = _step_value(step, "assessment_ref")
        version = params.get("assessment_version")
        language = _step_value(step, "language") or params.get("language")
        skill = _step_value(lesson, "skill_id") or _step_value(lesson, "canonical_skill")
        if (_step_value(step, "widget_id") != "code_sandbox"
                or not isinstance(version, str) or not version.strip()
                or language not in {"c", "cpp", "python", "java"} or not skill):
            return None
        if action not in {"run_tests", "submit"}:
            return InteractionResult(
                max_score=0.0, feedback="Submit your code for the reviewed practice check.",
                next_state=LessonState.ACTING,
            )
        code = payload.get("code")
        if not isinstance(code, str) or not code.strip():
            return InteractionResult(max_score=0.0, feedback="Enter code before submitting.",
                                     next_state=LessonState.ACTING)
        question = await get_grading_question(ref, session=session, version=version, lock=True)
        if (not question or question.get("format") != "code"
                or question.get("id") != ref or question.get("version") != version
                or question.get("assessment_only") is True
                or "cognitive_protocol" in question or "cognitive_check" in question
                or question.get("skill_id") != skill
                or question.get("language") not in (None, language)):
            return None
        try:
            contract = normalize_question_contract(question, language)
            # The existing formative compiler path supports stdin/stdout only.
            # Never downgrade a function/class contract into a program contract.
            if not contract.is_stdio:
                return None
            cases = normalize_test_cases(question, contract)
        except CompilerContractError:
            return None
        raw = await CodeExecutionEngine().execute_against_test_cases(
            code, language, [case.as_executor_case() for case in cases]
        )
        if not isinstance(raw, dict):
            return None
        verdict = safe_execution_result(raw, contract, cases)
        if not verdict["grading_valid"] or verdict["execution_state"] != "completed":
            return None
        db_session.simulation_states = record_exposure(db_session.simulation_states, question)
        passed = verdict["all_passed"]
        return InteractionResult(
            correct=passed, score=verdict["score"] / 100,
            feedback=verdict["summary"] + ". Guided practice only; independent proof is separate.",
            next_state=LessonState.TRANSITIONING if passed else LessonState.FEEDBACK,
        )

    def _is_formative_decision_card(self, step: Any) -> bool:
        data = step if isinstance(step, dict) else step.model_dump()
        options = data.get("options")
        return bool(
            data.get("step_type") in {"interactive", "visual_lab"}
            and data.get("widget_id") == "decision_card"
            and not data.get("simulation_engine_id")
            and not data.get("assessment_ref")
            and type(data.get("correct_index")) is not int
            and isinstance(options, list)
            and len(options) >= 2
        )

    def _evaluate_formative_decision_card(
        self,
        step: Any,
        action: str,
        action_payload: Dict[str, Any],
        db_session: Any,
        step_id: str,
    ) -> InteractionResult:
        """Record an ungraded prediction and require an explicit Continue."""
        data = step if isinstance(step, dict) else step.model_dump()
        options = data.get("options") or []
        if action == "select_option":
            selected_id = action_payload.get("selected_option_id")
            selected_index = action_payload.get("selected_index")
            if selected_id is not None:
                matches = [
                    index for index, option in enumerate(options)
                    if isinstance(option, dict) and option.get("id") == selected_id
                ]
                if len(matches) != 1 or (
                    selected_index is not None
                    and (type(selected_index) is not int or selected_index != matches[0])
                ):
                    return InteractionResult(
                        correct=None, score=0.0, max_score=0.0,
                        feedback="Choose one of the available options.",
                        next_state=LessonState.ACTING,
                    )
            elif type(selected_index) is int and 0 <= selected_index < len(options):
                pass
            else:
                return InteractionResult(
                    correct=None, score=0.0, max_score=0.0,
                    feedback="Choose one of the available options.",
                    next_state=LessonState.ACTING,
                )
            return InteractionResult(
                correct=None, score=0.0, max_score=0.0,
                feedback="Prediction saved. Continue when you are ready to compare it with the explanation.",
                next_state=LessonState.ACTING,
            )
        if action in {"continue", "advance", "acknowledge"}:
            has_saved_choice = any(
                item.get("step_id") == step_id
                and item.get("action") == "select_option"
                and not _is_scored_submission(item)
                for item in (db_session.submissions or [])
            )
            return InteractionResult(
                correct=None,
                score=0.0,
                max_score=0.0,
                feedback="Prediction step completed." if has_saved_choice else "Make a prediction before continuing.",
                next_state=LessonState.TRANSITIONING if has_saved_choice else LessonState.ACTING,
            )
        return InteractionResult(
            correct=None, score=0.0, max_score=0.0,
            feedback="Choose an option, then use Continue.",
            next_state=LessonState.ACTING,
        )

    def _evaluate_default_step(self, step: Any, action: str, action_payload: Dict[str, Any]) -> InteractionResult:
        """Only explicitly supported teaching actions can advance the lesson."""
        data = step if isinstance(step, dict) else step.model_dump()
        kind = data.get("step_type")
        if (kind == "visual_lab" and data.get("widget_id") == "code_sandbox"
                and data.get("scored") is False and not data.get("assessment_ref")):
            if action in {"continue", "advance", "acknowledge"}:
                return InteractionResult(max_score=0.0, feedback="Guided practice acknowledged.",
                                         next_state=LessonState.TRANSITIONING)
            return InteractionResult(max_score=0.0, feedback="Run code locally, then continue when ready.",
                                     next_state=LessonState.ACTING)
        if kind == "assessment" and data.get("assessment_ref"):
            return InteractionResult(
                correct=None,
                score=0.0,
                max_score=0.0,
                feedback="This assessment is not connected to an approved server-side grader yet.",
                next_state=LessonState.ERROR,
            )
        if kind in {"predict_output", "fill_blank", "debug_choice", "practice", "predict", "quiz", "assessment", "retrieve", "transfer"}:
            if action not in {"submit_answer", "select_option", "predict_variable", "check_answer"}:
                return InteractionResult(feedback="Submit an answer first.", next_state=LessonState.ACTING)
            from app.services.lesson_service import _grade_step_answer
            options = data.get("options") or []
            value = action_payload.get("selected_index", action_payload.get("predicted_value", action_payload.get("submitted_result")))
            if type(data.get("correct_index")) is not int and isinstance(options, list):
                keyed = [i for i, option in enumerate(options) if isinstance(option, dict) and option.get("correct") is True]
                if len(keyed) == 1:
                    data = {**data, "correct_index": keyed[0]}
            if "selected_option_id" in action_payload:
                matches = [i for i, option in enumerate(options) if isinstance(option, dict) and option.get("id") == action_payload["selected_option_id"]]
                if len(matches) != 1 or ("selected_index" in action_payload and action_payload["selected_index"] != matches[0]):
                    return InteractionResult(feedback="Choose one of the available options.", next_state=LessonState.FEEDBACK)
                value = matches[0]
            correct, feedback = _grade_step_answer(data, None if value is None else str(value))
            return InteractionResult(correct=correct, score=1.0 if correct is True else 0.0,
                feedback=feedback, next_state=LessonState.TRANSITIONING if correct is True else LessonState.FEEDBACK)
        if kind == "order_steps":
            order = action_payload.get("order")
            key = data.get("correct_order")
            if not isinstance(order, list) or not isinstance(key, list) or not key or not all(type(i) is int for i in order + key):
                return InteractionResult(feedback="A supported ordering submission is required.", next_state=LessonState.ACTING)
            correct = order == key
            return InteractionResult(correct=correct, score=float(correct), feedback="Correct ordering." if correct else "Reconsider the order.",
                next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK)
        if kind in {"code_lab", "sql_lab", "build", "code", "debug"}:
            return InteractionResult(feedback="This step requires a connected server grader. No result recorded.", next_state=LessonState.FEEDBACK)
        if kind in {"explain", "discover", "intuition", "teach", "demonstrate"} and action in {"continue", "advance", "acknowledge"}:
            return InteractionResult(max_score=0.0, feedback="Teaching step completed.", next_state=LessonState.TRANSITIONING)
        return InteractionResult(feedback="This activity or action is not supported.", next_state=LessonState.ERROR)

    async def get_hint(
        self, session_id: str, step_id: str, *, student_id: str
    ) -> Tuple[Optional[str], Optional[str]]:
        """Disclose only the next authored hint for the owner's current teaching step."""
        async with self._session_factory() as session:
            repo = LearningSessionRepository(session)
            db_session = await repo.get_by_id_for_update(UUID(session_id))
            if db_session is None:
                return None, "session_not_found"
            if str(db_session.user_id) != student_id:
                return None, "session_ownership_mismatch"
            if db_session.completed or not is_servable(db_session.lesson_id):
                return None, "hint_unavailable"
            index = db_session.current_step_index
            if step_id != f"{db_session.lesson_id}_step_{index}":
                return None, "invalid_step_id"
            lesson = _available_runtime_lesson(db_session.lesson_id)
            if lesson is None:
                return None, "lesson_not_found"
            if _runtime_version(lesson) != db_session.content_version:
                return None, "lesson_version_changed"
            steps = lesson.get("steps", []) if isinstance(lesson, dict) else lesson.steps
            if not 0 <= index < len(steps):
                return None, "step_not_found"
            step = steps[index]
            data = step if isinstance(step, dict) else step.model_dump()
            if data.get("step_type") not in {"explain", "discover", "manipulate", "practice", "teach", "demonstrate"}:
                return None, "hint_unavailable"
            hints = data.get("hints") or ([data["hint"]] if data.get("hint") else [])
            used = dict(db_session.hints_used or {})
            count = used.get(step_id, 0)
            if not isinstance(hints, list) or count >= len(hints):
                return None, "no_more_hints"
            hint = hints[count]
            if not isinstance(hint, str) or not hint.strip():
                return None, "hint_unavailable"
            used[step_id] = count + 1
            await repo.update(db_session.id, {"hints_used": used, "updated_at": datetime.now(timezone.utc)})
            await session.commit()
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
        simulation_states = dict(db_session.simulation_states or {})
        if step_id not in simulation_states:
            parameters = _step_value(step, "simulation_parameters", {}) or {}
            seed = uuid.uuid4().int & 0xFFFFFFFF
            try:
                simulation_states[step_id] = engine.initialize(parameters, seed)
            except (TypeError, ValueError, KeyError) as exc:
                if SIMULATION_ENGINE_ALIASES.get(engine_id, engine_id) == "relational_table_v1":
                    return InteractionResult(
                        correct=False,
                        score=0.0,
                        max_score=1.0,
                        feedback=f"Relational lab input is invalid: {exc}",
                        next_state=LessonState.FEEDBACK,
                    )
                return InteractionResult(feedback="The authored simulation is invalid.", next_state=LessonState.ERROR)
        db_session.simulation_states = simulation_states

        state = simulation_states[step_id]

        # ── Determine if this is a submission (scored) or exploration (teaching) ──
        is_submission = action in _SCORING_ACTIONS

        if is_submission:
            # Server-authoritative evaluation — never trust client results.
            # Private context is built exclusively from trusted step definition
            # and server-owned simulation state.
            try:
                private_context = self._build_private_context(engine, state, step, action_payload)
                result = engine.evaluate_submission(action_payload, private_context)
                if isinstance(engine, PercentageLaboratoryEngine) and result.correct is not None:
                    simulation_states[step_id] = engine.transition(state, "submit_answer", action_payload)
                    db_session.simulation_states = simulation_states
            except (TypeError, ValueError, KeyError):
                return InteractionResult(feedback="The submitted answer is invalid.", next_state=LessonState.FEEDBACK)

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

            try:
                new_state = engine.transition(state, action, action_payload)
            except (TypeError, ValueError, KeyError) as exc:
                if SIMULATION_ENGINE_ALIASES.get(engine_id, engine_id) == "relational_table_v1":
                    return InteractionResult(
                        correct=False,
                        score=0.0,
                        max_score=1.0,
                        feedback=f"Relational lab input is invalid: {exc}",
                        next_state=LessonState.FEEDBACK,
                    )
                return InteractionResult(feedback="The simulation action input is invalid.", next_state=LessonState.FEEDBACK)
            simulation_states[step_id] = new_state
            db_session.simulation_states = simulation_states

            # Return public view — no private data leaks to client
            public_view = engine.public_view(new_state)
            completed = bool(engine.completion_condition(new_state))
            return InteractionResult(
                correct=None,
                score=0.0,
                max_score=0.0,
                feedback="Simulation completed." if completed else "State updated.",
                next_state=LessonState.TRANSITIONING if completed else LessonState.ACTING,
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
        answer = _step_value(step, "answer")
        if answer:
            private_context["expected_answer"] = answer
        correct_index = _step_value(step, "correct_index")
        if correct_index is not None:
            private_context["correct_index"] = correct_index
        correct_order = _step_value(step, "correct_order")
        if correct_order:
            private_context["correct_order"] = correct_order
        expected_output = _step_value(step, "expected_output")
        if expected_output:
            private_context["expected_output"] = expected_output

        # Simulation-derived expected values
        engine_id = _step_value(step, "simulation_engine_id")
        engine_id = SIMULATION_ENGINE_ALIASES.get(engine_id, engine_id)
        if engine_id == "programming_state_v1":
            from app.services.program_machine import public_view, run
            frame = public_view(state)
            final = public_view(run(state))
            private_context["actual_variables"] = frame["variables"]
            private_context["expected_output"] = final["output"] if final["status"] == "halted" else None
        elif engine_id == "bfs_v1":
            from app.services.domain_laboratories import bfs_frames
            params = state["parameters"]
            private_context["expected_order"] = bfs_frames(params["graph"], params["start"])[-1]["visited"]
        elif engine_id == "round_robin_v1":
            from app.services.domain_laboratories import round_robin_frames
            params = state["parameters"]
            metrics = round_robin_frames(params["processes"], params["quantum"])["metrics"]
            private_context["expected_avg_waiting_time"] = sum(v["waiting"] for v in metrics.values()) / len(metrics)
        elif engine_id == "percentage_v1":
            private_context["scenario"] = state["scenario"]
        elif engine_id == "array_algorithm_v1":
            private_context["actual_array"] = state.get("array", [])
            private_context["array_result"] = state.get("result")
            private_context["found_index"] = state.get("found_index")
        elif engine_id == "probability_v1":
            private_context["expected_probability"] = state.get("theoretical_probability")
        elif engine_id == "mathematical_v1":
            private_context["expected_value"] = state.get("current_value", 0)
            private_context["tolerance"] = 0.01
        elif engine_id == "relational_table_v1":
            private_context["expected_result"] = state.get("current_result")
            private_context["query_executed"] = bool(state.get("query_executed", False))
        elif engine_id == "constraint_v1":
            # Expected assignment must come from trusted step definition only,
            # never from the client payload.
            expected = _step_value(step, "expected_assignment")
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
            "call_frames": "array[{function: string, params: object, locals: object, return_address: number?}]",
            "event": "object? (method_entry|method_return from deterministic runtime)",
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


# ── Package simulation engine adapters ──
# Register program_machine and domain_laboratories as SimulationEngine
# adapters so the runtime can serve them deterministically.


class ProgramMachineEngine(SimulationEngine):
    engine_id = "programming_state_v1"
    label = "Program State Machine"
    subject = "programming"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        from app.services.program_machine import initialize as pm_initialize
        program = parameters.get("program", []) if parameters else []
        variables = parameters.get("variables", {}) if parameters else {}
        return pm_initialize(program=program, variables=variables)

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        return self.public_view(state)["allowed_actions"]

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        from app.services.program_machine import transition as pm_transition
        return pm_transition(state, action)

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        from app.services.program_machine import public_view as pm_public_view
        return pm_public_view(state)

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return self.public_view(state)["status"] == "halted"

    def evaluate_submission(self, submission: Dict[str, Any], private_context: Dict[str, Any]) -> InteractionResult:
        if "predicted_output" in submission:
            expected = private_context.get("expected_output")
            actual = submission["predicted_output"]
        elif "predicted_variables" in submission:
            expected = private_context.get("actual_variables") or None
            actual = submission["predicted_variables"]
        else:
            return InteractionResult(feedback="Enter a prediction first.", next_state=LessonState.FEEDBACK)
        correct = (
            expected is not None
            and type(actual) is type(expected)
            and json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True)
        )
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback="Correct." if correct else "Compare your prediction with the program state.",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


class _FrameLaboratoryEngine(SimulationEngine):
    """Persist trusted inputs and the cursor for bounded replayable labs."""

    kind: str

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        from app.services.domain_laboratories import laboratory_view
        from copy import deepcopy
        params = deepcopy(parameters or {})
        return {"parameters": params, **laboratory_view(self.kind, params, 0)}

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        return state["allowed_actions"]

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        from app.services.domain_laboratories import laboratory_action
        params = state["parameters"]
        return {"parameters": params, **laboratory_action(self.kind, params, state["cursor"], action)}

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        from copy import deepcopy
        return deepcopy({k: v for k, v in state.items() if k != "parameters"})

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return state["cursor"] == state["total"] - 1


class BFSLaboratoryEngine(_FrameLaboratoryEngine):
    engine_id = "bfs_v1"
    label = "BFS Graph Traversal"
    subject = "dsa"
    kind = "bfs"

    def evaluate_submission(self, submission: Dict[str, Any], private_context: Dict[str, Any]) -> InteractionResult:
        expected_order = private_context.get("expected_order")
        actual_order = submission.get("visit_order")
        correct = isinstance(expected_order, list) and isinstance(actual_order, list) and actual_order == expected_order
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback="Correct traversal." if correct else "Reconsider queue order and when each node is discovered.",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


class RoundRobinLaboratoryEngine(_FrameLaboratoryEngine):
    engine_id = "round_robin_v1"
    label = "Round Robin CPU Scheduling"
    subject = "os"
    kind = "round_robin"

    def evaluate_submission(self, submission: Dict[str, Any], private_context: Dict[str, Any]) -> InteractionResult:
        from math import isfinite
        expected_avg = private_context.get("expected_avg_waiting_time")
        actual_avg = submission.get("avg_waiting_time")
        correct = (
            type(actual_avg) in (int, float)
            and isfinite(actual_avg)
            and expected_avg is not None
            and abs(actual_avg - expected_avg) < 0.01
        )
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback="Correct." if correct else "Check completion, arrival and burst times for each process.",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


class JoinLaboratoryEngine(SimulationEngine):
    """Server-backed relational lab used by the existing SQL table widget.

    The curriculum contract calls this engine ``relational_table_v1``. Keep the
    implementation on the existing join laboratory primitives rather than
    introducing a second SQL simulation path.
    """

    engine_id = "relational_table_v1"
    label = "Relational Join"
    subject = "sql"

    _DEFAULT_TABLES = {
        "students": [
            {"id": 1, "name": "Arun", "dept_id": 1},
            {"id": 2, "name": "Priya", "dept_id": 2},
            {"id": 3, "name": "Ravi", "dept_id": 3},
        ],
        "departments": [
            {"id": 1, "name": "CSE"},
            {"id": 2, "name": "ECE"},
        ],
    }

    @staticmethod
    def _normalize_row_table(table_name: str, raw_rows: Any) -> Tuple[List[Dict[str, Any]], List[str]]:
        """Normalize the two supported table encodings without guessing data."""
        if not isinstance(raw_rows, list) or len(raw_rows) > 16:
            raise ValueError(f"table '{table_name}' must contain at most 16 rows")

        rows: List[Dict[str, Any]] = []
        columns: List[str] = []
        for raw_row in raw_rows:
            if not isinstance(raw_row, dict):
                raise ValueError(f"table '{table_name}' rows must be objects")
            row = dict(raw_row)
            row_columns = list(row)
            if any(not isinstance(column, str) or not column.strip() for column in row_columns):
                raise ValueError(f"table '{table_name}' column names must be non-empty strings")
            if not columns:
                columns = row_columns
            elif row_columns != columns:
                raise ValueError(f"table '{table_name}' rows must use the same columns")
            rows.append(row)
        return rows, columns

    @classmethod
    def _normalize_tables(cls, raw_tables: Any) -> Tuple[Dict[str, List[Dict[str, Any]]], Dict[str, List[str]]]:
        """Accept canonical row maps and the existing list-of-table legacy shape."""
        if isinstance(raw_tables, dict):
            if not raw_tables:
                raise ValueError("relational lab requires at least one table")
            tables: Dict[str, List[Dict[str, Any]]] = {}
            columns: Dict[str, List[str]] = {}
            for name, raw_rows in raw_tables.items():
                if not isinstance(name, str) or not name.strip() or name in tables:
                    raise ValueError("table names must be unique, non-empty strings")
                tables[name], columns[name] = cls._normalize_row_table(name, raw_rows)
            return tables, columns

        if isinstance(raw_tables, list):
            if not raw_tables:
                raise ValueError("relational lab requires at least one table")
            tables = {}
            columns = {}
            for descriptor in raw_tables:
                if not isinstance(descriptor, dict):
                    raise ValueError("table descriptors must be objects")
                name = descriptor.get("name")
                declared_columns = descriptor.get("columns")
                raw_rows = descriptor.get("rows")
                if not isinstance(name, str) or not name.strip() or name in tables:
                    raise ValueError("table names must be unique, non-empty strings")
                if not isinstance(declared_columns, list) or any(
                    not isinstance(column, str) or not column.strip() for column in declared_columns
                ) or len(set(declared_columns)) != len(declared_columns):
                    raise ValueError(f"table '{name}' needs unique column names")
                if not isinstance(raw_rows, list) or len(raw_rows) > 16:
                    raise ValueError(f"table '{name}' must contain at most 16 rows")
                normalized_rows: List[Dict[str, Any]] = []
                for raw_row in raw_rows:
                    if isinstance(raw_row, dict):
                        if list(raw_row) != declared_columns:
                            raise ValueError(f"table '{name}' row columns do not match its schema")
                        normalized_rows.append(dict(raw_row))
                    elif isinstance(raw_row, list) and len(raw_row) == len(declared_columns):
                        normalized_rows.append(dict(zip(declared_columns, raw_row)))
                    else:
                        raise ValueError(f"table '{name}' rows must match its schema")
                tables[name] = normalized_rows
                columns[name] = list(declared_columns)
            return tables, columns

        raise ValueError("tables must be an object or a list of table descriptors")

    @classmethod
    def _normalize_parameters(cls, parameters: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        if parameters is None:
            parameters = {}
        if not isinstance(parameters, dict):
            raise ValueError("relational lab parameters must be an object")

        # The intake package used {left, right}; canonical content uses tables.
        if "tables" in parameters:
            raw_tables = parameters["tables"]
        elif "left" in parameters or "right" in parameters:
            if "left" not in parameters or "right" not in parameters:
                raise ValueError("legacy join parameters require both left and right tables")
            raw_tables = {"left": parameters["left"], "right": parameters["right"]}
        else:
            raw_tables = cls._DEFAULT_TABLES
        tables, columns = cls._normalize_tables(raw_tables)

        left_name = parameters.get("left_table")
        if left_name is None:
            left_name = "left" if "left" in tables and "right" in tables else next(iter(tables))
        if not isinstance(left_name, str) or left_name not in tables:
            raise ValueError("left_table must identify an available table")

        right_name = parameters.get("right_table")
        if right_name is None:
            remaining = [name for name in tables if name != left_name]
            right_name = remaining[0] if remaining else None
        if right_name is not None and (not isinstance(right_name, str) or right_name not in tables):
            raise ValueError("right_table must identify an available table")

        if "left_key" in parameters:
            left_key = parameters["left_key"]
        elif "on_column" in parameters:
            left_key = parameters["on_column"]
        else:
            left_key = "dept_id"
        right_key = parameters["right_key"] if "right_key" in parameters else "id"
        if not isinstance(left_key, str) or not left_key.strip() or not isinstance(right_key, str) or not right_key.strip():
            raise ValueError("join keys must be non-empty strings")

        raw_join_kind = parameters.get("join_kind")
        if raw_join_kind is None:
            raw_join_kind = "left" if parameters.get("operation") in {"left", "left_join"} else "inner"
        if raw_join_kind not in {"inner", "left"}:
            raise ValueError("join_kind must be 'inner' or 'left'")

        return {
            "tables": tables,
            "table_columns": columns,
            "left_table": left_name,
            "right_table": right_name,
            "left_key": left_key,
            "right_key": right_key,
            "join_kind": raw_join_kind,
        }

    @staticmethod
    def _validate_column(state: Dict[str, Any], table_name: str, column: str) -> None:
        if not isinstance(column, str) or not column.strip():
            raise ValueError("column must be a non-empty string")
        if table_name not in state["tables"]:
            raise ValueError(f"unknown table '{table_name}'")
        columns = state.get("table_columns", {}).get(table_name, [])
        if column not in columns:
            raise ValueError(f"unknown column '{table_name}.{column}'")

    @staticmethod
    def _result_rows(state: Dict[str, Any], pairs: List[List[Optional[int]]]) -> List[Dict[str, Any]]:
        left_name = state["left_table"]
        right_name = state["right_table"]
        left = state["tables"][left_name]
        right = state["tables"][right_name]
        right_columns = state.get("table_columns", {}).get(right_name, [])
        rows: List[Dict[str, Any]] = []
        for left_index, right_index in pairs:
            row = {
                f"{left_name}.{column}": value
                for column, value in left[left_index].items()
            }
            if right_index is None:
                row.update({
                    f"{right_name}.{column}": None
                    for column in right_columns
                })
            else:
                row.update({
                    f"{right_name}.{column}": value
                    for column, value in right[right_index].items()
                })
            rows.append(row)
        return rows

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        from copy import deepcopy
        from app.services.domain_laboratories import join_frames

        params = self._normalize_parameters(deepcopy(parameters))
        normalized_tables = params["tables"]
        left_name = params["left_table"]
        right_name = params["right_table"]
        left_key = params["left_key"]
        right_key = params["right_key"]
        join_kind = params["join_kind"]
        available_pairs: List[List[Optional[int]]] = []
        frame_count = 0
        if right_name is not None:
            joined = join_frames(
                normalized_tables[left_name],
                normalized_tables[right_name],
                left_key,
                right_key,
                kind=join_kind,
            )
            available_pairs = joined["pairs"]
            frame_count = len(joined["frames"])
        return {
            "tables": normalized_tables,
            "table_columns": params["table_columns"],
            "left_table": left_name,
            "right_table": right_name,
            "left_key": left_key,
            "right_key": right_key,
            "join_kind": join_kind,
            "current_pairs": [],
            "current_result": [],
            "operation_history": [],
            "query_executed": False,
            "available_pairs": available_pairs,
            "frame_count": frame_count,
            "seed": seed,
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        actions = ["filter", "aggregate", "inspect_table", "reset"]
        if state.get("right_table") is not None:
            actions.insert(0, "join")
        return actions

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        from copy import deepcopy
        from collections import Counter
        from app.services.domain_laboratories import join_frames

        if not isinstance(action_payload, dict):
            raise ValueError("relational action payload must be an object")
        new_state = deepcopy(state)
        tables = new_state["tables"]
        left_name = new_state["left_table"]
        right_name = new_state["right_table"]
        left = tables[left_name]

        if action == "join":
            if right_name is None:
                raise ValueError("join requires two tables")
            right = tables[right_name]
            requested_kind = action_payload.get("join_type")
            if requested_kind is not None and requested_kind not in {"inner", "left"}:
                raise ValueError("join_type must be 'inner' or 'left'")
            kind = requested_kind or new_state["join_kind"]
            joined = join_frames(
                left,
                right,
                new_state["left_key"],
                new_state["right_key"],
                kind=kind,
            )
            new_state["current_pairs"] = joined["pairs"]
            new_state["current_result"] = self._result_rows(new_state, joined["pairs"])
            new_state["join_kind"] = kind
            detail = f"{kind.upper()} JOIN {left_name} with {right_name}"
        elif action == "filter":
            table_name = action_payload["table"] if "table" in action_payload else left_name
            condition = action_payload.get("condition")
            if not isinstance(table_name, str) or table_name not in tables:
                raise ValueError("filter table is not available")
            rows = tables[table_name]
            if not isinstance(condition, dict):
                raise ValueError("filter condition must be an object")
            for column in condition:
                self._validate_column(new_state, table_name, column)
            filtered = [
                dict(row) for row in rows
                if all(
                    value is not None
                    and row.get(column) is not None
                    and type(row.get(column)) is type(value)
                    and row.get(column) == value
                    for column, value in condition.items()
                )
            ]
            new_state["current_pairs"] = []
            new_state["current_result"] = filtered
            detail = f"FILTER {table_name} WHERE {condition}"
        elif action == "aggregate":
            table_name = action_payload["table"] if "table" in action_payload else left_name
            if not isinstance(table_name, str) or table_name not in tables:
                raise ValueError("aggregate table is not available")
            group_column = action_payload["agg_column"] if "agg_column" in action_payload else new_state["left_key"]
            self._validate_column(new_state, table_name, group_column)
            groups = Counter(row.get(group_column) for row in tables[table_name])
            new_state["current_pairs"] = []
            new_state["current_result"] = [
                {group_column: key, "count": count}
                for key, count in groups.items()
            ]
            detail = f"COUNT {table_name} GROUP BY {group_column}"
        elif action == "inspect_table":
            table_name = action_payload["table"] if "table" in action_payload else left_name
            if not isinstance(table_name, str) or table_name not in tables:
                raise ValueError("inspect table is not available")
            new_state["current_pairs"] = []
            new_state["current_result"] = [dict(row) for row in tables[table_name]]
            detail = f"INSPECT {table_name}"
        elif action == "reset":
            new_state["current_pairs"] = []
            new_state["current_result"] = []
            new_state["operation_history"] = []
            new_state["query_executed"] = False
            return new_state
        else:
            raise ValueError(f"unsupported relational action: {action}")

        history = list(new_state.get("operation_history") or [])
        history.append({"action": action, "detail": detail})
        new_state["operation_history"] = history[-20:]
        new_state["query_executed"] = True
        return new_state

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        view = {
            "tables": state.get("tables", {}),
            "current_result": state.get("current_result", []),
            "result": state.get("current_result", []),
            "operation_history": state.get("operation_history", []),
            "query_executed": bool(state.get("query_executed", False)),
            "allowed_actions": self.allowed_actions(state),
            "left_table": state.get("left_table"),
            "right_table": state.get("right_table"),
        }
        # Preserve the old join_v1 view shape for the intake adapter while the
        # canonical client consumes the namespaced table map above.
        if state.get("left_table") in state.get("tables", {}):
            view["left"] = state["tables"][state["left_table"]]
        if state.get("right_table") in state.get("tables", {}):
            view["right"] = state["tables"][state["right_table"]]
        return view

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return bool(state.get("query_executed", False))

    def evaluate_submission(self, submission: Dict[str, Any], private_context: Dict[str, Any]) -> InteractionResult:
        if not isinstance(submission, dict):
            return InteractionResult(
                correct=False,
                score=0.0,
                max_score=1.0,
                feedback="Submit the result rows as an array.",
                next_state=LessonState.FEEDBACK,
            )
        if not private_context.get("query_executed", True):
            return InteractionResult(
                correct=False,
                score=0.0,
                max_score=1.0,
                feedback="Run a relational operation before submitting its result.",
                next_state=LessonState.FEEDBACK,
            )
        expected_rows = private_context.get("expected_result") or []
        actual_rows = submission.get("rows", submission.get("submitted_result"))
        if not isinstance(actual_rows, list):
            return InteractionResult(
                correct=False,
                score=0.0,
                max_score=1.0,
                feedback="Submit the result rows as an array.",
                next_state=LessonState.FEEDBACK,
            )
        correct = actual_rows == expected_rows
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback="Correct result." if correct else "The result rows do not match the server-evaluated join.",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


class PercentageLaboratoryEngine(SimulationEngine):
    engine_id = "percentage_v1"
    label = "Percentage Change Discovery"
    subject = "aptitude"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        from app.services.percentage_engine import scenario, variant, trace, scene
        params = parameters or {}
        seed_val = seed if seed else 42
        if params.get("base") is not None and params.get("up") is not None and params.get("down") is not None:
            s = scenario(params["base"], params["up"], params["down"])
        else:
            s = variant(seed_val)
        state = trace(s)
        return {
            "scenario": s,
            "trace": [str(v) for v in state],
            "step": 0,
            "answer": None,
            "diagnosis": None,
            "hint_level": 0,
            "variant_seed": seed_val,
            "scene": scene(s, 0),
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        step = int(state.get("step", 0))
        diagnosis = state.get("diagnosis")
        actions = ["submit_answer", "predict", "next_step", "back_step", "reset", "hint", "variant"]
        if step >= 2:
            actions.append("probe")
        if diagnosis:
            actions.append("retest")
        return actions

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        from app.services.percentage_engine import scenario, trace as pe_trace, scene, diagnose, probe, evaluate_probe, hint, variant
        import copy
        new_state = copy.deepcopy(state)
        step = int(new_state.get("step", 0))
        s = new_state.get("scenario") or scenario(1000, 20, 20)

        if action == "next_step":
            new_state["step"] = min(2, step + 1)
            new_state["scene"] = scene(s, new_state["step"])
        elif action == "back_step":
            new_state["step"] = max(0, step - 1)
            new_state["scene"] = scene(s, new_state["step"])
        elif action == "reset":
            new_state["step"] = 0
            new_state["answer"] = None
            new_state["diagnosis"] = None
            new_state["hint_level"] = 0
            for key in ("hint_message", "probe_finding", "retest_passed"):
                new_state.pop(key, None)
            new_state["scene"] = scene(s, 0)
        elif action == "variant":
            seed_val = int(new_state.get("variant_seed", 42)) + 1
            vs = variant(seed_val)
            new_state["scenario"] = vs
            new_state["trace"] = [str(v) for v in pe_trace(vs)]
            new_state["step"] = 0
            new_state["answer"] = None
            new_state["diagnosis"] = None
            new_state["hint_level"] = 0
            for key in ("hint_message", "probe_finding", "retest_passed"):
                new_state.pop(key, None)
            new_state["variant_seed"] = seed_val
            new_state["scene"] = scene(vs, 0)
        elif action == "hint":
            level = int(new_state.get("hint_level", 0)) + 1
            new_state["hint_level"] = min(3, level)
            new_state["hint_message"] = hint(s, new_state["hint_level"], new_state.get("answer"))
        elif action == "submit_answer":
            answer = action_payload.get("answer")
            if answer is not None:
                new_state["answer"] = str(answer)
                new_state["diagnosis"] = diagnose(s, str(answer))
                new_state["hint_level"] = 0
                for key in ("hint_message", "probe_finding", "retest_passed"):
                    new_state.pop(key, None)
        elif action == "predict":
            answer = action_payload.get("answer")
            if answer is not None:
                new_state["answer"] = str(answer)
                new_state["diagnosis"] = diagnose(s, str(answer))
                new_state["hint_level"] = 0
                for key in ("hint_message", "probe_finding", "retest_passed"):
                    new_state.pop(key, None)
        elif action == "probe":
            probe_answer = action_payload.get("probe_answer")
            if probe_answer is not None:
                d = diagnose(s, str(new_state.get("answer", "")))
                new_state["probe_finding"] = evaluate_probe(s, str(probe_answer), d.get("candidates", []))
        elif action == "retest":
            answer = action_payload.get("answer")
            if answer is not None:
                d = diagnose(s, str(answer))
                if d.get("correct"):
                    new_state["diagnosis"] = d
                    new_state["retest_passed"] = True
        return new_state

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        scene_data = state.get("scene") or {"nodes": [], "edges": []}
        trace_vals = state.get("trace") or []
        step = int(state.get("step", 0))
        return {
            "nodes": scene_data.get("nodes", []),
            "edges": scene_data.get("edges", []),
            "step": step,
            "max_step": 2,
            "amounts": trace_vals[: step + 1] if trace_vals else [],
            "answer": state.get("answer"),
            "diagnosis": state.get("diagnosis"),
            "hint_level": state.get("hint_level", 0),
            "hint_message": state.get("hint_message"),
            "probe_finding": state.get("probe_finding"),
            "retest_passed": state.get("retest_passed", False),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        diagnosis = state.get("diagnosis")
        return bool(diagnosis and diagnosis.get("correct"))

    def evaluate_submission(self, submission: Dict[str, Any], private_context: Dict[str, Any]) -> InteractionResult:
        from app.services.percentage_engine import diagnose
        answer = submission.get("answer")
        s = private_context.get("scenario")
        if answer is None or s is None:
            return InteractionResult(
                correct=None, score=0.0, max_score=1.0,
                feedback="Enter a prediction first.",
                next_state=LessonState.FEEDBACK,
            )
        d = diagnose(s, str(answer))
        if d.get("correct"):
            return InteractionResult(
                correct=True, score=1.0, max_score=1.0,
                feedback="Correct prediction.",
                next_state=LessonState.TRANSITIONING,
                misconception_id=None,
            )
        candidates = d.get("candidates", [])
        # Build targeted feedback from candidate misconceptions
        if "original_base" in candidates:
            feedback = f"You may be using the original ₹{s['base']} twice. Which amount exists immediately before the second change?"
        elif "ignore_second" in candidates:
            feedback = "Your result matches the first change. What operation remains?"
        elif "reverse_sign" in candidates:
            feedback = "Check whether the second change increases or decreases the current amount."
        else:
            feedback = "Not quite. Track the amount after each operation."
        return InteractionResult(
            correct=False, score=0.0, max_score=1.0,
            feedback=feedback,
            next_state=LessonState.FEEDBACK,
            misconception_id=",".join(candidates) if candidates else "unclassified",
        )


class ArrayAlgorithmEngine(SimulationEngine):
    """Deterministic, evidence-backed frames for common array patterns.

    This is a conceptual laboratory, not a trace of arbitrary student code.
    The authored parameters are the source of truth and every frame is derived
    from them so the client can render pointers, ranges and window sums without
    inventing execution evidence.
    """

    engine_id = "array_algorithm_v1"
    label = "Array Algorithms"
    subject = "dsa"

    @staticmethod
    def _index(value: Any, length: int, name: str) -> int:
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value < length:
            raise ValueError(f"{name} must be an index within the array")
        return value

    @staticmethod
    def _boundary(value: Any, length: int, name: str) -> int:
        lower = -1 if name == "hi" else 0
        upper = length if name == "lo" else length - 1
        if isinstance(value, bool) or not isinstance(value, int) or not lower <= value <= upper:
            raise ValueError(f"{name} must be a valid binary-search boundary")
        return value

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        from copy import deepcopy

        params = deepcopy(parameters or {})
        raw_array = params.get("array", [])
        if not isinstance(raw_array, list) or not raw_array or len(raw_array) > 128:
            raise ValueError("array must contain between 1 and 128 values")
        algorithm = params.get("algorithm") or params.get("mode") or "traverse"
        if algorithm not in {"binary_search", "traverse"}:
            raise ValueError("array algorithm must be binary_search or traverse")
        if algorithm == "binary_search":
            try:
                if any(raw_array[index] > raw_array[index + 1] for index in range(len(raw_array) - 1)):
                    raise ValueError("binary_search requires a sorted array")
            except TypeError as exc:
                raise ValueError("binary_search requires comparable sorted values") from exc

        raw_pointers = params.get("pointers") or {}
        if not isinstance(raw_pointers, dict):
            raise ValueError("pointers must be an object")
        pointers = {
            key: (self._boundary(value, len(raw_array), key) if algorithm == "binary_search" and key in {"lo", "hi"}
                  else self._index(value, len(raw_array), key))
            for key, value in raw_pointers.items()
        }
        window_size = params.get("window_size", 3)
        if isinstance(window_size, bool) or not isinstance(window_size, int) or not 1 <= window_size <= len(raw_array):
            window_size = min(3, len(raw_array))

        if algorithm == "binary_search":
            pointers.setdefault("lo", 0)
            pointers.setdefault("hi", len(raw_array) - 1)
            if pointers["lo"] <= pointers["hi"]:
                pointers.setdefault("mid", (pointers["lo"] + pointers["hi"]) // 2)
            else:
                pointers["mid"] = 0

        return {
            "parameters": params,
            "array": raw_array,
            "algorithm": algorithm,
            "target": params.get("target"),
            "pointers": pointers,
            "window_size": window_size,
            "window_start": 0,
            "step": 0,
            "history": [],
            "result": None,
            "current_sum": None,
            "current_value": None,
            "comparison": None,
            "found_index": None,
            "status": "ready",
            "seed": seed,
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        if state.get("algorithm") == "binary_search":
            return ["set_lo", "set_hi", "set_mid", "compare", "reset"]
        return ["move_pointer", "compare", "advance", "inspect", "reset"]

    @staticmethod
    def _record(state: Dict[str, Any], action: str, detail: Dict[str, Any]) -> None:
        history = list(state.get("history") or [])
        history.append({"step": state.get("step", 0), "action": action, **detail})
        state["history"] = history[-64:]
        state["step"] = int(state.get("step", 0)) + 1

    def _binary_compare(self, state: Dict[str, Any]) -> None:
        array = state["array"]
        pointers = state["pointers"]
        lo, hi = pointers["lo"], pointers["hi"]
        if lo > hi:
            state["status"] = "exhausted"
            state["comparison"] = "exhausted"
            return
        mid = pointers.get("mid")
        if not isinstance(mid, int) or not lo <= mid <= hi:
            mid = (lo + hi) // 2
            pointers["mid"] = mid
        value = array[mid]
        target = state.get("target")
        state["current_value"] = value
        if target is None:
            state["comparison"] = "inspected"
            state["status"] = "compared"
            return
        if value == target:
            state["found_index"] = mid
            state["comparison"] = "equal"
            state["status"] = "found"
            return
        if value < target:
            pointers["lo"] = mid + 1
            state["comparison"] = "too_small"
        else:
            pointers["hi"] = mid - 1
            state["comparison"] = "too_large"
        if pointers["lo"] <= pointers["hi"]:
            pointers["mid"] = (pointers["lo"] + pointers["hi"]) // 2
            state["status"] = "searching"
        else:
            state["status"] = "exhausted"

    def _traverse_advance(self, state: Dict[str, Any]) -> None:
        array = state["array"]
        pointers = state["pointers"]
        if "left" in pointers and "right" in pointers:
            left, right = pointers["left"], pointers["right"]
            if left >= right:
                state["status"] = "complete"
                return
            current_sum = array[left] + array[right]
            state["current_sum"] = current_sum
            target = state.get("target")
            if target is not None and current_sum == target:
                state["status"] = "found"
                state["result"] = [left, right]
            elif target is not None and current_sum < target:
                pointers["left"] = left + 1
                state["status"] = "searching"
            elif target is not None:
                pointers["right"] = right - 1
                state["status"] = "searching"
            else:
                pointers["left"] = left + 1
                state["status"] = "compared"
            return

        start = int(state.get("window_start", 0))
        size = int(state.get("window_size", min(3, len(array))))
        window = array[start : start + size]
        state["current_sum"] = sum(window) if all(isinstance(item, (int, float)) for item in window) else None
        state["result"] = window
        pointers["window_start"] = start
        pointers["window_end"] = start + size - 1
        if start + size >= len(array):
            state["status"] = "complete"
        else:
            state["window_start"] = start + 1
            state["status"] = "traversing"

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        from copy import deepcopy

        new_state = deepcopy(state)
        payload = action_payload if isinstance(action_payload, dict) else {}
        if action == "reset":
            return self.initialize(new_state.get("parameters", {}), int(new_state.get("seed", 0)))
        if action == "inspect":
            new_state["status"] = "inspected"
            self._record(new_state, action, {"status": new_state["status"]})
            return new_state
        if new_state.get("algorithm") == "binary_search":
            if action in {"set_lo", "set_hi", "set_mid"}:
                key = action[4:]
                index = payload.get("index", payload.get("value"))
                new_state["pointers"][key] = (
                    self._boundary(index, len(new_state["array"]), key)
                    if key in {"lo", "hi"}
                    else self._index(index, len(new_state["array"]), key)
                )
                new_state["status"] = "range_selected"
                self._record(new_state, action, {"pointer": key, "index": index})
                return new_state
            if action in {"compare", "advance"}:
                self._binary_compare(new_state)
                self._record(new_state, action, {"comparison": new_state.get("comparison")})
                return new_state
            raise ValueError(f"unsupported array action: {action}")

        if action == "move_pointer":
            pointer = payload.get("pointer", payload.get("name", "left"))
            if pointer not in {"left", "right", "window_start"}:
                raise ValueError("pointer must be left, right or window_start")
            current = int(new_state["pointers"].get(pointer, new_state.get("window_start", 0)))
            if "index" in payload:
                next_index = payload["index"]
            else:
                delta = payload.get("delta", 1)
                if isinstance(delta, bool) or not isinstance(delta, int):
                    raise ValueError("delta must be an integer")
                next_index = current + delta
            new_state["pointers"][pointer] = self._index(next_index, len(new_state["array"]), pointer)
            if pointer == "window_start":
                new_state["window_start"] = next_index
            new_state["status"] = "pointer_moved"
            self._record(new_state, action, {"pointer": pointer, "index": next_index})
            return new_state
        if action in {"compare", "advance"}:
            self._traverse_advance(new_state)
            self._record(new_state, action, {"status": new_state.get("status")})
            return new_state
        raise ValueError(f"unsupported array action: {action}")

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        from copy import deepcopy

        return {
            "array": deepcopy(state.get("array", [])),
            "algorithm": state.get("algorithm"),
            "pointers": deepcopy(state.get("pointers", {})),
            "step": state.get("step", 0),
            "history": deepcopy(state.get("history", [])),
            "current_value": state.get("current_value"),
            "current_sum": state.get("current_sum"),
            "result": deepcopy(state.get("result")),
            "found_index": state.get("found_index"),
            "comparison": state.get("comparison"),
            "status": state.get("status"),
            "allowed_actions": self.allowed_actions(state),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return state.get("status") in {"found", "complete", "exhausted"}

    def evaluate_submission(self, submission: Dict[str, Any], private_context: Dict[str, Any]) -> InteractionResult:
        actual = submission.get("array", submission.get("result")) if isinstance(submission, dict) else None
        expected = private_context.get("array_result", private_context.get("actual_array"))
        if actual is None or expected is None:
            return InteractionResult(feedback="Submit the observed array state first.", next_state=LessonState.FEEDBACK)
        correct = actual == expected
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback="Correct array state." if correct else "Compare the pointer movement with the current array frame.",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


class ProbabilityLaboratoryEngine(SimulationEngine):
    """Finite-population probability lab with deterministic sample frames."""

    engine_id = "probability_v1"
    label = "Finite Population Probability"
    subject = "aptitude"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        from copy import deepcopy
        import random

        params = deepcopy(parameters or {})
        population = params.get("population", [])
        if not isinstance(population, list) or not population or len(population) > 64:
            raise ValueError("population must contain between 1 and 64 outcomes")
        replacement = bool(params.get("replacement", False))
        draws = params.get("draws", 1)
        if isinstance(draws, bool) or not isinstance(draws, int) or not 1 <= draws <= len(population):
            raise ValueError("draws must be a positive integer within the population size")
        target = params.get("target")
        if target is None:
            target = population[0]
        rng = random.Random(seed)
        if replacement:
            draw_order = [rng.randrange(len(population)) for _ in range(max(draws, 1))]
        else:
            draw_order = rng.sample(range(len(population)), len(population))
        return {
            "parameters": params,
            "population": population,
            "remaining": list(population),
            "remaining_indices": list(range(len(population))),
            "draw_order": draw_order,
            "replacement": replacement,
            "draws": draws,
            "target": target,
            "drawn": [],
            "draw_cursor": 0,
            "theoretical_probability": None,
            "experimental_probability": None,
            "history": [],
            "status": "ready",
            "seed": seed,
        }

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        actions = ["draw", "compute_theoretical", "inspect", "reset"]
        return actions

    def _theoretical(self, state: Dict[str, Any]) -> float:
        total = len(state["population"])
        favourable = state["population"].count(state["target"])
        draws = int(state["draws"])
        if state["replacement"]:
            return (favourable / total) ** draws
        probability = 1.0
        remaining_favourable, remaining_total = favourable, total
        for _ in range(draws):
            probability *= remaining_favourable / remaining_total
            remaining_favourable -= 1
            remaining_total -= 1
            if remaining_favourable < 0:
                return 0.0
        return probability

    def _record(self, state: Dict[str, Any], action: str, detail: Dict[str, Any]) -> None:
        history = list(state.get("history") or [])
        history.append({"action": action, **detail})
        state["history"] = history[-64:]

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        from copy import deepcopy

        new_state = deepcopy(state)
        if action == "reset":
            return self.initialize(new_state.get("parameters", {}), int(new_state.get("seed", 0)))
        if action == "inspect":
            new_state["status"] = "inspected"
            self._record(new_state, action, {"remaining": len(new_state["remaining"])})
            return new_state
        if action == "compute_theoretical":
            new_state["theoretical_probability"] = self._theoretical(new_state)
            new_state["status"] = "computed"
            self._record(new_state, action, {"probability": new_state["theoretical_probability"]})
            return new_state
        if action == "draw":
            if not new_state["replacement"] and not new_state["remaining_indices"]:
                new_state["status"] = "complete"
                return new_state
            if new_state["replacement"] and not new_state["draw_order"]:
                new_state["status"] = "complete"
                return new_state
            cursor = int(new_state["draw_cursor"])
            if new_state["replacement"]:
                index = new_state["draw_order"][cursor % len(new_state["draw_order"])]
            else:
                index = new_state["draw_order"][cursor]
            chosen = new_state["population"][index]
            if not new_state["replacement"]:
                new_state["remaining_indices"].remove(index)
                new_state["remaining"] = [
                    new_state["population"][remaining_index]
                    for remaining_index in new_state["remaining_indices"]
                ]
            if not new_state["replacement"] and not new_state["remaining"]:
                new_state["remaining"] = []
            if not new_state["replacement"] and cursor >= len(new_state["draw_order"]):
                if not new_state["replacement"]:
                    new_state["status"] = "complete"
                    return new_state
            new_state["drawn"].append(chosen)
            new_state["draw_cursor"] += 1
            matches = sum(item == new_state["target"] for item in new_state["drawn"])
            new_state["experimental_probability"] = matches / len(new_state["drawn"])
            new_state["status"] = "drawn" if len(new_state["drawn"]) < new_state["draws"] else "complete"
            self._record(new_state, action, {"outcome": chosen, "draw_index": new_state["draw_cursor"]})
            return new_state
        raise ValueError(f"unsupported probability action: {action}")

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        from copy import deepcopy

        return {
            "population": deepcopy(state.get("population", [])),
            "remaining_count": len(state.get("remaining", [])),
            "drawn": deepcopy(state.get("drawn", [])),
            "draws": state.get("draws", 1),
            "replacement": bool(state.get("replacement", False)),
            "target": state.get("target"),
            "favourable_count": state.get("population", []).count(state.get("target")),
            "theoretical_probability": state.get("theoretical_probability"),
            "experimental_probability": state.get("experimental_probability"),
            "history": deepcopy(state.get("history", [])),
            "status": state.get("status"),
            "allowed_actions": self.allowed_actions(state),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return state.get("theoretical_probability") is not None or len(state.get("drawn", [])) >= int(state.get("draws", 1))

    def evaluate_submission(self, submission: Dict[str, Any], private_context: Dict[str, Any]) -> InteractionResult:
        actual = submission.get("probability", submission.get("answer")) if isinstance(submission, dict) else None
        expected = private_context.get("expected_probability")
        try:
            correct = expected is not None and abs(float(actual) - float(expected)) < 1e-9
        except (TypeError, ValueError):
            correct = False
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback="Correct probability." if correct else "Count favourable outcomes over the current sample space.",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


# Register package engines
register_simulation_engine(ProgramMachineEngine())
register_simulation_engine(BFSLaboratoryEngine())
register_simulation_engine(RoundRobinLaboratoryEngine())
register_simulation_engine(JoinLaboratoryEngine())
register_simulation_engine(PercentageLaboratoryEngine())
register_simulation_engine(ArrayAlgorithmEngine())
register_simulation_engine(ProbabilityLaboratoryEngine())
