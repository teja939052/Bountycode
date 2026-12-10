"""Misconception routes — evidence-based misconception detection and repair.

Uses the canonical plus-work misconception_intelligence API:
- MISCONCEPTIONS dict of canonical misconception models
- diagnose_misconceptions(diagnosis_codes, activity_context, subject)
- build_repair_plan(misconception, student_context)
- is_misconception_resolved(repair_evidence, resolution_criteria)

All misconception state is user-scoped. Clients cannot submit arbitrary
misconception resolution — resolution requires independent retest evidence.
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from uuid import UUID

from app.middleware.auth import get_current_user
from app.services.misconception_intelligence import (
    MISCONCEPTIONS,
    diagnose_misconceptions,
    build_repair_plan,
    is_misconception_resolved,
)
from app.services.diagnosis import (
    CONCEPT_GAP, PATTERN_RECOGNITION, IMPLEMENTATION_ERROR,
    EDGE_CASE_FAILURE, COMPLEXITY_ERROR, CARELESS_ERROR, DEBUGGING,
    KNOWLEDGE_RECALL, TRANSFER_FAILURE,
)
from app.database import get_session, AsyncSession

router = APIRouter(prefix="/api/v1/misconception", tags=["misconception"])


class MisconceptionDetectRequest(BaseModel):
    user_id: str
    skill_id: str
    objective_id: Optional[str] = None
    diagnosis_codes: List[str] = []
    activity_context: Dict[str, Any] = {}
    subject: str = "programming"


class MisconceptionEvidenceRequest(BaseModel):
    user_id: str
    attempt_id: str  # Reference to a server-graded attempt
    skill_id: str
    objective_id: Optional[str] = None
    event_id: Optional[str] = None


class RepairPlanRequest(BaseModel):
    user_id: str
    skill_id: str
    misconception_code: str
    student_context: Dict[str, Any] = {}


@router.post("/detect")
async def detect_misconceptions(
    request: MisconceptionDetectRequest,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Detect likely misconceptions from diagnosis codes and activity context.

    Uses diagnosis codes from the evidence layer as input signals. Requires
    additional evidence to confirm. Never diagnoses from keywords alone.
    """
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    # Only allow users to detect misconceptions for themselves
    if request.user_id != str(uid):
        raise HTTPException(status_code=403, detail="Cannot detect misconceptions for another user")

    matches = diagnose_misconceptions(
        request.diagnosis_codes,
        request.activity_context,
        request.subject,
    )
    return {
        "user_id": str(uid),
        "skill_id": request.skill_id,
        "subject": request.subject,
        "matches": matches,
        "count": len(matches),
    }


