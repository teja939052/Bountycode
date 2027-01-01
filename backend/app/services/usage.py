"""Monthly feature usage on the existing PostgreSQL user record.

Existing counter columns remain authoritative. Other feature counters use a
namespaced entry in the existing JSONB usage map, not nonexistent attributes.
Every mutation locks the user row and commits before returning.
"""
from datetime import datetime, timezone
from uuid import UUID
from sqlalchemy import select
from app.database import get_session_factory
from app.models.identity import User
from app.config import get_settings

settings = get_settings()
_COUNTERS = {
    "interview": "interviews_used", "resume": "resumes_used",
    "aptitude": "aptitude_used", "company_mock": "company_mocks_used",
    "predictor": "predictions_used", "question_bank": "question_bank_used",
    "interview_booking": "interview_bookings_used", "streak_repair": "streak_repairs_used",
}
_COLUMNS = {"interviews_used", "resumes_used", "aptitude_used"}
_KEY = "monthly_feature_usage_v1"

def _limits():
    return {
        "interview": settings.FREE_TIER_INTERVIEW_LIMIT,
        "resume": settings.FREE_TIER_RESUME_LIMIT,
        "aptitude": getattr(settings, "FREE_TIER_APTITUDE_LIMIT", 5),
        "company_mock": getattr(settings, "FREE_TIER_COMPANY_MOCK_LIMIT", 1),
        "predictor": getattr(settings, "FREE_TIER_PREDICTOR_LIMIT", 3),
        "question_bank": getattr(settings, "FREE_TIER_QUESTION_BANK_LIMIT", 5),
        "interview_booking": getattr(settings, "FREE_TIER_INTERVIEW_BOOKING_LIMIT", 3),
        "streak_repair": getattr(settings, "FREE_TIER_STREAK_REPAIRS", 1),
    }

def _premium(user):
    return user.plan in {"pro", "lifetime"}

def _uid(value):
    return UUID(str(value.get("id") if isinstance(value, dict) else value))

def _extra(user):
    return dict((user.daily_usage or {}).get(_KEY) or {})

def _count(user, key):
    value = getattr(user, key, 0) if key in _COLUMNS else _extra(user).get(key, 0)
    return max(0, value) if type(value) is int else 0

def _reset(user, now):
    if _premium(user):
        return False
    last = user.monthly_reset_date
    if last is None:
        user.monthly_reset_date = now
        return True
    if last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)
    last = last.astimezone(timezone.utc)
    if (last.year, last.month) < (now.year, now.month):
        for key in _COLUMNS:
            setattr(user, key, 0)
        user.daily_usage = {**(user.daily_usage or {}), _KEY: {}}
        user.monthly_reset_date = now
        return True
    return False

def _stats(user):
    result = {"plan": user.plan, "monthly_reset_date": user.monthly_reset_date}
    for feature, key in _COUNTERS.items():
        result[key] = _count(user, key)
        result[key.removesuffix("_used") + "_limit"] = "unlimited" if _premium(user) else _limits()[feature]
    return result

async def _locked(session, user_id):
    try:
        uid = _uid(user_id)
    except (ValueError, TypeError, AttributeError):
        return None
    return (await session.execute(select(User).where(User.id == uid).with_for_update().execution_options(populate_existing=True))).scalar_one_or_none()

async def check_and_reset_monthly_usage(user_id):
    async with get_session_factory()() as session:
        user = await _locked(session, user_id)
        if user is None:
            return None
        _reset(user, datetime.now(timezone.utc))
        result = {**(user_id if isinstance(user_id, dict) else {}), "id": str(user.id), **_stats(user)}
        await session.commit()
        return result

async def get_usage_stats(user_id):
    result = await check_and_reset_monthly_usage(user_id)
    if result is None:
        raise ValueError("User not found")
    return {key: value for key, value in result.items()
            if key == "plan" or key.endswith(("_used", "_limit"))}

async def can_use_feature(user_id, feature):
    if feature not in _COUNTERS:
        return False, "Unknown feature"
    async with get_session_factory()() as session:
        user = await _locked(session, user_id)
        if user is None:
            return False, "User not found"
        _reset(user, datetime.now(timezone.utc))
        allowed = _premium(user) or _count(user, _COUNTERS[feature]) < _limits()[feature]
        await session.commit()
        return allowed, "" if allowed else f"Free tier limit reached for {feature}."

async def mark_feature_used(user_id, feature):
    if feature not in _COUNTERS:
        raise ValueError("Unknown feature")
    async with get_session_factory()() as session:
        user = await _locked(session, user_id)
        if user is None:
            raise ValueError("User not found")
        _reset(user, datetime.now(timezone.utc))
        if not _premium(user):
            key = _COUNTERS[feature]
            if key in _COLUMNS:
                setattr(user, key, _count(user, key) + 1)
            else:
                user.daily_usage = {**(user.daily_usage or {}), _KEY: {**_extra(user), key: _count(user, key) + 1}}
        await session.commit()


async def consume_feature_in_transaction(session, user_id, feature):
    """Atomically check and consume a feature in the caller's transaction.

    A failed downstream write must roll back both the feature counter and
    activity. Never rely on cached authentication plan/counter fields.
    """
    if feature not in _COUNTERS:
        return False, "Unknown feature"
    user = await _locked(session, user_id)
    if user is None:
        return False, "User not found"
    _reset(user, datetime.now(timezone.utc))
    if _premium(user):
        return True, ""
    key = _COUNTERS[feature]
    count = _count(user, key)
    if count >= _limits()[feature]:
        return False, f"Free tier limit reached for {feature}."
    if key in _COLUMNS:
        setattr(user, key, count + 1)
    else:
        user.daily_usage = {**(user.daily_usage or {}), _KEY: {**_extra(user), key: count + 1}}
    await session.flush()
    return True, ""
