"""Cost/abuse guard for optional AI teaching, unrelated to mastery or rewards."""
from uuid import UUID
from sqlalchemy import text

MAX_REQUESTS_PER_LESSON = 3

# Atomic across workers, concurrent tabs, devices and content versions.
# The caller must commit before invoking the external model, and fail closed
# on database errors. A reserved provider attempt consumes budget even if the
# provider times out or falls back; deterministic teaching remains available.
_RESERVE = text("""
INSERT INTO public.lesson_coaching_allowances(user_id, lesson_id, used)
VALUES (:user_id, :lesson_id, 1)
ON CONFLICT (user_id, lesson_id) DO UPDATE
SET used = lesson_coaching_allowances.used + 1
WHERE lesson_coaching_allowances.used < :limit
RETURNING used
""")


async def reserve_lesson_request(session, uid: UUID, lesson_id: str):
    """Return remaining requests, or None when the durable allowance is full."""
    if not isinstance(uid, UUID) or not isinstance(lesson_id, str) or not 1 <= len(lesson_id) <= 255:
        raise ValueError("Invalid allowance scope")
    used = (await session.execute(_RESERVE, {
        "user_id": uid, "lesson_id": lesson_id, "limit": MAX_REQUESTS_PER_LESSON,
    })).scalar_one_or_none()
    return None if used is None else MAX_REQUESTS_PER_LESSON - used
