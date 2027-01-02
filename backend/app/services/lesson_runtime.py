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
from copy import deepcopy
from pathlib import Path
from functools import lru_cache
from sqlalchemy import select
from app.models.identity import User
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
from app.content.curriculum.prism_preview import PREFIX as PRISM_PREFIX, resolve_preview, check_action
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
    current_step_index: Optional[int] = None
    revision: Optional[int] = None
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


def register_simulation_engine(engine: SimulationEngine) -> None:
    SIMULATION_ENGINES[engine.engine_id] = engine


def get_simulation_engine(engine_id: str) -> Optional[SimulationEngine]:
    return SIMULATION_ENGINES.get(engine_id)

def _step_engine(data, saved_state=None):
    engine_id = data.get("simulation_engine_id")
    if engine_id == "programming_state_v1":
        program = (data.get("simulation_parameters") or {}).get("program") or []
        if (saved_state is not None and "cursor" in saved_state or
                any(isinstance(instruction, dict) and instruction.get("op") in {"branch", "halt"} for instruction in program)):
            return get_simulation_engine("program_machine_v1")
    return get_simulation_engine(engine_id)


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



@lru_cache(maxsize=1)
def _runtime_packages():
    from app.content.lesson_package import LessonPackage, validate_lesson_package
    packages = {}
    directory = Path(__file__).resolve().parents[1] / "content" / "lesson_packages"
    for path in sorted(directory.glob("*.json")):
        try:
            package = LessonPackage.model_validate_json(path.read_text(encoding="utf-8"))
            if (package.schema_version == 1 and not validate_lesson_package(package, skill_ids=set())
                    and package.lesson_id not in packages):
                packages[package.lesson_id] = package
        except (ValueError, OSError):
            continue
    return packages


def _available_runtime_lesson(lesson_id: str):
    if lesson_id.startswith(PRISM_PREFIX):
        return resolve_preview(lesson_id)
    if lesson_id.startswith("released-practice:"):
        return None
    lesson = get_lesson_by_id(lesson_id) or EXAMPLE_BY_ID.get(lesson_id) or get_lesson_dict(lesson_id)
    if lesson is not None:
        raw = lesson if isinstance(lesson, dict) else lesson.model_dump()
        return lesson if lesson_available(raw, lesson_id, preview=preview_enabled()) else None
    package = _runtime_packages().get(lesson_id)
    if package and lesson_available(package.model_dump(), lesson_id, preview=preview_enabled()):
        from app.content.lesson_package import package_to_lesson_definition
        return package_to_lesson_definition(package)
    return None


def public_runtime_lesson(lesson_id: str):
    from app.content.lesson_public import public_lesson_content
    lesson = _available_runtime_lesson(lesson_id)
    if lesson is None:
        return None
    data = lesson if isinstance(lesson, dict) else lesson.model_dump()
    if lesson_id.startswith("kinetic.") and not data.get("steps"):
        from app.content.lesson_player_adapter import adapt_for_lesson_player
        try:
            data = adapt_for_lesson_player(data, lesson_id)
        except (ValueError, TypeError, KeyError):
            return None
        public = public_lesson_content({**data, "id": lesson_id, "content_version": _runtime_version(lesson)})
        # Runtime hints are disclosed through the tracked hint endpoint.
        for step in public.get("steps", []):
            if isinstance(step, dict):
                step.pop("hints", None)
                step.pop("hint", None)
        return public
    return public_lesson_content({**data, "id": lesson_id, "content_version": _runtime_version(lesson)})


def _runtime_version(lesson, fallback="1.0.0"):
    raw = lesson if isinstance(lesson, dict) else lesson.model_dump()
    return str(raw.get("content_version") or raw.get("version") or fallback)

