"""Security boundaries for paid entitlements, invoices and cohort membership.

These tests intentionally avoid payment credentials and live student data.
"""
import hashlib
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.routes import invoices, coupon, enterprise
from app.services import trial, supabase_identity
from app.middleware.auth import require_admin


@pytest.mark.asyncio
async def test_invoices_do_not_accept_client_submitted_payment_data():
    request = invoices.GenerateInvoiceRequest(
        plan="lifetime", amount=0, currency="INR", transaction_id="forged"
    )
    with pytest.raises(HTTPException) as exc:
        await invoices.generate_invoice(request, user={"id": str(uuid4())})
    assert exc.value.status_code == 403
    assert "verified payment" in exc.value.detail.lower()


@pytest.mark.asyncio
async def test_legacy_invoice_plan_upgrade_denied():
    with pytest.raises(HTTPException) as exc:
        await invoices.upgrade_plan({"plan": "lifetime"}, user={"id": str(uuid4())})
    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_coupon_apply_does_not_trust_browser_amount():
    data = coupon.ApplyCouponRequest(
        code="FREE_FOREVER", plan="lifetime", amount=0, billing_cycle="yearly"
    )
    with pytest.raises(HTTPException) as exc:
        await coupon.apply_coupon_endpoint(data, user={"id": str(uuid4())})
    assert exc.value.status_code == 503


@pytest.mark.asyncio
async def test_trial_service_cannot_write_arbitrary_paid_plan():
    with pytest.raises(HTTPException) as exc:
        await trial.start_trial(str(uuid4()), plan="lifetime")
    assert exc.value.status_code == 503
    with pytest.raises(HTTPException) as exc:
        await trial.cancel_trial(str(uuid4()))
    assert exc.value.status_code == 503


@pytest.mark.asyncio
async def test_cohort_post_does_not_accept_self_declared_student_ids():
    with pytest.raises(HTTPException) as exc:
        await enterprise.create_cohort(
            name="Unverified", institution="Unknown",
            student_ids=[str(uuid4())], admin={"id": str(uuid4()), "role": "admin"},
        )
    assert exc.value.status_code == 503


@pytest.mark.asyncio
async def test_cohort_progress_requires_verified_learner_membership():
    with pytest.raises(HTTPException) as exc:
        await enterprise.get_cohort_progress(uuid4(), admin={"id": str(uuid4())})
    assert exc.value.status_code == 503


@pytest.mark.asyncio
async def test_admin_gate_never_uses_subscription_plan():
    for user in (
        {"role": "student", "is_admin": False, "plan": "lifetime"},
        {"role": "admin", "is_admin": False, "plan": "pro"},
        {"role": None, "is_admin": True, "plan": "lifetime"},
    ):
        with pytest.raises(HTTPException) as exc:
            await require_admin(user=user)
        assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_expired_token_in_positive_identity_cache_is_rejected(monkeypatch):
    monkeypatch.setattr(supabase_identity.settings, "SUPABASE_AUTH_URL",
                        "https://test.supabase.co")
    monkeypatch.setattr(supabase_identity.settings, "SUPABASE_PUBLISHABLE_KEY",
                        "sb_publishable_test_only")
    bearer = "cached-supabase-bearer"
    identity_key = hashlib.sha256(bearer.encode()).hexdigest()
    supabase_identity._verified_cache[identity_key] = (
        time.monotonic() + 40,
        {"sub": str(uuid4()), "role": "authenticated", "exp": time.time() - 2},
    )
    # Generate a syntactically valid HS256 JWT with the same cache key so
    # the helper may validate the cache entry; the first token's signature
    # has already been checked against GoTrue in production.
    from jose import jwt
    claims = {
        "sub": str(uuid4()), "role": "authenticated",
        "aud": "authenticated", "iss": "https://test.supabase.co/auth/v1",
        "exp": int(time.time()) - 1,
    }
    bearer = jwt.encode(claims, "only-test-secret", algorithm="HS256")
    identity_key = hashlib.sha256(bearer.encode()).hexdigest()
    supabase_identity._verified_cache[identity_key] = (
        time.monotonic() + 40, claims
    )
    with pytest.raises(HTTPException) as exc:
        await supabase_identity.verified_claims(bearer)
    assert exc.value.status_code == 401
    supabase_identity._verified_cache.clear()
