"""SDE diagnostic routes — PostgreSQL-backed, no MongoDB."""
from fastapi import APIRouter, Depends, HTTPException
from app.middleware.auth import get_current_user
from app.database import get_session

router = APIRouter(prefix="/api/v1/sde-diagnostic", tags=["sde-diagnostic"])
BLOCKED = "The legacy SDE diagnostic has no reviewed question set or persisted grader."


@router.get("/assessment")
async def get_sde_diagnostic(user=Depends(get_current_user)):
    """Fail closed rather than presenting an empty diagnostic as available."""
    raise HTTPException(status_code=503, detail=BLOCKED)


@router.post("/assessment/submit")
async def submit_sde_diagnostic(
    answers: dict,
    user=Depends(get_current_user),
):
    """Do not acknowledge or score submissions without an owned session."""
    raise HTTPException(status_code=503, detail=BLOCKED)
