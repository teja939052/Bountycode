"""Misconception and repair routes.

Provides endpoints for diagnosing misconceptions from evidence and
building repair plans. Session 2 owns the diagnosis and repair logic;
Session 1 supplies the educational activities.
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

from app.middleware.auth import get_current_user
from app.services.misconception_intelligence import (
    diagnose_misconceptions,
    build_repair_plan,
    is_misconception_resolved,
    MISCONCEPTIONS,
)

router = APIRouter(prefix="/api/v1/misconception", tags=["misconception"])


class MisconceptionDiagnoseRequest(BaseModel):
    diagnosis_codes: List[str]
    activity_context: Dict[str, Any] = {}
    subject: str


class RepairPlanRequest(BaseModel):
    misconception_id: str
    student_context: Dict[str, Any] = {}


class RepairVerifyRequest(BaseModel):
    misconception_id: str
    repair_evidence: Dict[str, Any]


@router.post("/diagnose")
async def diagnose_misconception(
    request: MisconceptionDiagnoseRequest,
    user=Depends(get_current_user),
):
    """Diagnose likely misconceptions from diagnosis codes and activity context.

    Uses diagnosis codes from the evidence layer as input signals. Requires
    additional evidence to confirm. Never diagnoses from keywords alone.
    """
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    matches = diagnose_misconceptions(
        request.diagnosis_codes,
        request.activity_context,
        request.subject,
    )
    return {
        "user_id": str(uid),
        "subject": request.subject,
        "matches": matches,
        "count": len(matches),
    }


@router.post("/repair-plan")
async def get_repair_plan(
    request: RepairPlanRequest,
    user=Depends(get_current_user),
):
    """Build a repair plan for a diagnosed misconception.

    Steps: identify → select_repair → assist → apply_independently →
    verify → schedule_retrieval.
    """
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    misconception = MISCONCEPTIONS.get(request.misconception_id)
    if not misconception:
        raise HTTPException(status_code=404, detail="Misconception not found")

    misconception_dict = {
        "misconception_id": misconception.id,
        "name": misconception.name,
        "confidence": 1.0,
        "repair_activity": misconception.repair_activity,
        "unfamiliar_retest": misconception.unfamiliar_retest,
        "resolution_criteria": misconception.resolution_criteria,
    }

    steps = build_repair_plan(misconception_dict, request.student_context)
    return {
        "user_id": str(uid),
        "misconception_id": request.misconception_id,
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
    request: RepairVerifyRequest,
    user=Depends(get_current_user),
):
    """Verify whether a misconception is resolved based on repair evidence.

    Requires independent (unassisted) success on an unfamiliar retest.
    Assisted success does NOT count as resolution.
    """
    uid = user.get("id") or user.get("_id")
    if not uid:
        raise HTTPException(status_code=401, detail="Unauthenticated")

    misconception = MISCONCEPTIONS.get(request.misconception_id)
    if not misconception:
        raise HTTPException(status_code=404, detail="Misconception not found")

    resolved = is_misconception_resolved(
        request.repair_evidence,
        misconception.resolution_criteria,
    )
    return {
        "user_id": str(uid),
        "misconception_id": request.misconception_id,
        "resolved": resolved,
        "reason": "Independent unfamiliar retest passed without hints."
        if resolved
        else "Resolution requires independent success on unfamiliar retest without assistance.",
    }


@router.get("/list")
async def list_misconceptions(subject: Optional[str] = None):
    """List all misconception models, optionally filtered by subject."""
    misconceptions = [
        {
            "id": m.id,
            "subject": m.subject,
            "name": m.name,
            "description": m.description,
        }
        for m in MISCONCEPTIONS.values()
        if subject is None or m.subject == subject
    ]
    return {"misconceptions": misconceptions, "count": len(misconceptions)}
