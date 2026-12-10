"""Enterprise cohorts — conservative, permission-checked API.

Student cohort membership is not available for arbitrary assignment.
It must be backed by verified institution/learner consent before enabling.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session_no_commit
from app.middleware.auth import require_admin
from app.models.enterprise import Cohort

router = APIRouter(prefix="/api/v1/enterprise", tags=["enterprise"])


@router.post("/cohorts")
async def create_cohort(
    name: str,
    institution: str,
    student_ids: list[str] | None = None,
    admin=Depends(require_admin),
):
    """Fail closed: self-declared student lists are not verified memberships."""
    raise HTTPException(
        status_code=503,
        detail="Enterprise cohort creation is unavailable until consent and membership verification are implemented",
    )


@router.get("/cohorts")
async def list_cohorts(
    admin=Depends(require_admin),
    session: AsyncSession = Depends(get_session_no_commit),
):
    """List only cohorts owned by the authenticated administrator."""
    owner_id = UUID(str(admin["id"]))
    result = await session.execute(
        select(Cohort.id, Cohort.name, Cohort.institution, Cohort.created_at)
        .where(Cohort.admin_id == owner_id)
        .order_by(Cohort.created_at.desc())
        .limit(100)
    )
    return {
        "cohorts": [
            {"cohort_id": str(row.id), "name": row.name,
             "institution": row.institution, "created_at": row.created_at}
            for row in result.all()
        ]
    }


@router.get("/cohorts/{cohort_id}/progress")
async def get_cohort_progress(cohort_id: UUID, admin=Depends(require_admin)):
    """Deny arbitrary requests for another learner's scores or identifiers."""
    raise HTTPException(
        status_code=503,
        detail="Cohort progress access requires verified learner membership and is not yet enabled",
    )
