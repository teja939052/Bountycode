from fastapi import APIRouter, Depends, HTTPException
from app.middleware.auth import get_current_user

router=APIRouter(prefix="/api/v1/trial",tags=["trial"])

@router.post("/start")
async def start_user_trial(user=Depends(get_current_user)):
    raise HTTPException(503,"New paid-tier trials are not enabled")

@router.get("/status")
async def get_trial_status(user=Depends(get_current_user)):
    return {"active":False,"trial_active":False,"available":False,"plan":user.get("plan","free")}

@router.post("/cancel")
async def cancel_user_trial(user=Depends(get_current_user)):
    raise HTTPException(409,"Trial changes are not enabled; existing account access is unchanged")
