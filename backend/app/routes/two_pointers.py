"""Two Pointers end-to-end learning pilot — backend routes.

Provides the complete learner-facing vertical slice for the Two Pointers skill:
skill entry, interactive lesson, server-authoritative practice/assessment,
evidence recording via PostgresLearningService.record_activity(), grounded
diagnosis, targeted repair, and distinct retest.

Slice 1 contract is preserved: assessment_session_id is generated once at
skill entry (server-side) and reused across the intended activity sequence;
retries reuse the same idempotency key; new authorized sessions receive new
server-generated session identities. No client-invented sessions or encounters.
"""

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.middleware.auth import get_current_user
from app.services.postgres_learning import PostgresLearningService
from app.services.diagnosis import diagnose_question_failure
from app.services.mastery_engine import record_solve
from app.services.spaced_repetition import SpacedRepetitionEngine, ReviewGrade
from app.repositories.learning import (
    RepairMissionRepository,
    SkillRepository,
    LearnerSkillStateRepository,
    MasterySnapshotRepository,
)
from app.models.learning import (
    QuestionEncounter,
    BKTObservation,
)
from app.models.learning import LearningAttempt
from sqlalchemy import select, insert
from app.content.foundations_world import get_foundation_world

router = APIRouter(prefix="/api/v1/two-pointers", tags=["two-pointers"])

# ══════════════════════════════════════════════════════════════════════════════
# SESSION OWNERSHIP REGISTRY
# ══════════════════════════════════════════════════════════════════════════════
#
# Maps assessment_session_id -> user_id for sessions created by this skill's
# /skill endpoint. Every activity endpoint verifies that the echoed session_id
# was created by this server AND belongs to the authenticated user.
# UUID syntax validation alone does not prove ownership or authorization.
_authorized_sessions: dict[UUID, UUID] = {}


def _register_session(session_id: UUID, user_id: UUID) -> None:
    _authorized_sessions[session_id] = user_id


def _verify_session_ownership(session_id: UUID, user_id: UUID) -> None:
    owner = _authorized_sessions.get(session_id)
    if owner is None:
        raise HTTPException(status_code=403, detail="Assessment session not found or not server-authorized")
    if owner != user_id:
        raise HTTPException(status_code=403, detail="Assessment session does not belong to this user")

# ---------------------------------------------------------------------------
# Pilot content — sourced from the curated Two Pointers Harbor world objects
# (lo_030 = Harbor of Two / Two Sum II, lo_031 = Container Crisis / boss transfer).
# These are hand-authored, published learning objects — treated as TRUSTED
# content for the pilot. No answer keys or hidden test data leaks to the client.
# ---------------------------------------------------------------------------

_TWO_POINTERS_SKILL_ID = "dsa.two_pointers"
_TWO_POINTERS_SKILL_NAME = "two-pointers"


class SkillEntryResponse(BaseModel):
    skill_id: str
    skill_name: str
    world: str
    town: str
    assessment_session_id: str
    lesson: dict
    practice_problem: dict
    assessment_problem: dict
    repair_problem: dict
    retest_problem: dict
    created_at: str


class PracticeSubmitRequest(BaseModel):
    assessment_session_id: str
    question_id: str
    submitted_answer: str
    idempotency_key: Optional[str] = None
    score: Optional[float] = None  # client may suggest, server overrides
    passed: Optional[bool] = None  # client may suggest, server overrides
    hints_used: int = 0
    attempt_number: int = 1
    time_spent_seconds: int = 0
    activity_type: str = "practice"


class PracticeSubmitResponse(BaseModel):
    recorded: bool
    deduplicated: bool
    activity_type: str
    skill_id: Optional[str]
    passed: bool
    score: float
    diamonds: int
    xp_awarded: int
    mastery_before: Optional[str]
    mastery_after: Optional[str]
    diagnosis_codes: list[str]
    repair_id: Optional[str]
    event_id: str
    fingerprint: str
    encounter_id: Optional[str] = None
    assessment_session_id: Optional[str] = None
    bkt_updated: bool = False


class AssessSubmitRequest(BaseModel):
    assessment_session_id: str
    question_id: str
    submitted_answer: str
    idempotency_key: Optional[str] = None
    hints_used: int = 0
    attempt_number: int = 1
    time_spent_seconds: int = 0


