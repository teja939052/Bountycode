"""Version-bound formative completion using the existing learning session store.

This records an owned, passed lesson knowledge check, not mastery, verified
lesson completion, independent evidence, or an XP award. Preview never writes.
The lesson route is the only caller; client-supplied scores are not accepted.
"""
from datetime import datetime, timezone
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
    await session.execute(stmt)
    return True
