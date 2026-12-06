"""Durable daily lesson reservations and navigation bookmarks.

Only the canonical planner selects the next mission. A passed server-graded
formative check may close a study reservation; it never proves mastery,
completes a runtime lesson, creates independent evidence, or awards XP.
"""
from datetime import datetime, timezone
from uuid import UUID
from zoneinfo import ZoneInfo
from fastapi import HTTPException
from sqlalchemy import select
from app.models.identity import User
from app.models.learning import DailyLearningMission
from app.content.curriculum.registry import get_lesson_dict
from app.content.lesson_access import lesson_available
from app.content.lesson_player_adapter import adapt_for_lesson_player


def today():
    return datetime.now(ZoneInfo("Asia/Kolkata")).date()


async def rows_for_day(session, uid, day):
    return (await session.execute(select(DailyLearningMission).where(
        DailyLearningMission.user_id == uid, DailyLearningMission.study_date == day,
        DailyLearningMission.status.in_(["in_progress", "completed", "cancelled"])
    ).order_by(DailyLearningMission.created_at, DailyLearningMission.id))).scalars().all()


def view(row):
    return {"mission_id": str(row.id), "action_id": row.action_id,
            "content_id": row.content_id, "version": row.content_version,
            "study_date": row.study_date.isoformat(), "status": row.status,
            "revision": row.revision, "step_index": row.step_index, "phase": row.phase,
            "estimated_minutes": row.estimated_minutes, "verified_completion": False}


def released_steps(row):
    raw = get_lesson_dict(row.content_id)
    if not lesson_available(raw, row.content_id, preview=False):
        raise HTTPException(409, "Mission lesson is no longer released")
    if str(raw.get("content_version", raw.get("version"))) != row.content_version:
        raise HTTPException(409, "Mission lesson version changed; cancel this reservation")
    try:
        return adapt_for_lesson_player(raw, row.content_id)["steps"]
    except (KeyError, ValueError, TypeError, AttributeError):
        raise HTTPException(409, "Mission lesson is no longer compatible")


async def lock_user(session, uid):
    if (await session.execute(select(User.id).where(User.id == uid).with_for_update())).scalar_one_or_none() is None:
        raise HTTPException(404, "User not found")


async def owned(session, uid, mission_id, *, lock=False):
    stmt = select(DailyLearningMission).where(DailyLearningMission.id == mission_id,
                                             DailyLearningMission.user_id == uid)
    if lock:
        stmt = stmt.with_for_update()
    row = (await session.execute(stmt)).scalar_one_or_none()
    if row is None:
        raise HTTPException(404, "Mission not found")
    return row


async def start(session, uid, action_id, version, budget_minutes):
    from app.services.daily_planner import get_daily_plan
    await lock_user(session, uid)
    day = today()
    # Replay an existing reservation, but never reopen a completed/cancelled one.
    row = (await session.execute(select(DailyLearningMission).where(
        DailyLearningMission.user_id == uid, DailyLearningMission.study_date == day,
        DailyLearningMission.action_id == action_id
    ).with_for_update())).scalar_one_or_none()
    if row is not None:
        if row.status != "in_progress" or row.content_version != version:
            raise HTTPException(409, "Mission already closed or version changed")
        released_steps(row)
        return view(row)
    if any(m.status == "in_progress" for m in await rows_for_day(session, uid, day)):
        raise HTTPException(409, "Resume or cancel your active mission first")
    plan = await get_daily_plan(str(uid), study_budget_minutes=budget_minutes, target_date=day)
    if plan["next_action_id"] != action_id:
        raise HTTPException(409, "Your plan changed; refresh to see the next action")
    task = next((t for t in plan["tasks"] if t["id"] == action_id), None)
    if not task or task["type"] != "lesson" or task["content_version"] != version:
        raise HTTPException(409, "No matching released lesson mission")
    row = DailyLearningMission(user_id=uid, study_date=day, action_id=action_id,
        content_id=task["content_id"], content_version=version, skill_id=task["skill_id"],
        domain=task["domain"], title=task["title"], estimated_minutes=task["estimated_minutes"],
        status="in_progress", revision=0, step_index=0, phase="learn")
    released_steps(row)
    session.add(row)
    await session.flush()
    return view(row)


def update_bookmark(row, revision, step_index, phase, step_count):
    """Navigation only; a saved position is not completed learning."""
    if row.status != "in_progress":
        raise HTTPException(409, "Mission is closed")
    if not 0 <= step_index < step_count or phase not in {"learn", "assessment"}:
        raise HTTPException(422, "Invalid lesson position")
    if phase == "assessment" and step_index != step_count - 1:
        raise HTTPException(422, "Invalid knowledge-check position")
    if revision == row.revision - 1 and (row.step_index, row.phase) == (step_index, phase):
        return
    if revision != row.revision:
        raise HTTPException(409, "Mission changed on another device; reload")
    row.step_index, row.phase = step_index, phase
    row.revision += 1


async def bookmark(session, uid, mission_id, revision, step_index, phase):
    row = await owned(session, uid, mission_id, lock=True)
    steps = released_steps(row)
    update_bookmark(row, revision, step_index, phase, len(steps))
    await session.flush()
    return view(row)


async def cancel(session, uid, mission_id):
    row = await owned(session, uid, mission_id, lock=True)
    if row.status == "completed":
        raise HTTPException(409, "Completed mission cannot be cancelled")
    if row.status == "in_progress":
        row.status = "cancelled"
        row.revision += 1
    await session.flush()
    return view(row)


async def record_formative_check(session, uid, mission_id, lesson_id, version, *, passed):
    row = await owned(session, uid, mission_id, lock=True)
    if row.content_id != lesson_id or row.content_version != version:
        raise HTTPException(409, "Mission lesson or version mismatch")
    steps = released_steps(row)
    if row.status == "cancelled":
        raise HTTPException(409, "Mission was cancelled")
    if passed and row.status == "in_progress":
        # A formative pass accounts for the reservation only. No mastery or XP.
        row.status = "completed"
        row.completed_at = datetime.now(timezone.utc)
        row.phase = "assessment"
        row.step_index = len(steps) - 1
        row.revision += 1
        await session.flush()
    return view(row)
