"""PostgreSQL-based gamification service — replaces MongoDB record_practice().

This is the single authoritative writer of XP, coins, stars, streak, badges,
combo, and league state (Gamification Law #1). All writes use SQLAlchemy
AsyncSession on PostgreSQL tables (gamification_profiles, xp_event_ledger).

Database-enforced idempotency: the xp_event_ledger table has a partial unique
index on (user_id, idempotency_key) WHERE idempotency_key IS NOT NULL, which
prevents duplicate XP awards under retries or concurrent requests.

No MongoDB fallback — this is the only XP writer after cutover.
"""

import logging
import math
from datetime import datetime, timezone, date, timedelta
from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func, and_

from app.models.gamification import GamificationProfile, XPEventLedger
from app.models.identity import User
from app.services.gamification_core import normalize_badge_ids
from app.repositories.gamification import (
    GamificationProfileRepository,
    XPEventLedgerRepository,
    BadgeRepository,
    UserBadgeRepository,
    StreakRecordRepository,
)

logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════════════════════
# PURE CALCULATION HELPERS (ported from gamification.py — no DB dependency)
# ══════════════════════════════════════════════════════════════════════════════

XP_BASE = {
    "practice": 10,
    "lesson": 15,
    "question_bank": 10,
    "coding": 20,
    "aptitude": 15,
    "interview": 25,
    "resume": 10,
    "system_design": 30,
    "assignment": 10,
    "daily_challenge": 20,
    "daily_challenge_30day": 15,
    "learning_path": 25,
    "company_track": 20,
}


def _calculate_xp(activity_type: str, score: float) -> int:
    """Base XP for an activity type, scaled by score (0-10)."""
    base = XP_BASE.get(activity_type, 10)
    return int(base * (score / 10.0))


def get_xp_with_multiplier(base_xp: int, streak: int, is_first_today: bool) -> int:
    """Apply streak and first-solve multipliers to base XP."""
    multiplier = 1.0
    if streak >= 7:
        multiplier = 1.5
    elif streak >= 3:
        multiplier = 1.25
    if is_first_today:
        multiplier += 0.5
    return int(base_xp * multiplier)


def calculate_stars(score: float, time_taken: Optional[int] = None) -> int:
    """Calculate stars (1-5) from score and optional time taken."""
    if score >= 9.5:
        return 5
    if score >= 8.0:
        return 4
    if score >= 6.5:
        return 3
    if score >= 5.0:
        return 2
    return 1


def _calculate_level(xp: int) -> int:
    """Calculate level from total XP (sqrt-based progression)."""
    import math
    return max(1, int(math.sqrt(xp / 50)) + 1)


def _league_week_id() -> str:
    """Return the current weekly league week identifier."""
    today = date.today()
    # ISO week-based: Monday start
    monday = today - timedelta(days=today.weekday())
    return monday.isoformat()


# ══════════════════════════════════════════════════════════════════════════════
# POSTGRESQL GAMIFICATION SERVICE
# ══════════════════════════════════════════════════════════════════════════════

