"""Role projections over the canonical content and learning systems."""

from uuid import UUID

from app.database import get_session_factory
from app.repositories.learning import LearningAttemptRepository


async def get_role_content(role: str) -> dict:
    from app.content.role_content import get_all_role_content

    return {"role": role, **get_all_role_content(role)}


async def get_role_skills(role: str) -> list:
    from app.content.role_packages import get_role_package

    package = get_role_package(role)
    return list(package.skills) if package else []


async def get_next_role_activity(user_id: str, role_id: str = "") -> dict:
    """Return the next real daily-planner task, optionally scoped by role."""
    from app.services.daily_planner import get_daily_plan

    plan = await get_daily_plan(str(user_id))
    next_action = plan.get("next_action")
    if role_id and next_action:
        next_action = {**next_action, "role": role_id}
    return {
        "user_id": str(user_id),
        "role": role_id,
        "status": plan.get("status"),
        "activity": next_action,
        "plan_revision": plan.get("revision"),
    }


async def get_role_dashboard(user_id: str, role_id: str = "") -> dict:
    from app.content.role_packages import get_role_package
    from app.services.daily_planner import get_daily_plan

    package = get_role_package(role_id)
    if package is None:
        return {"user_id": str(user_id), "role": role_id, "status": "unknown_role"}
    plan = await get_daily_plan(str(user_id))
    return {
        "user_id": str(user_id),
        "role": package.model_dump(),
        "today": plan,
        "next": plan.get("next_action"),
    }


async def record_role_activity(
    user_id: str,
    role_id: str,
    activity: dict,
) -> dict:
    """Acknowledge an already recorded attempt without trusting client scores.

    Role activities are compatibility views over the canonical learning
    attempt. The authoritative lesson/question endpoint must grade and write
    the attempt first; this endpoint only proves ownership and returns it.
    """
    raw_attempt_id = activity.get("attempt_id")
    if not raw_attempt_id:
        raise ValueError("A server-graded attempt_id is required")
    try:
        attempt_id = UUID(str(raw_attempt_id))
        owner_id = UUID(str(user_id))
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid attempt_id") from exc

    async with get_session_factory()() as session:
        attempt = await LearningAttemptRepository(session).get_by_id(attempt_id)
        if attempt is None or attempt.user_id != owner_id:
            raise LookupError("Owned learning attempt not found")
        return {
            "role": role_id,
            "attempt_id": str(attempt.id),
            "score": attempt.score,
            "passed": attempt.passed,
            "evidence_type": attempt.evidence_type,
            "recorded": True,
        }