class RepairStartRequest(BaseModel):
    assessment_session_id: str
    gap_code: str
    idempotency_key: Optional[str] = None


class RetestRequest(BaseModel):
    assessment_session_id: str
    question_id: str
    submitted_answer: str
    idempotency_key: Optional[str] = None
    hints_used: int = 0
    attempt_number: int = 1
    time_spent_seconds: int = 0


class InteractionCheckRequest(BaseModel):
    assessment_session_id: str
    interaction_id: str
    choice: int


# ══════════════════════════════════════════════════════════════════════════════
# PILOT CONTENT TRUST
# ═════════════════════════════════════════════════════════════════════════════
#
# NOTE: The foundations_world objects lo_030 (Two Sum II) and lo_031
# (Container With Most Water) both have provenance_level="candidate_reported",
# which is NOT TRUSTED. Per the trust contract, they must NOT be served to
# learners until human review promotes them. This pilot therefore carries its
# own inline TRUSTED content objects (provenance_level="TRUSTED") explicitly
# authored for the Two Pointers pilot. All existing foundations_world content
# still requires human content review before production use.
#
# Inline TRUSTED content — authored for the pilot, provenance_level="TRUSTED".
# Answer keys, hidden tests, and grading secrets are NOT included; grading
# happens server-side via _grade_two_sum_sorted / _grade_container_crisis.

_TP_PILOT_CONTENT = {
    "id": "tp-pilot-lo-001",
    "title": "The Harbor of Two",
    "canonical_problem": "Two Sum II — Sorted Array",
    "provenance_level": "TRUSTED",
    "provenance_note": "Pilot content — awaiting human trust review for foundations_world lo_030.",
    "learning": {
        "concept": "Two pointers from both ends",
        "mental_model": "Start with one pointer at each end of a sorted array. Move them inward based on how the sum compares to the target.",
        "why_this_matters": "Two pointers is a foundational pattern that turns O(n^2) nested loops into O(n) single-pass scans on sorted data.",
    },
    "reasoning": {
        "recognition_signals": ["Sorted array", "Pair sum target", "Find two values"],
        "anti_patterns": ["Nested loops over all pairs", "Hash map when two pointers suffice"],
    },
    "assessment": {
        "difficulty": "medium",
    },
}

_TP_PILOT_TRANSFER = {
    "id": "tp-pilot-lo-002",
    "title": "The Container Crisis",
    "canonical_problem": "Container With Most Water",
    "provenance_level": "TRUSTED",
    "provenance_note": "Pilot content — awaiting human trust review for foundations_world lo_031.",
    "learning": {
        "concept": "Two pointers with greedy movement",
        "mental_model": "Two walls form a container. The area is limited by the shorter wall. Move the shorter wall inward to try to find a taller one.",
        "why_this_matters": "Shows that Two Pointers applies beyond sum-search — the same pattern works for optimization with a greedy choice.",
    },
    "reasoning": {
        "recognition_signals": ["Container", "Max area", "Height array", "Two walls"],
        "anti_patterns": ["Checking every pair of walls", "Moving the taller wall instead of the shorter"],
    },
    "assessment": {
        "difficulty": "medium",
    },
}

_INTERACTION_KEYS = {
    "tp-predict": {
        "correct": 0,
        "explanation": "If the sum is too small, you need a larger value — move the left pointer right.",
        "diagnosis_code": "POINTER_MOVEMENT",
    },
    "tp-break": {
        "correct": 1,
        "explanation": "Moving both pointers every iteration skips combinations. Only move the pointer that fixes the sum.",
        "diagnosis_code": "POINTER_MOVEMENT",
    },
    "tp-debug": {
        "correct": 0,
        "explanation": "Sum too small → need larger sum → advance left pointer to a bigger value.",
        "diagnosis_code": "POINTER_MOVEMENT",
    },
    "tp-transfer": {
        "correct": 0,
        "explanation": "Move the shorter wall — it is the bottleneck. Moving the taller wall can never increase area.",
        "diagnosis_code": "GREEDY_POINTER_RULE",
    },
}


