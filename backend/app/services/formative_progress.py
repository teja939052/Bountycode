"""Version-bound formative completion using the existing learning session store.

This records an owned, passed lesson knowledge check, not mastery, verified
lesson completion, independent evidence, or an XP award. Preview never writes.
The lesson route is the only caller; client-supplied scores are not accepted.
"""
from datetime import datetime, timezone
from collections import Counter
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from app.models.learning import LearningSession
from app.content.lesson_access import lesson_available, lesson_skill_id

PREFIX = "formative-lesson:"
STATE = "formative_lesson_check"


async def record_pass(session, uid, slug, raw):
    if not lesson_available(raw, slug, preview=False):
        return False
    skill = lesson_skill_id(raw)
    version = str(raw.get("content_version", raw.get("version")))
    key = PREFIX + slug
    if len(key) > 255 or len(version) > 100:
        raise ValueError("Unsupported lesson identity")
    now = datetime.now(timezone.utc)
    stmt = insert(LearningSession).values(
        user_id=uid, lesson_id=key, content_version=version,
        state=STATE, current_step_index=0,
        step_results={"formative_pass": True}, submissions=[],
        hints_used={}, simulation_states={"skill_id": skill},
        max_retries_per_step=1, completed=True, completed_at=now,
    )
    stmt = stmt.on_conflict_do_update(
        index_elements=["user_id", "lesson_id"],
        set_={"content_version": version, "step_results": {"formative_pass": True},
              "simulation_states": {"skill_id": skill}, "completed": True,
              "completed_at": now, "updated_at": now},
        where=(LearningSession.state == STATE) &
              ((LearningSession.content_version != version) | LearningSession.completed.is_(False))
    )
    result = await session.execute(stmt.returning(LearningSession.id))
    if result.scalar_one_or_none() is not None:
        return True
    # Idempotent replay only; never claim success over a conflicting state.
    existing = (await session.execute(select(LearningSession).where(
        LearningSession.user_id == uid, LearningSession.lesson_id == key,
        LearningSession.state == STATE, LearningSession.content_version == version,
        LearningSession.completed.is_(True)
    ))).scalar_one_or_none()
    return bool(existing and (existing.step_results or {}).get("formative_pass") is True)


def project_history(rows, records, *, day):
    """Read current-release completed sessions, not client claims.

    Time is a reserved estimate for completed activities, never measured
    active time. A previous-version pass cannot unlock today's new release.
    """
    from zoneinfo import ZoneInfo
    from app.services.preparation_schedule import ExistingMission
    records = tuple(records)
    counts = Counter((r.kind, r.content_id, r.version) for r in records)
    by_key = {(r.kind, r.content_id, r.version): r for r in records
              if counts[(r.kind, r.content_id, r.version)] == 1 and r.available is True
              and r.trust == "TRUSTED" and r.publication == "PUBLISHED"}
    taught, practiced, completed, today = set(), set(), set(), []
    accounted = set()
    for row in rows:
        if (row.completed is not True or not isinstance(row.completed_at, datetime)
                or row.completed_at.utcoffset() is None or not isinstance(row.lesson_id, str)
                or not isinstance(row.step_results, dict)):
            continue
        if row.state == STATE and row.lesson_id.startswith(PREFIX):
            if row.step_results.get("formative_pass") is not True:
                continue
            kind, content_id = "lesson", row.lesson_id.removeprefix(PREFIX)
        elif row.state == "formative_practice" and row.lesson_id.startswith("released-practice:"):
            verdict = row.step_results.get("verdict")
            if not isinstance(verdict, dict) or verdict.get("status") != "accepted" or type(verdict.get("correct")) is not bool:
                continue
            kind, content_id = "practice", row.lesson_id.removeprefix("released-practice:")
        else:
            continue
        record = by_key.get((kind, content_id, row.content_version))
        if record is None:
            continue
        if kind == "lesson":
            if not isinstance(row.simulation_states, dict) or row.simulation_states.get("skill_id") != record.skill_id:
                continue
            taught.add(record.skill_id)
        else:
            practiced.add(record.skill_id)
        completed.add((record.content_id, record.version))
        if (row.completed_at.astimezone(ZoneInfo("Asia/Kolkata")).date() == day
                and record.action_id not in accounted):
            accounted.add(record.action_id)
            today.append(ExistingMission(record.action_id, record.kind, record.content_id,
                         record.domain, record.skill_id, "completed", record.minutes))
    return {"taught_skills": frozenset(taught), "practiced_skills": frozenset(practiced),
            "completed_content": frozenset(completed), "existing": tuple(today)}
