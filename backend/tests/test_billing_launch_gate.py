import pytest
from fastapi import HTTPException
from app.routes import billing

@pytest.mark.asyncio
async def test_paid_access_requires_verified_payment():
    with pytest.raises(HTTPException) as err:
        await billing.upgrade_plan({"plan":"pro"}, {"id":"student"})
    assert err.value.status_code==403
    with pytest.raises(HTTPException) as err:
        await billing.record_revenue_event_endpoint({"amount":99}, {"id":"student"})
    assert err.value.status_code==403

@pytest.mark.asyncio
async def test_checkout_fails_closed():
    assert (await billing.checkout_status())["enabled"] is False
    with pytest.raises(HTTPException) as err:
        await billing.legacy_checkout({"id":"student"})
    assert err.value.status_code==503
    with pytest.raises(HTTPException) as err:
        await billing.create_payment_intent(billing.CreatePaymentIntent(plan="pro",payment_method_id="fake"),{"id":"student"})
    assert err.value.status_code==503
