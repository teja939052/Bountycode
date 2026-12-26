from types import SimpleNamespace
from unittest.mock import AsyncMock
import asyncio
import hashlib
import hmac
import json
import pytest
from fastapi import HTTPException
from app.services import razorpay_sandbox as r


def settings(**patch):
    return SimpleNamespace(**{**dict(APP_ENVIRONMENT="staging", RAZORPAY_MODE="test", RAZORPAY_KEY_ID="rzp_test_example", RAZORPAY_KEY_SECRET="test-secret", RAZORPAY_WEBHOOK_SECRET="webhook-secret"), **patch})


def sign(secret, data):
    return hmac.new(secret.encode(), data, hashlib.sha256).hexdigest()


def order(**patch):
    return {**dict(id="order_abc", amount=9900, currency="INR", status="paid", amount_paid=9900, amount_due=0, notes={"purpose":r.PURPOSE,"owner":"u1"}), **patch}


def payment(**patch):
    return {**dict(id="pay_abc", order_id="order_abc", status="captured", captured=True, amount=9900, currency="INR", amount_refunded=0), **patch}


@pytest.mark.parametrize("patch", [{"APP_ENVIRONMENT":"production"},{"RAZORPAY_MODE":"live"},{"RAZORPAY_KEY_ID":"rzp_live_example"},{"RAZORPAY_KEY_SECRET":""}])
def test_gate(patch):
    with pytest.raises(HTTPException) as e:
        r.require_sandbox(settings(**patch))
    assert e.value.status_code == 503


def test_create_order(monkeypatch):
    fake=AsyncMock(return_value=order(status="created"))
    monkeypatch.setattr(r,"provider",fake)
    result=asyncio.run(r.create_order(settings(),"u1"))
    assert result["amount"]==9900 and result["entitlement_granted"] is False
    assert fake.call_args.args[3]["partial_payment"] is False
    assert fake.call_args.args[3]["notes"]["owner"]=="u1"


def test_valid_checkout(monkeypatch):
    monkeypatch.setattr(r,"provider",AsyncMock(side_effect=[order(),order(),payment()]))
    result=asyncio.run(r.verify_checkout(settings(),"u1","order_abc","pay_abc",sign("test-secret",b"order_abc|pay_abc")))
    assert result["verified"] is True and result["entitlement_granted"] is False and result["revenue_recorded"] is False


@pytest.mark.parametrize("p", [payment(status="authorized"),payment(amount=1),payment(currency="USD"),payment(order_id="order_wrong"),payment(amount_refunded=1),payment(captured=False)])
def test_bad_payment(monkeypatch,p):
    monkeypatch.setattr(r,"provider",AsyncMock(side_effect=[order(),p]))
    with pytest.raises(HTTPException) as e:
        asyncio.run(r.captured(settings(),"order_abc","pay_abc","u1"))
    assert e.value.status_code==409


def test_wrong_owner(monkeypatch):
    fake=AsyncMock(return_value=order())
    monkeypatch.setattr(r,"provider",fake)
    with pytest.raises(HTTPException) as e:
        asyncio.run(r.verify_checkout(settings(),"u2","order_abc","pay_abc",sign("test-secret",b"order_abc|pay_abc")))
    assert e.value.status_code==409 and fake.await_count==1


def test_invalid_signature(monkeypatch):
    fake=AsyncMock(return_value=order())
    monkeypatch.setattr(r,"provider",fake)
    with pytest.raises(HTTPException) as e:
        asyncio.run(r.verify_checkout(settings(),"u1","order_abc","pay_abc","0"*64))
    assert e.value.status_code==401 and fake.await_count==1


def test_webhook_replay(monkeypatch):
    monkeypatch.setattr(r,"provider",AsyncMock(side_effect=[order(),payment(),order(),payment()]))
    raw=json.dumps({"event":"payment.captured","payload":{"payment":{"entity":{"id":"pay_abc","order_id":"order_abc"}}}}).encode()
    signature=sign("webhook-secret",raw)
    first=asyncio.run(r.verify_webhook(settings(),raw,signature))
    second=asyncio.run(r.verify_webhook(settings(),raw,signature))
    assert first==second and first["entitlement_granted"] is False
    with pytest.raises(HTTPException) as e:
        asyncio.run(r.verify_webhook(settings(),raw+b" ",signature))
    assert e.value.status_code==401


def test_unrelated_event_is_ignored():
    raw=b'{"event":"payment.authorized"}'
    assert asyncio.run(r.verify_webhook(settings(),raw,sign("webhook-secret",raw)))["ignored"] is True
