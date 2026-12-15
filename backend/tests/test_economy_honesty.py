"""Economy honesty: tripwire + normalization + weekly reset + ledger + badges.

LAW: record_practice is the only writer of reward fields. These tests pin
that law, the score contract, and the fixes for the bypass/race/crash bugs.
"""
import pathlib
import re
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from sqlalchemy import select, func
from app.models.gamification import GamificationProfile, XPEventLedger
from app.services.postgres_gamification import PostgresGamificationService
from tests.pg_release_fixture import release_pg
from app.services.gamification_core import (
    normalize_badge_ids,
    calculate_stars,
    _calculate_xp,
)
from app.services.postgres_gamification import _league_week_id


# ─── CI tripwire: no direct reward writes outside the engine ───

FORBIDDEN = re.compile(
    r'gamification_collection\(\)\.(update_one|update_many|find_one_and_update)'
    r'[\s\S]{0,600}\$inc["\']?\s*:\s*\{[^}]*\b(diamonds|coins|stars_total)\b'
    r'|\bgamification\.update_one\b[\s\S]{0,300}\$inc["\']?\s*:\s*\{[^}]*\bxp\b',
    re.I,
)
# services/gamification.py is the engine itself. duolingo writes hearts only
# ($set, lesson-engine state — explicitly allowed, never Diamonds).
ALLOWED_FILES = {"backend/app/services/gamification.py"}


def test_no_direct_xp_writes():
    root = pathlib.Path("backend/app")
    if not root.is_dir():
        root = pathlib.Path("app")
    offenders = []
    for p in root.rglob("*.py"):
        posix = p.as_posix()
        if posix in ALLOWED_FILES or posix.endswith("app/services/gamification.py"):
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except Exception:
            continue
        if FORBIDDEN.search(text):
            offenders.append(posix)
    assert offenders == [], f"Direct Diamonds writes outside record_practice: {offenders}"


# ─── Pure unit pins ───

def test_badge_normalize():
    assert normalize_badge_ids(["a", "b", "a"]) == ["a", "b"]
    assert normalize_badge_ids([{"id": "x"}, "y"]) == ["x", "y"]
    assert normalize_badge_ids([{"nope": 1}, None, 5, ""]) == []
    # legacy daily-bonus objects collapse to their id
    assert normalize_badge_ids([{"id": "daily_bonus_42", "name": "Lucky"}]) == ["daily_bonus_42"]


def test_stars_scale():
    assert calculate_stars(10) == 3
    assert calculate_stars(9, time_taken=10) == 3
    assert calculate_stars(7) == 2
    assert calculate_stars(5) == 1


def test_week_id_format():
    import re as _re
    from datetime import date
    assert date.fromisoformat(_league_week_id()).weekday() == 0


def test_lesson_base_sanity():
    # canonical lesson pass base (15) + perfect/high bonuses, pre-multiplier
    assert _calculate_xp("lesson", 10.0, role="sde") >= 15



@pytest.mark.asyncio
async def test_legacy_object_badges_dont_crash_profile(release_pg):
    factory, uid = release_pg
    async with factory.begin() as db:
        db.add(GamificationProfile(user_id=uid, badges=["first_solution", {"id": "daily_bonus_42", "name": "Lucky"}]))
    async with factory.begin() as db:
        service = PostgresGamificationService(db)
        profile = await service.get_profile_dict(uid)
        assert profile["badges"] == ["first_solution", "daily_bonus_42"]
        await service.record_practice(uid, "lesson", 10, idempotency_key="normalize")
    async with factory.begin() as db:
        profile = await db.get(GamificationProfile, uid)
        assert all(isinstance(item, str) for item in profile.badges)
        assert {"first_solution", "daily_bonus_42"} <= set(profile.badges)


@pytest.mark.asyncio
async def test_ledger_reconciles_and_retries_award_once(release_pg):
    factory, uid = release_pg
    async with factory.begin() as db:
        result = await PostgresGamificationService(db).record_practice(uid, "lesson", 10, idempotency_key="one")
        assert result["xp_gained"] > 0
    async with factory.begin() as db:
        replay = await PostgresGamificationService(db).record_practice(uid, "lesson", 10, idempotency_key="one")
        assert replay["deduplicated"] and replay["xp_gained"] == 0
        profile = await db.get(GamificationProfile, uid)
        count, total = (await db.execute(select(func.count(), func.sum(XPEventLedger.xp_awarded)).where(XPEventLedger.user_id == uid))).one()
        assert count == 1
        assert total == profile.xp == profile.diamonds == result["xp_gained"]


@pytest.mark.asyncio
async def test_percent_score_rejected_and_half_score_is_not_perfect(release_pg):
    factory, uid = release_pg
    async with factory.begin() as db:
        service = PostgresGamificationService(db)
        with pytest.raises(ValueError):
            await service.record_practice(uid, "coding", 50)
        partial = await service.record_practice(uid, "coding", 5, idempotency_key="half")
        perfect = await service.record_practice(uid, "coding", 10, idempotency_key="full")
        assert partial["stars_earned"] < perfect["stars_earned"]
        assert partial["stars_earned"] == 2