class PostgresGamificationService:
    """PostgreSQL-backed gamification operations.

    Single authoritative writer of XP, coins, stars, streak, badges, and
    league state. Uses database-enforced idempotency via xp_event_ledger.
    """

    def __init__(self, session: AsyncSession):
        self.session = session
        self.profile_repo = GamificationProfileRepository(session)
        self.xp_ledger_repo = XPEventLedgerRepository(session)

    # ══════════════════════════════════════════════════════════════════════════
    # PROFILE MANAGEMENT
    # ══════════════════════════════════════════════════════════════════════════

    async def get_or_create_profile(self, user_id: UUID) -> GamificationProfile:
        return await self.profile_repo.get_or_create(user_id)

    async def record_practice(
        self, user_id: UUID, activity_type: str, score: float = 0.0,
        metadata: Optional[dict] = None, role: str = "sde",
        idempotency_key: Optional[str] = None,
    ) -> dict:
        """Apply the existing XP policy to mapped PostgreSQL fields only.

        The caller owns the transaction; the user row serializes concurrent
        reward writes. No reward state is accepted from a student client.
        """
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score) or not 0 <= score <= 10:
            raise ValueError("Reward score must be between 0 and 10")
        user_id = UUID(str(user_id))
        await self.session.execute(select(User.id).where(User.id == user_id).with_for_update())
        metadata = dict(metadata or {})
        if role:
            metadata.setdefault("role", role)
        if idempotency_key:
            existing = await self.xp_ledger_repo.get_by_idempotency_key(user_id, idempotency_key)
            if existing:
                profile = await self.profile_repo.get_by_user_id(user_id)
                return {"xp_gained": 0, "coins_earned": 0, "stars_earned": 0,
                        "new_streak": profile.streak if profile else 0,
                        "new_level": profile.level if profile else 1,
                        "level_up": False, "new_badges": [], "deduplicated": True}

        profile = await self.get_or_create_profile(user_id)
        streak_repo = StreakRecordRepository(self.session)
        streak_record = await streak_repo.get_by_user_id(user_id)
        today = datetime.now(timezone.utc).date()
        last = date.fromisoformat(streak_record.last_practice_date) if streak_record and streak_record.last_practice_date else None
        first_today = last != today
        previous = streak_record.current_streak if streak_record else 0
        streak = previous if last == today else previous + 1 if last == today - timedelta(days=1) else 1
        longest = max(streak, streak_record.longest_streak if streak_record else 0, profile.streak or 0)
        old_level = profile.level
        xp = get_xp_with_multiplier(_calculate_xp(activity_type, score), streak, first_today)
        stars = calculate_stars(score)
        coins = 10 + stars * 5
        profile.xp = (profile.xp or 0) + xp
        profile.diamonds = (profile.diamonds or 0) + xp
        profile.stars = (profile.stars or 0) + stars
        profile.coins = (profile.coins or 0) + coins
        profile.level = _calculate_level(profile.xp)
        profile.streak = streak
        profile.updated_at = datetime.now(timezone.utc)
        await streak_repo.create_or_update(user_id, streak, longest, today.isoformat())

        # Badge criteria are curated server data. Unknown criteria never award.
        badge_repo = BadgeRepository(self.session)
        user_badges = UserBadgeRepository(self.session)
        earned = set(normalize_badge_ids(profile.badges))
        new_badges = []
        for badge in await badge_repo.get_active():
            if badge.badge_id in earned:
                continue
            criteria = badge.criteria or {}
            threshold = criteria.get("min_days")
            qualifies = criteria.get("type") == "first_attempt" or (
                criteria.get("type") == "streak" and type(threshold) is int
                and threshold > 0 and streak >= threshold
            )
            if qualifies:
                await user_badges.award(user_id, badge.badge_id)
                earned.add(badge.badge_id)
                new_badges.append(badge.badge_id)
        profile.badges = sorted(earned)
        if idempotency_key:
            metadata["idempotency_key"] = idempotency_key
        await self.xp_ledger_repo.create(user_id=user_id, activity_type=activity_type,
            score=score, xp_awarded=xp, diamonds_awarded=xp, event_metadata=metadata,
            idempotency_key=idempotency_key, reward_policy_version="2026.2")
        await self.session.flush()
        return {"xp_gained": xp, "coins_earned": coins, "stars_earned": stars,
                "new_streak": streak, "new_level": profile.level, "old_level": old_level,
                "level_up": profile.level != old_level, "is_first_today": first_today,
                "new_badges": new_badges, "deduplicated": False}

    # ══════════════════════════════════════════════════════════════════════════
    # PROFILE RETRIEVAL
    # ══════════════════════════════════════════════════════════════════════════

    async def get_profile(self, user_id: UUID) -> Optional[GamificationProfile]:
        """Get a user's gamification profile."""
        return await self.profile_repo.get_by_user_id(user_id)

    async def get_profile_dict(self, user_id: UUID) -> Optional[dict]:
        """Get a user's gamification profile as a dict."""
        profile = await self.profile_repo.get_by_user_id(user_id)
        if not profile:
            return None
        return {
            "user_id": str(profile.user_id), "xp": profile.xp, "level": profile.level,
            "streak": profile.streak, "coins": profile.coins, "stars": profile.stars,
            "diamonds": profile.diamonds, "badges": normalize_badge_ids(profile.badges),
            "created_at": profile.created_at.isoformat() if profile.created_at else None,
            "updated_at": profile.updated_at.isoformat() if profile.updated_at else None,
        }


async def record_practice(
    session: AsyncSession,
    user_id: str,
    activity_type: str,
    score: float = 0.0,
    metadata: Optional[dict] = None,
    role: str = "sde",
    idempotency_key: Optional[str] = None,
) -> dict:
    """Module-level convenience wrapper for PostgresGamificationService.record_practice.

    Accepts user_id as a string (UUID) and creates a service instance internally.
    Callers should pass a SQLAlchemy AsyncSession.
    """
    service = PostgresGamificationService(session)
    return await service.record_practice(
        UUID(user_id), activity_type, score, metadata, role, idempotency_key
    )