@router.post("/record-evidence")
async def record_misconception_evidence(
    request: MisconceptionEvidenceRequest,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Record evidence derived server-side from a referenced attempt.

    The client cannot supply evidence categories, supporting flags, or
    timestamps — these are derived from the authoritative attempt record.
    """
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    # Only allow users to record evidence for themselves
    if request.user_id != str(uid):
        raise HTTPException(status_code=403, detail="Cannot record evidence for another user")

    # Validate attempt_id
    try:
        UUID(request.attempt_id)
    except (ValueError, AttributeError):
        raise HTTPException(status_code=400, detail="Invalid attempt_id")

    # Read immutable server-owned attempt and resolve the actual skill.
    from app.repositories.learning import LearningAttemptRepository, SkillRepository
    attempt = await LearningAttemptRepository(session).get_by_id(UUID(request.attempt_id))
    if not attempt:
        raise HTTPException(status_code=404, detail="Attempt not found")
    if str(attempt.user_id) != str(uid):
        raise HTTPException(status_code=403, detail="Attempt belongs to another user")
    skill = await SkillRepository(session).get_by_id(attempt.skill_id) if attempt.skill_id else None
    if not skill or request.skill_id not in (str(skill.id), skill.name):
        raise HTTPException(status_code=400, detail="Attempt skill mismatch")
    subject = skill.name.split(".", 1)[0]
    subject = {"coding": "programming", "quant": "aptitude", "logical_reasoning": "reasoning"}.get(subject, subject)
    score = float(attempt.score)
    passed = attempt.passed
    metadata = attempt.attempt_metadata or {}
    error_message = str(metadata.get("error_message") or "")

    diagnosis_codes: List[str] = []
    if not passed:
        if error_message:
            if "index" in error_message.lower() and ("out of range" in error_message.lower()
                                                    or "out of bounds" in error_message.lower()):
                diagnosis_codes.append(IMPLEMENTATION_ERROR)
            elif "None" in error_message or "null" in error_message.lower():
                diagnosis_codes.append(IMPLEMENTATION_ERROR)
            elif "syntax" in error_message.lower():
                diagnosis_codes.append(IMPLEMENTATION_ERROR)
            else:
                diagnosis_codes.append(IMPLEMENTATION_ERROR)
        elif score < 5:
            diagnosis_codes.append(CONCEPT_GAP)
        elif score < 7:
            diagnosis_codes.append(CARELESS_ERROR)

    matches = diagnose_misconceptions(
        diagnosis_codes,
        {"error_message": error_message, "score": score, "passed": passed},
        subject,
    )

    return {
        "user_id": str(uid),
        "skill_id": request.skill_id,
        "attempt_id": request.attempt_id,
        "diagnosis_codes": diagnosis_codes,
        "matches": matches,
        "count": len(matches),
        "evidence_source": "server_attempt_read",
        "persisted": False,
        "subject": subject,
    }


@router.post("/repair-plan")
async def create_repair_plan(
    request: RepairPlanRequest,
    user=Depends(get_current_user),
):
    """Build a repair plan for a confirmed misconception.

    Steps: identify → select_repair → assist → apply_independently →
    verify → schedule_retrieval.
    """
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")
    if request.user_id != str(uid):
        raise HTTPException(status_code=403, detail="Cannot create repair plan for another user")

    misconception = MISCONCEPTIONS.get(request.misconception_code)
    if not misconception:
        raise HTTPException(status_code=404, detail="Misconception not found")

    misconception_dict = {
        "misconception_id": misconception.id,
        "name": misconception.name,
        "confidence": 0.0,
        "repair_activity": misconception.repair_activity,
        "unfamiliar_retest": misconception.unfamiliar_retest,
        "resolution_criteria": misconception.resolution_criteria,
    }

    steps = build_repair_plan(misconception_dict, request.student_context)
    return {
        "user_id": str(uid),
        "misconception_id": request.misconception_code,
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


@router.post("/verify-resolution")
async def verify_resolution(
    user_id: str,
    skill_id: str,
    misconception_code: str,
    retest_passed: bool,
    retest_unassisted: bool = True,
    user=Depends(get_current_user),
):
    """Verify whether a misconception is resolved.

    Requires independent (unassisted) success on an unfamiliar retest.
    Assisted success does NOT count as resolution.
    """
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")
    if user_id != str(uid):
        raise HTTPException(status_code=403, detail="Cannot verify for another user")

    misconception = MISCONCEPTIONS.get(misconception_code)
    if not misconception:
        raise HTTPException(status_code=404, detail="Misconception not found")

    # Legacy clients supply booleans, not an authoritative retest identity.
    # Never claim resolution from these assertions. Keep the response shape
    # compatible while the server-owned retest verification is integrated.
    return {
        "user_id": str(uid),
        "skill_id": skill_id,
        "misconception_code": misconception_code,
        "resolved": False,
        "reason": "Server-verified independent retest evidence is required.",
        "state": "retest_required",
    }


@router.get("/list")
async def list_user_misconceptions(user=Depends(get_current_user)):
    """List all canonical misconception models."""
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    models = [
        {
            "id": m.id,
            "subject": m.subject,
            "name": m.name,
            "description": m.description,
        }
        for m in MISCONCEPTIONS.values()
    ]
    return {
        "user_id": str(uid),
        "misconceptions": models,
        "count": len(models),
    }


@router.get("/states")
async def list_misconception_states():
    """List all misconception evidence states."""
    return {
        "states": [
            {"id": "possible", "label": "Possible"},
            {"id": "supporting", "label": "Supporting Evidence"},
            {"id": "conflicting", "label": "Conflicting Evidence"},
            {"id": "confirmed", "label": "Confirmed"},
            {"id": "repair_in_progress", "label": "Repair In Progress"},
            {"id": "retest_required", "label": "Retest Required"},
            {"id": "resolved", "label": "Resolved"},
        ],
    }
