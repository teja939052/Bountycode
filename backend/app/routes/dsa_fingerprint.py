"""DSA fingerprint: a learner can read only their own skill states."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.middleware.auth import get_current_user
from app.database import get_session_no_commit
from app.models.learning import LearnerSkillState

router = APIRouter(prefix="/api/v1/dsa-fingerprint", tags=["dsa-fingerprint"])


@router.get("/{user_id}")
async def get_skill_graph(
    user_id: UUID,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session_no_commit),
):
    """Deny access to another student's progress before querying the database."""
    current_id = UUID(str(user["id"]))
    if user_id != current_id:
        # A 404 avoids exposing whether another student's account exists.
        raise HTTPException(status_code=404, detail="Fingerprint not found")

    result = await session.execute(
        select(LearnerSkillState)
        .where(LearnerSkillState.user_id == current_id)
        .limit(1000)
    )
    return {
        "user_id": str(current_id),
        "skills": [
            {
                "skill_id": str(state.skill_id),
                "score": state.score,
                "level": state.mastery_level,
                "total_attempts": state.total_attempts,
                "last_practiced": state.last_practiced.isoformat()
                if state.last_practiced else None,
            }
            for state in result.scalars().all()
        ],
    }
