"""Version-bound concept checks; never an alternative evidence writer."""
from sqlalchemy import select
from app.models.learning import LearningSession
from app.services.formative_progress import PREFIX, STATE
from app.content.lesson_access import lesson_available, lesson_skill_id

_KEYS = {"slug", "version", "planning_id", "skill_id"}


def valid_scope(scope):
    return (isinstance(scope, dict) and set(scope) == _KEYS
            and all(isinstance(v, str) and 0 < len(v) <= 200 for v in scope.values()))


def lesson_identity(raw, slug, skill):
    if not isinstance(raw, dict) or lesson_skill_id(raw) != skill:
        return None
    version = raw.get("content_version", raw.get("version"))
    scope = {"slug": slug, "version": str(version) if version is not None else "",
             "planning_id": raw.get("planning_id"), "skill_id": skill}
    return scope if valid_scope(scope) else None


def released_scope(slug, skill):
    from app.content.curriculum.registry import get_lesson_dict
    raw = get_lesson_dict(slug)
    if not lesson_available(raw, slug, preview=False):
        return None
    return lesson_identity(raw, slug, skill)


def matches_scope(q, scope):
    if not isinstance(q, dict):
        return False
    if scope is None:
        return "lesson_scope" not in q
    return bool(valid_scope(scope) and q.get("assessment_only") is True
        and q.get("format") == "single" and q.get("skill_id") == scope["skill_id"]
        and q.get("lesson_scope") == scope and "cognitive_protocol" not in q
        and "cognitive_check" not in q and "diagnostic_purpose" not in q)


def _is_formative_pass(row, skill):
    return (row is not None and isinstance(row.step_results, dict)
            and row.step_results.get("formative_pass") is True
            and isinstance(row.simulation_states, dict)
            and row.simulation_states.get("skill_id") == skill)


async def passed_scopes(session, uid, scopes):
    """Read owned current-version formative passes in one query.

    Callers supply scopes derived from released lessons, never client fields.
    The assessment start path still independently enforces passed_scope.
    """
    scopes = {slug: scope for slug, scope in scopes.items()
              if valid_scope(scope) and scope["slug"] == slug}
    if not scopes:
        return set()
    rows = (await session.execute(select(LearningSession).where(
        LearningSession.user_id == uid,
        LearningSession.lesson_id.in_([PREFIX + slug for slug in scopes]),
        LearningSession.state == STATE, LearningSession.completed.is_(True)
    ))).scalars().all()
    passed = set()
    for row in rows:
        slug = row.lesson_id.removeprefix(PREFIX)
        scope = scopes.get(slug)
        if (scope is not None and row.content_version == scope["version"]
                and _is_formative_pass(row, scope["skill_id"])):
            passed.add(slug)
    return passed


async def passed_scope(session, uid, slug, skill):
    scope = released_scope(slug, skill)
    if scope is None:
        return None
    row = (await session.execute(select(LearningSession).where(
        LearningSession.user_id == uid, LearningSession.lesson_id == PREFIX + slug,
        LearningSession.state == STATE, LearningSession.content_version == scope["version"],
        LearningSession.completed.is_(True)
    ))).scalar_one_or_none()
    if not _is_formative_pass(row, skill):
        return None
    return scope


def session_scope_valid(row, q):
    scope = (row.simulation_states or {}).get("lesson_scope")
    if scope is None:
        return matches_scope(q, None)
    if not valid_scope(scope):
        return False
    return bool(matches_scope(q, scope)
                and released_scope(scope["slug"], scope["skill_id"]) == scope)