def _runtime_steps(lesson, lesson_id: str):
    """Use the established player adapter for Kinetic sources lacking steps.

    The release/preview gate is applied before this helper is called. Adapted
    choice keys remain server-side; public projection still applies separately.
    Invalid or incompatible sources fail closed as an empty step list.
    """
    if isinstance(lesson, dict):
        steps = lesson.get("steps")
        if isinstance(steps, list) and steps:
            return steps
        if lesson_id.startswith("kinetic."):
            from app.content.lesson_player_adapter import adapt_for_lesson_player
            try:
                return adapt_for_lesson_player(lesson, lesson_id).get("steps", [])
            except (ValueError, TypeError, KeyError):
                return []
        return []
    return getattr(lesson, "steps", [])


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

            # The table has one row per user/lesson, even after completion.
            # Serialize first creation with the same user lock as other learning services.
            if (await session.execute(select(User.id).where(User.id == UUID(student_id)).with_for_update())).scalar_one_or_none() is None:
                raise ValueError("Student is unavailable")
            existing = await repo.get_by_user_and_lesson(
                UUID(student_id), lesson_id
            )
            if existing:
                if existing.content_version != version:
                    raise ValueError("Lesson version changed; session migration required")
                return {
                    "session_id": str(existing.id),
                    "lesson_id": existing.lesson_id,
                    "student_id": str(existing.user_id),
                    "version": existing.content_version,
                    "current_step_index": existing.current_step_index,
                    "revision": len(existing.submissions or []),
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
                "revision": len(new_session.submissions or []),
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

            steps = _runtime_steps(lesson, db_session.lesson_id)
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
    ) -> Tuple[Optional[InteractionResult], Optional[str]]:
        """Process a student interaction. Server-authoritative evaluation.

        All state is persisted to PostgreSQL. Enforces session ownership.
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
                return None, "lesson_quarantined"
            if _runtime_version(lesson) != db_session.content_version:
                return None, "lesson_version_changed"

            submission_id = action_payload.get("submission_id")
            if submission_id:
                for existing in db_session.submissions or []:
                    if existing.get("submission_id") == submission_id:
                        if existing.get("payload") != action_payload or existing.get("action") != action:
                            return None, "submission_conflict"
                        return InteractionResult.model_validate(existing["result"]).model_copy(update={"private_data": {}}), None

            if db_session.completed:
                return None, "lesson_completed"
            expected_step = action_payload.get("expected_step_index")
            expected_revision = action_payload.get("expected_revision")
            if (expected_step is not None and expected_step != db_session.current_step_index
                    or expected_revision is not None and expected_revision != len(db_session.submissions or [])):
                return None, "stale_session"
            if len(db_session.submissions or []) >= 2048:
                return None, "session_action_limit"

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
            steps = _runtime_steps(lesson, db_session.lesson_id)
            if db_session.current_step_index >= len(steps):
                return None, "no_more_steps"

            step = steps[db_session.current_step_index]
            step_id = f"{db_session.lesson_id}_step_{db_session.current_step_index}"
            data = step if isinstance(step, dict) else step.model_dump()
            engine_id = data.get("simulation_engine_id")
            scored_actions = {"predict_variable", "submit_answer", "select_option", "check_answer", "submit_array", "submit_assignment", "submit_query", "check_constraint"}
            is_scored_action = action in scored_actions
            attempt_number = 1 + sum(
                s.get("step_id") == step_id and s.get("action") in scored_actions
                for s in (db_session.submissions or [])
            )
            if is_scored_action and attempt_number > db_session.max_retries_per_step:
                return None, "max_retries_exceeded"

            try:
                if db_session.lesson_id.startswith(PRISM_PREFIX):
                    states = dict(db_session.simulation_states or {})
                    state, error = check_action(step, states.get(step_id), action, action_payload)
                    if error:
                        return None, error
                    states[step_id] = state
                    db_session.simulation_states = states
                    result = InteractionResult(max_score=0.0, feedback="Formative response saved; no mastery awarded.",
                        next_state=LessonState.TRANSITIONING if action == "prism_continue" else LessonState.ACTING)
                elif engine_id:
                    result = self._evaluate_simulation_step(step, action, action_payload, db_session, step_id, engine_id)
                else:
                    result = self._evaluate_default_step(step, action, action_payload)
            except (ValueError, TypeError, ArithmeticError, KeyError):
                return None, "invalid_simulation_action"

            if result.next_state == LessonState.ERROR:
                return None, "unsupported_activity"
            result.current_step_index = db_session.current_step_index + int(result.next_state == LessonState.TRANSITIONING)
            result.completed = result.current_step_index >= len(steps)
            result.revision = len(db_session.submissions or []) + 1
            if result.completed:
                result.next_state = LessonState.COMPLETED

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
            submissions.append({**submission.model_dump(mode="json"), "action": action})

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
                "step_results": db_session.step_results,
                "hints_used": db_session.hints_used,
                "simulation_states": db_session.simulation_states,
                "updated_at": datetime.now(timezone.utc),
            })

            # Transition state
            new_state = result.next_state
            db_session.current_step_index = result.current_step_index
            if new_state == LessonState.TRANSITIONING:
                new_state = LessonState.PRESENTING

            # Check completion using the actual lesson definition
            if db_session.current_step_index >= len(steps):
                db_session.completed = True
                new_state = LessonState.COMPLETED

            await repo.update(db_session.id, {
                "current_step_index": db_session.current_step_index,
                "state": new_state.value,
                "completed": db_session.completed,
                "completed_at": datetime.now(timezone.utc) if db_session.completed else None,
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
            if str(db_session.user_id) != student_id:
                return None, "session_ownership_mismatch"
            lesson = _available_runtime_lesson(db_session.lesson_id)
            if lesson is None:
                return None, "lesson_not_found"
            if _runtime_version(lesson) != db_session.content_version:
                return None, "lesson_version_changed"
            steps = _runtime_steps(lesson, db_session.lesson_id)
            index = db_session.current_step_index
            if db_session.lesson_id.startswith(PRISM_PREFIX):
                if db_session.completed or step_id != f"{db_session.lesson_id}_step_{index}":
                    return None, "stale_session"
                state = (db_session.simulation_states or {}).get(step_id)
                if state is None:
                    return None, "no_simulation_state"
                return {**state["view"], "revision": len(db_session.submissions or []), "current_step_index": index}, None
            if db_session.completed or not 0 <= index < len(steps):
                return None, "step_not_found"
            if step_id != f"{db_session.lesson_id}_step_{index}":
                return None, "stale_session"
            data = steps[index] if isinstance(steps[index], dict) else steps[index].model_dump()
            engine = _step_engine(data, (db_session.simulation_states or {}).get(step_id))
            if engine is None:
                return None, "engine_not_available"
            states = deepcopy(db_session.simulation_states or {})
            if step_id not in states:
                try:
                    states[step_id] = engine.initialize(data.get("simulation_parameters") or {}, uuid.uuid4().int & 0xFFFFFFFF)
                except (ValueError, TypeError, ArithmeticError, KeyError):
                    return None, "invalid_simulation_action"
                await repo.update(db_session.id, {"simulation_states": states})
                await session.commit()
            view = engine.public_view(states[step_id])
            return {**view, "revision": len(db_session.submissions or []), "current_step_index": index}, None

    # ── Evaluation ───────────────────────────────────────────────

    def _evaluate_default_step(self, step: Any, action: str, action_payload: Dict[str, Any]) -> InteractionResult:
        """Only explicitly supported teaching actions can advance the lesson."""
        data = step if isinstance(step, dict) else step.model_dump()
        kind = data.get("step_type") or data.get("type")
        options = data.get("options")
        if isinstance(options, list) and data.get("correct_index") is None:
            keyed = [i for i, option in enumerate(options) if isinstance(option, dict) and option.get("correct") is True]
            if len(keyed) == 1:
                data = {**data, "correct_index": keyed[0]}
        if kind in {"predict_output", "fill_blank", "debug_choice", "practice", "predict", "quiz", "assessment", "retrieve", "transfer", "numerical_entry"}:
            if action not in {"submit_answer", "select_option", "predict_variable", "check_answer"}:
                return InteractionResult(feedback="Submit an answer first.", next_state=LessonState.ACTING)
            from app.services.lesson_service import _grade_step_answer
            value = action_payload.get("selected_index", action_payload.get("predicted_value", action_payload.get("submitted_result")))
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
            steps = _runtime_steps(lesson, db_session.lesson_id)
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
        data = step if isinstance(step, dict) else step.model_dump()
        if data.get("step_type") in {"code_lab", "sql_lab", "build", "code", "debug"}:
            return InteractionResult(feedback="This step requires an authorized executable grader.", next_state=LessonState.ERROR)
        if action in {"submit_answer", "select_option"} and data.get("options"):
            return self._evaluate_default_step(data, action, action_payload)
        engine = _step_engine(data, (db_session.simulation_states or {}).get(step_id))
        if engine is None:
            return InteractionResult(feedback="Simulation engine not available.", next_state=LessonState.ERROR)
        # Initialize simulation state if this is the first interaction with this step.
        # Seed is generated server-side; client-supplied seeds are ignored.
        simulation_states = deepcopy(db_session.simulation_states or {})
        if step_id not in simulation_states:
            parameters = data.get("simulation_parameters") or {}
            seed = uuid.uuid4().int & 0xFFFFFFFF
            simulation_states[step_id] = engine.initialize(parameters, seed)

        state = simulation_states[step_id]
        db_session.simulation_states = simulation_states
        if action == "exploration_complete":
            if not engine.completion_condition(state):
                return InteractionResult(feedback="Complete the teaching model first.", next_state=LessonState.ACTING)
            if data.get("step_type") not in {"interactive", "discover", "explain", "teach", "demonstrate"}:
                return InteractionResult(feedback="Submit the authored response instead.", next_state=LessonState.FEEDBACK)
            if data.get("answer") not in (None, "") or data.get("options") or data.get("expected_output") not in (None, ""):
                return InteractionResult(feedback="Submit the authored response instead.", next_state=LessonState.FEEDBACK)
            return InteractionResult(max_score=0, feedback="Teaching exploration completed.", next_state=LessonState.TRANSITIONING)

        # ── Determine if this is a submission (scored) or exploration (teaching) ──
        submission_actions = {"predict_variable", "submit_answer", "submit_array",
                              "submit_assignment", "submit_query", "check_constraint"}
        is_submission = action in submission_actions

        if is_submission:
            expected_action = {"programming_state_v1": {"predict_variable"}, "mathematical_v1": {"submit_answer"}, "constraint_v1": {"submit_assignment"}}.get(engine_id)
            if expected_action is not None and action not in expected_action:
                return InteractionResult(feedback="Unsupported response type for this model.", next_state=LessonState.ERROR)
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

        data = step if isinstance(step, dict) else step.model_dump()
        for name in ("answer", "correct_index", "correct_order", "expected_output"):
            if data.get(name) is not None:
                private_context["expected_answer" if name == "answer" else name] = data[name]

        # Simulation-derived expected values
        engine_id = data.get("simulation_engine_id")
        if engine_id == "programming_state_v1":
            private_context["actual_variables"] = state.get("variables", {})
            private_context["expected_output"] = state.get("output", [])
        elif engine_id == "array_algorithm_v1":
            private_context["actual_array"] = state.get("array", [])
        elif engine_id == "mathematical_v1":
            private_context["expected_value"] = data.get("answer")
            private_context["tolerance"] = 0.01
        elif engine_id == "relational_table_v1":
            private_context["expected_result"] = state.get("current_result")
        elif engine_id == "constraint_v1":
            # Expected assignment must come from trusted step definition only,
            # never from the client payload.
            expected = data.get("expected_assignment")
            private_context["state"] = state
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


# ── Package simulation engine adapters ──
# Register program_machine and domain_laboratories as SimulationEngine
# adapters so the runtime can serve them deterministically.


class ProgramMachineEngine(SimulationEngine):
    engine_id = "program_machine_v1"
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
        frame = pm_public_view(state)
        return {**frame, "current_line": frame["pc"], "frame": frame["step"], "completed": frame["status"] == "halted", "error": (frame.get("event") or {}).get("error"), "output": [str(v) for v in frame["output"]]}

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return self.public_view(state)["completed"]

    def evaluate_submission(self, submission: Dict[str, Any], private_context: Dict[str, Any]) -> InteractionResult:
        expected = private_context.get("expected_answer")
        predicted = submission.get("predicted_value")
        if expected in (None, "") or predicted is None:
            return InteractionResult(feedback="A reviewed teaching response is required.", next_state=LessonState.FEEDBACK)
        correct = str(expected).strip() == str(predicted).strip()
        return InteractionResult(correct=correct, score=float(correct), feedback="Correct formative response." if correct else "Revisit the model.", next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK)


class BFSLaboratoryEngine(SimulationEngine):
    engine_id = "bfs_v1"
    label = "BFS Graph Traversal"
    subject = "dsa"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        from app.services.domain_laboratories import laboratory_view as lab_view
        return lab_view(kind="bfs", parameters=parameters or {}, cursor=None)

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        return ["explore_neighbor", "mark_visited", "enqueue", "dequeue"]

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        from app.services.domain_laboratories import laboratory_action as lab_action
        return lab_action(kind="bfs", parameters={}, cursor=state, action=action)

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "graph": state.get("graph", {}),
            "visited": state.get("visited", []),
            "queue": state.get("queue", []),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return bool(state.get("all_visited", False))

    def evaluate_submission(self, submission: Dict[str, Any], private_context: Dict[str, Any]) -> InteractionResult:
        expected_order = private_context.get("expected_order", [])
        actual_order = submission.get("visit_order", [])
        correct = actual_order == expected_order
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback="Correct traversal." if correct else f"Expected order {expected_order}, got {actual_order}.",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


class RoundRobinLaboratoryEngine(SimulationEngine):
    engine_id = "round_robin_v1"
    label = "Round Robin CPU Scheduling"
    subject = "os"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        from app.services.domain_laboratories import laboratory_view as lab_view
        return lab_view(kind="round_robin", parameters=parameters or {}, cursor=None)

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        return ["advance_time", "schedule_next", "complete_process"]

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        from app.services.domain_laboratories import laboratory_action as lab_action
        return lab_action(kind="round_robin", parameters={}, cursor=state, action=action)

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "processes": state.get("processes", []),
            "current_time": state.get("current_time", 0),
            "ready_queue": state.get("ready_queue", []),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return bool(state.get("all_complete", False))

    def evaluate_submission(self, submission: Dict[str, Any], private_context: Dict[str, Any]) -> InteractionResult:
        expected_avg = private_context.get("expected_avg_waiting_time", 0)
        actual_avg = submission.get("avg_waiting_time", 0)
        correct = abs(actual_avg - expected_avg) < 0.01
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback="Correct." if correct else f"Expected avg waiting time {expected_avg}, got {actual_avg}.",
            next_state=LessonState.TRANSITIONING if correct else LessonState.FEEDBACK,
        )


class JoinLaboratoryEngine(SimulationEngine):
    engine_id = "join_v1"
    label = "Relational Join"
    subject = "sql"

    def initialize(self, parameters: Dict[str, Any], seed: int) -> Dict[str, Any]:
        from app.services.domain_laboratories import laboratory_view as lab_view
        return lab_view(kind="join", parameters=parameters or {}, cursor=None)

    def allowed_actions(self, state: Dict[str, Any]) -> List[str]:
        return ["submit_query", "inspect_table", "filter_rows"]

    def transition(self, state: Dict[str, Any], action: str, action_payload: Dict[str, Any]) -> Dict[str, Any]:
        from app.services.domain_laboratories import laboratory_action as lab_action
        return lab_action(kind="join", parameters={}, cursor=state, action=action)

    def public_view(self, state: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "tables": state.get("tables", {}),
            "result": state.get("result", []),
        }

    def completion_condition(self, state: Dict[str, Any]) -> bool:
        return bool(state.get("query_executed", False))

    def evaluate_submission(self, submission: Dict[str, Any], private_context: Dict[str, Any]) -> InteractionResult:
        expected_rows = private_context.get("expected_rows", [])
        actual_rows = submission.get("rows", [])
        correct = actual_rows == expected_rows
        return InteractionResult(
            correct=correct,
            score=1.0 if correct else 0.0,
            max_score=1.0,
            feedback="Correct result." if correct else f"Expected {expected_rows}, got {actual_rows}.",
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
        elif action == "predict":
            answer = action_payload.get("answer")
            if answer is not None:
                new_state["answer"] = str(answer)
                new_state["diagnosis"] = diagnose(s, str(answer))
                new_state["hint_level"] = 0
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
        from app.services.percentage_engine import scenario, diagnose, predictions
        answer = submission.get("answer")
        s = private_context.get("scenario") or scenario(1000, 20, 20)
        if answer is None:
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
        preds = predictions(s)
        # Build targeted feedback from candidate misconceptions
        if "original_base" in candidates:
            feedback = f"You may be using the original ₹{preds['original_base']} twice. Which amount exists immediately before the second change?"
        elif "ignore_second" in candidates:
            feedback = "Your result matches the first change. What operation remains?"
        elif "reverse_sign" in candidates:
            feedback = "Check whether the second change increases or decreases the current amount."
        else:
            feedback = f"Not quite. The correct result is ₹{preds['correct']}. Track the amount after each operation."
        return InteractionResult(
            correct=False, score=0.0, max_score=1.0,
            feedback=feedback,
            next_state=LessonState.FEEDBACK,
            misconception_id=",".join(candidates) if candidates else "unclassified",
        )


# Register package engines
register_simulation_engine(ProgramMachineEngine())
register_simulation_engine(BFSLaboratoryEngine())
register_simulation_engine(RoundRobinLaboratoryEngine())
register_simulation_engine(JoinLaboratoryEngine())
register_simulation_engine(PercentageLaboratoryEngine())
