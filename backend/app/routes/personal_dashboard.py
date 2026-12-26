"""Personal dashboard routes — PostgreSQL-backed, no MongoDB."""
from fastapi import APIRouter, Depends, HTTPException
from app.middleware.auth import get_current_user

router = APIRouter(prefix="/api/v1/personal-dashboard", tags=["personal-dashboard"])


@router.get("/overview")
async def get_personal_dashboard(user=Depends(get_current_user)):
    """Return the authenticated user's explainable canonical student state."""
    from app.services.student_state import build_student_state

    try:
        return await build_student_state(user["id"])
    except ValueError as exc:
        if str(exc) == "user_not_found":
            raise HTTPException(status_code=404, detail="User not found")
        raise
