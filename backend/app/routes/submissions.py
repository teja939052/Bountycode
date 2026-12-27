"""Compatibility adapters over the canonical PostgreSQL coding flow.

Question content and grading stay in the released question route/service. This
module only exposes the legacy submission-history URLs still used by the
compiler page and generated clients.
"""
from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.database import get_session
from app.middleware.auth import get_current_user
from app.repositories.assessments import CodingSubmissionRepository
from app.services.coding_submission import CodingSubmissionService

router = APIRouter(prefix="/api/v1/submissions", tags=["submissions"])


class LegacySubmitCode(BaseModel):
    code: str = Field(min_length=1, max_length=120000)
    language: str = Field(min_length=1, max_length=32)
    idempotency_key: Optional[str] = Field(default=None, max_length=255)


def _dto(submission) -> dict:
    evidence = submission.execution_result or {}
    return {
        "id": str(submission.id),
        "submission_id": str(submission.id),
        "question_id": submission.question_id,
        "language": submission.language,
        "status": submission.status,
        "solved": submission.status == "accepted" or evidence.get("all_passed") is True,
        "passed": evidence.get("all_passed", False),
        "all_passed": evidence.get("all_passed", False),
        "passed_count": evidence.get("passed_count", 0),
        "total_count": evidence.get("total_count", 0),
        "score": submission.score,
        "execution_state": evidence.get(
            "execution_state", "pending" if submission.status == "pending" else "completed"
        ),
        "grading_valid": evidence.get("grading_valid"),
        "contract": evidence.get("contract"),
        "results": evidence.get("results", []),
        "created_at": submission.submitted_at.isoformat() if submission.submitted_at else None,
    }


@router.post("/{question_id}/submit")
async def submit_legacy_code(
    question_id: str,
    payload: LegacySubmitCode,
    user=Depends(get_current_user),
    session=Depends(get_session),
):
    result = await CodingSubmissionService(session).submit(
        user_id=str(user["id"]),
        question_id=question_id,
        code=payload.code,
        language=payload.language,
        idempotency_key=payload.idempotency_key,
    )
    await session.commit()
    return result


@router.get("/history")
async def list_submission_history(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user=Depends(get_current_user),
    session=Depends(get_session),
):
    rows = await CodingSubmissionRepository(session).list_by_user(
        UUID(str(user["id"])), limit=limit, offset=offset
    )
    return {"submissions": [_dto(row) for row in rows], "limit": limit, "offset": offset}


@router.get("/problem/{question_id}")
async def list_problem_submissions(
    question_id: str,
    limit: int = Query(10, ge=1, le=100),
    user=Depends(get_current_user),
    session=Depends(get_session),
):
    rows = await CodingSubmissionRepository(session).list_by_user_and_question(
        UUID(str(user["id"])), question_id
    )
    return [_dto(row) for row in rows[:limit]]


@router.get("/status/{question_id}")
async def solved_status(
    question_id: str,
    user=Depends(get_current_user),
    session=Depends(get_session),
):
    rows = await CodingSubmissionRepository(session).list_by_user_and_question(
        UUID(str(user["id"])), question_id
    )
    return {"question_id": question_id, "solved": any(row.status == "accepted" for row in rows)}


@router.get("/solved")
async def solved_problems(
    limit: int = Query(100, ge=1, le=500),
    user=Depends(get_current_user),
    session=Depends(get_session),
):
    rows = await CodingSubmissionRepository(session).list_by_user(UUID(str(user["id"])), limit=500)
    solved = []
    seen = set()
    for row in rows:
        if row.status == "accepted" and row.question_id not in seen:
            seen.add(row.question_id)
            solved.append({"question_id": row.question_id, "solved": True, "score": row.score})
            if len(solved) >= limit:
                break
    return {"problems": solved, "total": len(solved)}


@router.get("/stats")
async def submission_stats(
    user=Depends(get_current_user),
    session=Depends(get_session),
):
    rows = await CodingSubmissionRepository(session).list_by_user(UUID(str(user["id"])), limit=500)
    accepted = sum(1 for row in rows if row.status == "accepted")
    unique_solved = len({row.question_id for row in rows if row.status == "accepted"})
    return {
        "total_submissions": len(rows),
        "accepted_submissions": accepted,
        "solved_problems": unique_solved,
        "success_rate": round(accepted / len(rows) * 100, 2) if rows else 0,
    }
