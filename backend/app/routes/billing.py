"""Billing and payment processing — PostgreSQL-backed, no MongoDB."""

from datetime import datetime, timedelta
from typing import Optional, List
import json
import httpx
import base64
import uuid
import hashlib
import hmac
from fastapi import APIRouter, Depends, HTTPException, Request, BackgroundTasks
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, func, insert, update, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.middleware.auth import get_current_user
from app.config import get_settings
from app.services.revenue import record_payment, record_revenue_event
from app.services.coupon import validate_coupon
from app.services.invoice import invoice_service
from app.repositories.identity import UserRepository
from app.repositories.operations import BillingRecordRepository
from app.models.identity import User as UserModel
from app.models.coupon import Coupon
from app.models.operations import BillingRecord
from app.services.response_cache import invalidate_questions_cache

router = APIRouter(prefix="/api/v1/billing", tags=["billing"])
settings = get_settings()

FRONTEND_URL = settings.CORS_ORIGINS.split(",")[0].strip() if settings.CORS_ORIGINS else "http://localhost:5173"

PAYPAL_BASE = "https://api-m.sandbox.paypal.com" if settings.PAYPAL_MODE == "sandbox" else "https://api-m.paypal.com"


# ── Pricing ────────────────────────────────────────────────────────────────

PRICING = {
    "monthly": {"pro": 29, "lifetime": 399},
    "yearly": {"pro": 299, "lifetime": 999},
    "team": {"monthly": 49, "yearly": 499, "per_seat_monthly": 49},
    "enterprise": "custom",
}


# ── Models & Repos ───────────────────────────────────────────────────────

async def _get_user_repo(session: AsyncSession) -> UserRepository:
    return UserRepository(session)


async def _get_billing_repo(session: AsyncSession) -> BillingRecordRepository:
    return BillingRecordRepository(session)


# ── Customer Portal ────────────────────────────────────────────────────────

@router.get("/customer-portal")
async def customer_portal(user=Depends(get_current_user), session: AsyncSession=Depends(get_session)):
    account = await UserRepository(session).get_by_id(uuid.UUID(str(user["id"])))
    if account is None:
        raise HTTPException(404, "User not found")
    from app.services.usage import get_usage_stats
    return {"success": True, "data": {"user": {"id": str(account.id), "name": account.name, "email": account.email, "plan": account.plan},
            "usage": await get_usage_stats(str(account.id)), "plan_options": [], "checkout_enabled": False}}


# ── Coupon routes ──────────────────────────────────────────────────────────

class CouponValidate(BaseModel):
    code: str = Field(min_length=1, max_length=50)


@router.post("/coupon/validate")
async def validate_coupon_endpoint(payload: CouponValidate, user=Depends(get_current_user)):
    """Validate a coupon code for a user."""
    checkout_unavailable()


@router.post("/coupon/apply")
async def apply_coupon_endpoint(payload: CouponValidate, user=Depends(get_current_user)):
    """Apply a coupon to the user's account."""
    checkout_unavailable()


# ── Payment routes ─────────────────────────────────────────────────────────

class CreatePaymentIntent(BaseModel):
    plan: str = Field(min_length=1)
    payment_method_id: str = Field(min_length=1)


def checkout_unavailable():
    raise HTTPException(503, "Paid checkout is not enabled until payment and entitlement verification is complete")


@router.get("/checkout-status")
async def checkout_status():
    return {"enabled": False, "reason": "Paid checkout is not yet available. No payment is required to browse free preparation."}


@router.post("/create-payment-intent")
async def create_payment_intent(payload: CreatePaymentIntent, user=Depends(get_current_user)):
    checkout_unavailable()


# Preserve legacy client URLs, but never redirect or record a payment that did not happen.
@router.post("/checkout")
@router.post("/checkout/lifetime")
@router.post("/checkout/yearly")
@router.post("/checkout/team")
@router.post("/checkout/enterprise")
@router.post("/checkout/stripe")
@router.post("/capture")
async def legacy_checkout(user=Depends(get_current_user)):
    checkout_unavailable()


# ── Revenue tracking ──────────────────────────────────────────────────────

@router.post("/revenue-event")
async def record_revenue_event_endpoint(payload: dict, user=Depends(get_current_user)):
    raise HTTPException(403, "Revenue is recorded only by a verified payment processor")


# ── Usage stats ──────────────────────────────────────────────────────────

@router.get("/usage/stats")
async def usage_stats_endpoint(user=Depends(get_current_user)):
    from app.services.usage import get_usage_stats
    return {"success": True, "data": await get_usage_stats(user["id"])}


# ── Plan management ──────────────────────────────────────────────────────

@router.post("/plan/upgrade")
async def upgrade_plan(payload: dict, user=Depends(get_current_user)):
    raise HTTPException(403, "Paid access requires a verified payment; direct upgrades are disabled")


# ── Trial routes ─────────────────────────────────────────────────────────

@router.post("/trial/start")
async def start_trial_endpoint(user=Depends(get_current_user)):
    checkout_unavailable()


@router.post("/trial/check")
async def check_trial(user=Depends(get_current_user)):
    """Check trial status."""
    return {"success": True, "data": {"available": False, "active": False, "plan": user.get("plan","free")}}

# Sandbox-only admin integration; no production entitlement or revenue writes.
from app.middleware.auth import require_admin
from app.services import razorpay_sandbox

class SandboxVerification(BaseModel):
    order_id: str = Field(min_length=7,max_length=86)
    payment_id: str = Field(min_length=5,max_length=84)
    signature: str = Field(min_length=64,max_length=64)

@router.post("/sandbox/razorpay/order")
async def razorpay_test_order(admin=Depends(require_admin)):
    return await razorpay_sandbox.create_order(settings,admin["id"])

@router.post("/sandbox/razorpay/verify")
async def razorpay_test_verify(req: SandboxVerification,admin=Depends(require_admin)):
    return await razorpay_sandbox.verify_checkout(settings,admin["id"],req.order_id,req.payment_id,req.signature)

@router.post("/sandbox/razorpay/webhook")
async def razorpay_test_webhook(request: Request):
    razorpay_sandbox.require_sandbox(settings)
    body=bytearray()
    async for chunk in request.stream():
        if len(body)+len(chunk)>65536:
            raise HTTPException(413,"Webhook too large")
        body.extend(chunk)
    return await razorpay_sandbox.verify_webhook(settings,bytes(body),request.headers.get("X-Razorpay-Signature",""))
