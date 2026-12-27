"""Admin-only Razorpay sandbox verification. No billing or entitlement writes."""
import hashlib
import hmac
import json
import re
from uuid import uuid4

import httpx
from fastapi import HTTPException

AMOUNT = 9900
CURRENCY = "INR"
PURPOSE = "bountycode_pro_monthly_test"
BASE = "https://api.razorpay.com/v1"


def require_sandbox(settings):
    if (settings.APP_ENVIRONMENT.lower() not in {"development", "test", "staging"}
            or settings.RAZORPAY_MODE != "test"
            or not settings.RAZORPAY_KEY_ID.startswith("rzp_test_")
            or not settings.RAZORPAY_KEY_SECRET):
        raise HTTPException(503, "Razorpay sandbox is unavailable")


def identifier(value, prefix):
    if not isinstance(value, str) or not re.fullmatch(prefix + r"[A-Za-z0-9]{1,80}", value):
        raise HTTPException(422, "Invalid provider identifier")
    return value


def verify_signature(secret, raw, signature):
    expected = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    if not isinstance(signature, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", signature) or not hmac.compare_digest(expected, signature.lower()):
        raise HTTPException(401, "Invalid Razorpay signature")


async def provider(settings, method, path, body=None):
    require_sandbox(settings)
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=False, auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)) as client:
            response = await client.request(method, BASE + path, json=body)
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise ValueError("Invalid provider response")
            return payload
    except (httpx.HTTPError, ValueError):
        raise HTTPException(502, "Razorpay sandbox request failed") from None


def validate_order(order, owner=None):
    notes = order.get("notes")
    if (not isinstance(notes, dict) or notes.get("purpose") != PURPOSE
            or not isinstance(notes.get("owner"), str) or not notes["owner"]
            or (owner is not None and notes["owner"] != str(owner))
            or order.get("amount") != AMOUNT or order.get("currency") != CURRENCY):
        raise HTTPException(409, "Order does not match the sandbox purchase")


async def create_order(settings, owner):
    require_sandbox(settings)
    order = await provider(settings, "POST", "/orders", {
        "amount": AMOUNT, "currency": CURRENCY, "receipt": "bc_test_" + uuid4().hex,
        "partial_payment": False, "notes": {"purpose": PURPOSE, "owner": str(owner)},
    })
    validate_order(order, owner)
    if order.get("status") != "created":
        raise HTTPException(502, "Unexpected sandbox order state")
    return {"mode": "test", "key_id": settings.RAZORPAY_KEY_ID,
            "order_id": identifier(order.get("id"), "order_"), "amount": AMOUNT,
            "currency": CURRENCY, "entitlement_granted": False}


async def captured(settings, order_id, payment_id, owner=None):
    order_id = identifier(order_id, "order_")
    payment_id = identifier(payment_id, "pay_")
    order = await provider(settings, "GET", "/orders/" + order_id)
    validate_order(order, owner)
    payment = await provider(settings, "GET", "/payments/" + payment_id)
    if (order.get("id") != order_id or order.get("status") != "paid"
            or order.get("amount_paid") != AMOUNT or order.get("amount_due") != 0
            or payment.get("id") != payment_id or payment.get("order_id") != order_id
            or payment.get("status") != "captured" or payment.get("captured") is not True
            or payment.get("amount") != AMOUNT or payment.get("currency") != CURRENCY
            or payment.get("amount_refunded") != 0):
        raise HTTPException(409, "Sandbox payment is not fully captured and unrefunded")
    return {"mode": "test", "order_id": order_id, "payment_id": payment_id,
            "verified": True, "entitlement_granted": False, "revenue_recorded": False}


async def verify_checkout(settings, owner, order_id, payment_id, signature):
    require_sandbox(settings)
    order_id = identifier(order_id, "order_")
    payment_id = identifier(payment_id, "pay_")
    # Check provider-owned order metadata before using the ID in the signature.
    order = await provider(settings, "GET", "/orders/" + order_id)
    validate_order(order, owner)
    if order.get("id") != order_id:
        raise HTTPException(409, "Order identity mismatch")
    verify_signature(settings.RAZORPAY_KEY_SECRET, (order["id"] + "|" + payment_id).encode(), signature)
    return await captured(settings, order_id, payment_id, owner)


async def verify_webhook(settings, raw, signature):
    require_sandbox(settings)
    if not settings.RAZORPAY_WEBHOOK_SECRET:
        raise HTTPException(503, "Sandbox webhook is unavailable")
    if len(raw) > 65536:
        raise HTTPException(413, "Webhook too large")
    verify_signature(settings.RAZORPAY_WEBHOOK_SECRET, raw, signature)
    try:
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise ValueError()
        if payload.get("event") not in {"payment.captured", "order.paid"}:
            return {"mode": "test", "ignored": True, "entitlement_granted": False}
        payment = payload["payload"]["payment"]["entity"]
        order_id, payment_id = payment["order_id"], payment["id"]
    except (ValueError, TypeError, KeyError):
        raise HTTPException(422, "Invalid sandbox webhook payload") from None
    # Duplicate or out-of-order deliveries cannot mutate any account or revenue.
    return await captured(settings, order_id, payment_id)