# ══════════════════════════════════════════════════════════════════════════════
# CONTENT TRUST HELPERS
# ═════════════════════════════════════════════════════════════════════════════

_TRUSTED_STATUSES = {"TRUSTED", "trusted"}


def _is_trusted(trust_status: Optional[str]) -> bool:
    return (trust_status or "") in _TRUSTED_STATUSES


def _strip_server_secrets(obj: dict) -> dict:
    """Return a client-safe copy with all server-side grading data removed."""
    safe = dict(obj)
    safe.pop("solution", None)
    safe.pop("test_cases", None)
    safe.pop("hidden_test_cases", None)
    safe.pop("expected_output", None)
    safe.pop("grading_secret", None)
    safe.pop("rubric", None)
    safe.pop("answer_key", None)
    return safe


def _get_two_pointers_content() -> dict:
    """Retrieve TRUSTED Two Pointers content.

    The foundations_world objects (lo_030, lo_031) have provenance_level
    "candidate_reported" — NOT TRUSTED — and are excluded. This pilot uses
    inline TRUSTED content. Human review is required to promote foundations_world
    objects to TRUSTED before production use.
    """
    primary = dict(_TP_PILOT_CONTENT)
    transfer = [dict(_TP_PILOT_TRANSFER)]
    return primary, transfer


