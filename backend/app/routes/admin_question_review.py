"""Founder-only question review workbench.

This is a review hand-off over the versioned question bank.  It does not load
question content from a database, mutate the bank, or promote trust state.
Every decision is delegated to the hash-bound review service and therefore
becomes stale when the reviewed payload changes.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.middleware.auth import require_admin
from app.services.question_review_workbench import (
    CandidateNotFoundError,
    PayloadHashMismatchError,
    ReviewDecisionConflictError,
    get_review_candidate,
    load_workbench,
    record_review_decision,
)


router = APIRouter(prefix="/api/v1/admin/question-review", tags=["admin-question-review"])


def _reviewer_id(admin: dict) -> str:
    """Derive the reviewer identity from the authenticated server user."""

    value = admin.get("id") or admin.get("email") or ""
    return str(value).strip()


@router.get("")
async def list_question_review_candidates(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    domain: Optional[str] = Query(None, max_length=80),
    status: Optional[str] = Query(None, max_length=40),
    admin=Depends(require_admin),
):
    """Return a prioritized, reviewer-safe slice of the quarantined bank."""

    try:
        return load_workbench(limit=limit, offset=offset, domain=domain, status=status)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=f"Question review bank unavailable: {exc}") from exc


@router.get("/{candidate_id}")
async def get_question_review_candidate(candidate_id: str, admin=Depends(require_admin)):
    """Return one exact, hash-bound preview for a human reviewer."""

    try:
        return get_review_candidate(candidate_id)
    except CandidateNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Question review candidate not found") from exc
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=f"Question review bank unavailable: {exc}") from exc


@router.post("/{candidate_id}/decision")
async def decide_question_review(candidate_id: str, body: dict, admin=Depends(require_admin)):
    """Record an explicit human decision without promoting or serving content."""

    decision = str(body.get("decision", "")).strip().lower()
    payload_sha256 = str(body.get("payload_sha256", "")).strip().lower()
    notes = str(body.get("notes", "")).strip()
    if decision not in {"approve", "reject"}:
        raise HTTPException(status_code=400, detail="decision must be approve or reject")
    if not payload_sha256:
        raise HTTPException(status_code=400, detail="payload_sha256 is required")
    if decision == "reject" and not notes:
        raise HTTPException(status_code=400, detail="notes are required when rejecting a question")

    reviewer = _reviewer_id(admin)
    if not reviewer:
        raise HTTPException(status_code=403, detail="Authenticated reviewer identity is required")

    try:
        return record_review_decision(
            candidate_id,
            payload_sha256=payload_sha256,
            decision=decision,
            reviewer_id=reviewer,
            notes=notes,
        )
    except CandidateNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Question review candidate not found") from exc
    except (PayloadHashMismatchError, ReviewDecisionConflictError) as exc:
        message = str(exc)
        raise HTTPException(status_code=409, detail=message) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (FileNotFoundError, OSError) as exc:
        raise HTTPException(status_code=503, detail=f"Question review storage unavailable: {exc}") from exc
