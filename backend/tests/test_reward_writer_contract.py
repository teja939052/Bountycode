from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4
import pytest
from app.services import postgres_gamification as rewards


@pytest.mark.asyncio
async def test_reward_writer_uses_mapped_fields_and_idempotency(monkeypatch):
    uid = uuid4()
    profile = SimpleNamespace(xp=0, diamonds=0, stars=0, coins=0,
                              level=1, streak=0, badges=[])
    session = SimpleNamespace(execute=AsyncMock(), flush=AsyncMock())
    service = rewards.PostgresGamificationService(session)
    service.get_or_create_profile = AsyncMock(return_value=profile)
    service.profile_repo = SimpleNamespace(get_by_user_id=AsyncMock(return_value=profile))
    service.xp_ledger_repo = SimpleNamespace(
        get_by_idempotency_key=AsyncMock(return_value=None), create=AsyncMock())
    streak = SimpleNamespace(get_by_user_id=AsyncMock(return_value=None),
                             create_or_update=AsyncMock())
    catalog = SimpleNamespace(get_active=AsyncMock(return_value=[
        SimpleNamespace(badge_id="first_steps", criteria={"type": "first_attempt"}),
        SimpleNamespace(badge_id="streak_starter", criteria={"type": "streak", "min_days": 3}),
        SimpleNamespace(badge_id="speed_demon", criteria={"type": "speed", "max_seconds": 120}),
    ]))
    badges = SimpleNamespace(award=AsyncMock())
    monkeypatch.setattr(rewards, "StreakRecordRepository", lambda _: streak)
    monkeypatch.setattr(rewards, "BadgeRepository", lambda _: catalog)
    monkeypatch.setattr(rewards, "UserBadgeRepository", lambda _: badges)
    result = await service.record_practice(uid, "assessment", 10, idempotency_key="one")
    assert result["xp_gained"] == 15
    assert profile.xp == profile.diamonds == 15
    assert profile.stars == 5 and profile.streak == 1
    assert profile.badges == ["first_steps"]
    badges.award.assert_awaited_once_with(uid, "first_steps")
    assert service.xp_ledger_repo.create.call_args.kwargs["idempotency_key"] == "one"
    assert service.xp_ledger_repo.create.call_args.kwargs["xp_awarded"] == profile.xp
    service.xp_ledger_repo.get_by_idempotency_key.return_value = SimpleNamespace()
    replay = await service.record_practice(uid, "assessment", 10, idempotency_key="one")
    assert replay["deduplicated"] and replay["xp_gained"] == 0
    service.xp_ledger_repo.create.assert_awaited_once()
    assert profile.xp == 15


@pytest.mark.asyncio
@pytest.mark.parametrize("score", [-1, 11, float("nan"), True])
async def test_invalid_reward_score_rejected(score):
    session = SimpleNamespace(execute=AsyncMock(), flush=AsyncMock())
    service = rewards.PostgresGamificationService(session)
    with pytest.raises(ValueError):
        await service.record_practice(uuid4(), "assessment", score)
    session.execute.assert_not_awaited()