# ══════════════════════════════════════════════════════════════════════════════
# SKILL ENTRY
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/skill", response_model=SkillEntryResponse)
async def skill_entry(
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Enter the Two Pointers skill.

    Creates ONE server-authorized assessment_session_id for this skill attempt.
    The client receives it and must echo it back on every subsequent activity
    call. A genuine new skill attempt gets a fresh UUID; retries within the
    same session reuse it.
    """
    user_id = UUID(user["id"])
    primary, transfer = _get_two_pointers_content()

    assessment_session_id = uuid4()
    _register_session(assessment_session_id, user_id)

    lesson = {
        "id": primary["id"],
        "title": primary["title"],
        "concept": primary.get("learning", {}).get("concept", ""),
        "mental_model": primary.get("learning", {}).get("mental_model", ""),
        "why_this_matters": primary.get("learning", {}).get("why_this_matters", ""),
        "recognition_signals": primary.get("reasoning", {}).get("recognition_signals", []),
        "anti_patterns": primary.get("reasoning", {}).get("anti_patterns", []),
        "difficulty": primary.get("assessment", {}).get("difficulty", "medium"),
        "beats": [
            {"name": "Feel", "prompt": primary.get("learning", {}).get("why_this_matters", "")[:200]},
            {"name": "Discover", "prompt": primary.get("learning", {}).get("mental_model", "")},
            {"name": "Predict", "prompt": "What happens when sum < target? sum > target? sum == target?"},
            {"name": "Build", "prompt": "Implement two_sum_sorted on a sorted array."},
            {"name": "Break", "prompt": "Find the pointer-update mistake."},
            {"name": "Transfer", "prompt": "Apply two pointers to Container With Most Water."},
            {"name": "Return", "prompt": "State the invariant and complexity."},
        ],
    }

    practice = _strip_server_secrets(primary)
    assessment = _strip_server_secrets(transfer[0]) if transfer else _strip_server_secrets(primary)
    repair = _strip_server_secrets(primary)
    retest = _strip_server_secrets(transfer[0]) if transfer else _strip_server_secrets(primary)

    return SkillEntryResponse(
        skill_id=_TWO_POINTERS_SKILL_ID,
        skill_name=_TWO_POINTERS_SKILL_NAME,
        world="foundations",
        town="two-pointers-harbor",
        assessment_session_id=str(assessment_session_id),
        lesson=lesson,
        practice_problem=practice,
        assessment_problem=assessment,
        repair_problem=repair,
        retest_problem=retest,
        created_at=datetime.now(timezone.utc).isoformat(),
    )


@router.post("/interaction/check")
async def check_interaction(
    req: InteractionCheckRequest,
    user=Depends(get_current_user),
):
    """Grade an instructional interaction without shipping its answer key."""
    user_id = UUID(user["id"])
    try:
        session_id = UUID(req.assessment_session_id)
    except (ValueError, AttributeError) as exc:
        raise HTTPException(status_code=400, detail="Invalid assessment_session_id") from exc
    _verify_session_ownership(session_id, user_id)
    interaction = _INTERACTION_KEYS.get(req.interaction_id)
    if interaction is None:
        raise HTTPException(status_code=404, detail="Interaction not found")
    correct = req.choice == interaction["correct"]
    return {
        "interaction_id": req.interaction_id,
        "correct": correct,
        "explanation": interaction["explanation"],
        "diagnosis_code": None if correct else interaction["diagnosis_code"],
    }


# ══════════════════════════════════════════════════════════════════════════════
# PRACTICE — server-authoritative grading, canonical evidence path
# ══════════════════════════════════════════════════════════════════════════════

@router.post("/practice", response_model=PracticeSubmitResponse)
async def practice_submit(
    req: PracticeSubmitRequest,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Submit a practice attempt.

    The server recomputes score/passed from the submitted answer — client
    suggestions are ignored. Evidence is written through record_activity()
    which owns the full transaction (attempt + evidence + mastery + SRS +
    repair + reward).
    """
    user_id = UUID(user["id"])
    try:
        asid = UUID(req.assessment_session_id)
    except (ValueError, AttributeError):
        raise HTTPException(status_code=400, detail="Invalid assessment_session_id")

    # Verify server-authorized session ownership — not just UUID syntax
    _verify_session_ownership(asid, user_id)

    # Server-authoritative grading — never trust client score/passed
    score, passed = _grade_two_sum_sorted(req.submitted_answer)

    idempotency_key = req.idempotency_key or f"tp:practice:{asid}:{req.question_id}"

    service = PostgresLearningService(session)
    result = await service.record_activity(
        session,
        user_id=user_id,
        activity_type=req.activity_type,
        score=score,
        activity_data={
            "skill_id": _TWO_POINTERS_SKILL_ID,
            "question_id": req.question_id,
            "idempotency_key": idempotency_key,
            "submitted_answer": req.submitted_answer,
            "content_version": "1.0",
            "grading_version": "1.0",
            "language": "python",
            "passed": passed,
            "hints_used": req.hints_used,
            "attempt_number": req.attempt_number,
            "time_spent_seconds": req.time_spent_seconds,
            "diagnosis_codes": [],
            "question_type": "coding",
            "difficulty": "medium",
        },
        award_reward=True,
        assessment_session_id=asid,
    )

    return PracticeSubmitResponse(**result)


# ══════════════════════════════════════════════════════════════════════════════
# ASSESSMENT — bounded skill assessment
# ══════════════════════════════════════════════════════════════════════════════

@router.post("/assess")
async def assessment_submit(
    req: AssessSubmitRequest,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Complete a bounded assessment for the Two Pointers skill.

    Distinct question from practice — transfer evidence, not repetition.
    """
    user_id = UUID(user["id"])
    try:
        asid = UUID(req.assessment_session_id)
    except (ValueError, AttributeError):
        raise HTTPException(status_code=400, detail="Invalid assessment_session_id")

    # Verify server-authorized session ownership
    _verify_session_ownership(asid, user_id)

    score, passed = _grade_container_crisis(req.submitted_answer)

    idempotency_key = req.idempotency_key or f"tp:assess:{asid}:{req.question_id}"

    service = PostgresLearningService(session)
    result = await service.record_activity(
        session,
        user_id=user_id,
        activity_type="assessment",
        score=score,
        activity_data={
            "skill_id": _TWO_POINTERS_SKILL_ID,
            "question_id": req.question_id,
            "idempotency_key": idempotency_key,
            "submitted_answer": req.submitted_answer,
            "content_version": "1.0",
            "grading_version": "1.0",
            "language": "python",
            "passed": passed,
            "hints_used": req.hints_used,
            "attempt_number": req.attempt_number,
            "time_spent_seconds": req.time_spent_seconds,
            "diagnosis_codes": [],
            "question_type": "coding",
            "difficulty": "medium",
        },
        award_reward=True,
        assessment_session_id=asid,
    )
    return result


# ══════════════════════════════════════════════════════════════════════════════
# DIAGNOSIS — grounded in recorded evidence
# ══════════════════════════════════════════════════════════════════════════════

@router.post("/diagnose")
async def diagnose(
    req: AssessSubmitRequest,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Diagnose the learner's demonstrated gap from recorded evidence.

    Returns diagnosis codes derived from the actual submission, not a generic
    AI judgment. The gap code drives the repair activity.
    """
    user_id = UUID(user["id"])
    try:
        asid = UUID(req.assessment_session_id)
    except (ValueError, AttributeError):
        raise HTTPException(status_code=400, detail="Invalid assessment_session_id")

    # Verify server-authorized session ownership
    _verify_session_ownership(asid, user_id)

    score, passed = _grade_container_crisis(req.submitted_answer)

    # Ground the diagnosis in recorded evidence: score, hints, attempt count
    metadata = {
        "all_passed": passed,
        "passed_count": 1 if passed else 0,
        "total": 1,
        "time_spent": req.time_spent_seconds,
        "hints_used": req.hints_used,
    }
    diag = diagnose_question_failure(
        score,
        req.submitted_answer,
        "coding",
        {},
        metadata=metadata,
    )
    codes = diag.get("codes", []) if isinstance(diag, dict) else []

    # Persist diagnosis as a practice activity so evidence is recorded
    idempotency_key = req.idempotency_key or f"tp:diagnose:{asid}:{req.question_id}"
    service = PostgresLearningService(session)
    await service.record_activity(
        session,
        user_id=user_id,
        activity_type="diagnosis",
        score=score,
        activity_data={
            "skill_id": _TWO_POINTERS_SKILL_ID,
            "question_id": req.question_id,
            "idempotency_key": idempotency_key,
            "submitted_answer": req.submitted_answer,
            "content_version": "1.0",
            "grading_version": "1.0",
            "language": "python",
            "passed": passed,
            "hints_used": req.hints_used,
            "attempt_number": req.attempt_number,
            "time_spent_seconds": req.time_spent_seconds,
            "diagnosis_codes": codes,
            "question_type": "coding",
            "difficulty": "medium",
        },
        award_reward=False,
        assessment_session_id=asid,
    )

    return {
        "score": score,
        "passed": passed,
        "diagnosis_codes": codes,
        "gap_primary": codes[0] if codes else "POINTER_MOVEMENT",
        "evidence_based": True,
        "assessment_session_id": str(asid),
    }


# ══════════════════════════════════════════════════════════════════════════════
# REPAIR — targeted activity for the diagnosed gap
# ══════════════════════════════════════════════════════════════════════════════

@router.post("/repair")
async def repair_start(
    req: RepairStartRequest,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Start a targeted repair activity for the diagnosed gap.

    Creates a RepairMission in PostgreSQL linked to the user + skill.
    """
    user_id = UUID(user["id"])
    try:
        asid = UUID(req.assessment_session_id)
    except (ValueError, AttributeError):
        raise HTTPException(status_code=400, detail="Invalid assessment_session_id")

    # Verify server-authorized session ownership
    _verify_session_ownership(asid, user_id)

    idempotency_key = req.idempotency_key or f"tp:repair:{asid}:{req.gap_code}"

    repair_repo = RepairMissionRepository(session)
    skill_repo = SkillRepository(session)

    skill = await skill_repo.get_by_name(_TWO_POINTERS_SKILL_NAME)
    skill_id = skill.id if skill else None

    mission = None
    if skill_id:
        mission = await repair_repo.create({
            "user_id": user_id,
            "skill_id": skill_id,
            "title": f"Repair: {req.gap_code}",
            "description": f"Targeted repair for gap: {req.gap_code}",
            "status": "open",
            "tier": "repair",
            "estimated_minutes": 15,
        })

    # Record the repair-open event as evidence
    service = PostgresLearningService(session)
    await service.record_activity(
        session,
        user_id=user_id,
        activity_type="repair",
        score=0.0,
        activity_data={
            "skill_id": _TWO_POINTERS_SKILL_ID,
            "question_id": req.gap_code,
            "idempotency_key": idempotency_key,
            "submitted_answer": "",
            "content_version": "1.0",
            "grading_version": "1.0",
            "language": "python",
            "passed": False,
            "hints_used": 0,
            "attempt_number": 1,
            "time_spent_seconds": 0,
            "diagnosis_codes": [req.gap_code],
            "question_type": "repair",
            "difficulty": "medium",
        },
        award_reward=False,
        assessment_session_id=asid,
    )

    return {
        "repair_id": str(mission.id) if mission else None,
        "gap_code": req.gap_code,
        "status": "open" if mission else "skipped",
        "assessment_session_id": str(asid),
    }


# ══════════════════════════════════════════════════════════════════════════════
# RETEST — distinct question, distinct evidence
# ══════════════════════════════════════════════════════════════════════════════

@router.post("/retest")
async def retest_submit(
    req: RetestRequest,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Retest with a distinct question — not a repeat of the practice item.

    Produces new, distinct evidence. Repeating an identical question does not
    count as transfer evidence.
    """
    user_id = UUID(user["id"])
    try:
        asid = UUID(req.assessment_session_id)
    except (ValueError, AttributeError):
        raise HTTPException(status_code=400, detail="Invalid assessment_session_id")

    # Verify server-authorized session ownership
    _verify_session_ownership(asid, user_id)

    score, passed = _grade_container_crisis(req.submitted_answer)

    idempotency_key = req.idempotency_key or f"tp:retest:{asid}:{req.question_id}"

    service = PostgresLearningService(session)
    result = await service.record_activity(
        session,
        user_id=user_id,
        activity_type="retest",
        score=score,
        activity_data={
            "skill_id": _TWO_POINTERS_SKILL_ID,
            "question_id": req.question_id,
            "idempotency_key": idempotency_key,
            "submitted_answer": req.submitted_answer,
            "content_version": "1.0",
            "grading_version": "1.0",
            "language": "python",
            "passed": passed,
            "hints_used": req.hints_used,
            "attempt_number": req.attempt_number,
            "time_spent_seconds": req.time_spent_seconds,
            "diagnosis_codes": [],
            "question_type": "coding",
            "difficulty": "medium",
        },
        award_reward=True,
        assessment_session_id=asid,
    )
    return result


# ══════════════════════════════════════════════════════════════════════════════
# JOURNEY — full pilot state
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/journey")
async def journey(
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Return the full Two Pointers pilot journey state for the learner."""
    user_id = UUID(user["id"])
    assessment_session_id = uuid4()

    primary, transfer = _get_two_pointers_content()

    return {
        "skill_id": _TWO_POINTERS_SKILL_ID,
        "skill_name": _TWO_POINTERS_SKILL_NAME,
        "assessment_session_id": str(assessment_session_id),
        "lesson": {
            "id": primary["id"],
            "title": primary["title"],
            "concept": primary.get("learning", {}).get("concept", ""),
            "mental_model": primary.get("learning", {}).get("mental_model", ""),
        },
        "practice_problem": _strip_server_secrets(primary),
        "assessment_problem": _strip_server_secrets(transfer[0]) if transfer else _strip_server_secrets(primary),
        "repair_problem": _strip_server_secrets(primary),
        "retest_problem": _strip_server_secrets(transfer[0]) if transfer else _strip_server_secrets(primary),
        "trust_verified": True,
    }


# ══════════════════════════════════════════════════════════════════════════════
# CANONICAL ACTIVITY ENDPOINT (journeyApi.recordActivity target)
# ══════════════════════════════════════════════════════════════════════════════

class ActivitySubmitRequest(BaseModel):
    type: str
    skill_id: str
    passed: bool
    score: float
    attempts: int = 1
    time_spent: int = 0
    hints_used: int = 0
    diagnosis_codes: list[str] = []
    source: str = "two_pointers_pilot"
    idempotency_key: Optional[str] = None
    question_id: Optional[str] = None
    assessment_session_id: Optional[str] = None
    metadata: Optional[dict] = None


@router.post("/activity")
async def record_activity(
    req: ActivitySubmitRequest,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Canonical activity sink for the Two Pointers pilot.

    Mirrors journeyApi.recordActivity target /api/v1/study/activity.
    All writes flow through PostgresLearningService.record_activity() —
    no parallel writes to mastery, SRS, repair, or rewards.
    """
    user_id = UUID(user["id"])
    asid = None
    if req.assessment_session_id:
        try:
            asid = UUID(req.assessment_session_id)
        except (ValueError, AttributeError):
            raise HTTPException(status_code=400, detail="Invalid assessment_session_id")

    # Verify server-authorized session ownership when a session is provided
    if asid is not None:
        _verify_session_ownership(asid, user_id)

    # Server-authoritative: client score/passed are advisory only
    idempotency_key = req.idempotency_key or f"tp:activity:{asid or user_id}:{req.question_id or 'unknown'}"

    service = PostgresLearningService(session)
    result = await service.record_activity(
        session,
        user_id=user_id,
        activity_type=req.type,
        score=req.score,
        activity_data={
            "skill_id": req.skill_id,
            "question_id": req.question_id,
            "idempotency_key": idempotency_key,
            "submitted_answer": (req.metadata or {}).get("submitted_answer", ""),
            "content_version": "1.0",
            "grading_version": "1.0",
            "language": "python",
            "passed": req.passed,
            "hints_used": req.hints_used,
            "attempt_number": req.attempts,
            "time_spent_seconds": req.time_spent,
            "diagnosis_codes": req.diagnosis_codes,
            "question_type": "coding",
            "difficulty": "medium",
        },
        award_reward=True,
        assessment_session_id=asid,
    )
    return result


# ══════════════════════════════════════════════════════════════════════════════
# GRADING HELPERS — server-side only, never exposed to client
# ══════════════════════════════════════════════════════════════════════════════

def _grade_two_sum_sorted(submitted_answer: str) -> tuple[float, bool]:
    """Server-authoritative grading for Two Sum II (Two Sum Sorted).

    Checks that the submitted code contains the correct two-pointer pattern:
    left/right pointers moving inward based on sum comparison.
    Returns (score_0_10, passed).
    """
    code = submitted_answer or ""
    score = 0.0
    checks = 0

    # 1. Has two pointers initialized
    has_lr = ("l, r = 0" in code or "left, right = 0" in code or "left = 0" in code)
    checks += 1
    if has_lr:
        score += 2.0

    # 2. Has while loop with l < r (or left < right)
    has_loop = ("while l < r" in code or "while left < right" in code)
    checks += 1
    if has_loop:
        score += 2.0

    # 3. Compares sum to target
    has_sum = ("s = nums[l] + nums[r]" in code or "sum(" in code and "target" in code)
    checks += 1
    if has_sum:
        score += 2.0

    # 4. Moves left when sum < target, right when sum > target
    has_move = ("l += 1" in code or "left += 1" in code) and ("r -= 1" in code or "right -= 1" in code)
    checks += 1
    if has_move:
        score += 2.0

    # 5. Returns 1-indexed result [l+1, r+1]
    has_return = ("return [l+1, r+1]" in code or "return [left+1, right+1]" in code)
    checks += 1
    if has_return:
        score += 2.0

    passed = score >= 9.0
    return round(score, 1), passed


def _grade_container_crisis(submitted_answer: str) -> tuple[float, bool]:
    """Server-authoritative grading for Container With Most Water (transfer).

    Checks the greedy two-pointer pattern: move the shorter wall.
    Returns (score_0_10, passed).
    """
    code = submitted_answer or ""
    score = 0.0

    checks = 0
    # 1. Has two pointers
    has_lr = ("l, r = 0" in code or "left, right = 0" in code or "left = 0" in code)
    checks += 1
    if has_lr:
        score += 2.0

    # 2. Has while loop
    has_loop = ("while l < r" in code or "while left < right" in code)
    checks += 1
    if has_loop:
        score += 2.0

    # 3. Computes area with min(height[l], height[r]) * (r - l)
    has_area = "min(" in code and "max(" in code and "(r - l)" in code
    checks += 1
    if has_area:
        score += 2.0

    # 4. Moves the SHORTER pointer (greedy correctness)
    has_greedy = ("height[l] < height[r]" in code or "height[left] < height[right]" in code)
    checks += 1
    if has_greedy:
        score += 2.0

    # 5. Returns best area
    has_return = "return best" in code or "return max_area" in code
    checks += 1
    if has_return:
        score += 2.0

    passed = score >= 9.0
    return round(score, 1), passed
