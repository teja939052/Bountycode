"""Invoice generation — PostgreSQL-backed, no MongoDB."""

from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.middleware.auth import get_current_user
from app.services.invoice import InvoiceService
from app.services.email import send_email, limit_reached_email
from app.config import get_settings

router = APIRouter(prefix="/api/v1/invoices", tags=["invoices"])
invoice_service = InvoiceService()


class GenerateInvoiceRequest(BaseModel):
    plan: str
    amount: float
    currency: str = "USD"
    transaction_id: Optional[str] = None


@router.post("/generate")
async def generate_invoice(req: GenerateInvoiceRequest, user=Depends(get_current_user)):
    """Never issue payment invoices from user-supplied amount or transaction IDs.

    Invoice creation is allowed only after a trusted processor confirms the
    payment and the server looks up its canonical amount and entitlement.
    """
    raise HTTPException(403, "Invoices require a verified payment record")


@router.post("/usage/stats")
async def usage_stats_endpoint(user=Depends(get_current_user)):
    """Get user usage statistics for tier gating."""
    async with get_session() as session:
        from app.services.usage import get_usage_stats
        stats = await get_usage_stats(user["id"])
    return {"success": True, "data": stats}


@router.post("/plan/upgrade")
async def upgrade_plan(payload: dict, user=Depends(get_current_user)):
    """Compatibility endpoint: payments must be verified server-side."""
    raise HTTPException(403, "Paid access requires a verified payment; direct upgrades are disabled")
