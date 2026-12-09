"""Read-only scheduling signals. Never grade, grant mastery, close repairs or write SRS."""
from collections import defaultdict
from datetime import timedelta
from zoneinfo import ZoneInfo
from app.services.preparation_schedule import ExistingMission

ZONE = ZoneInfo("Asia/Kolkata")
CHECK_MINUTES = 5
CHECK_VERSION = "assessment-session-v1"


def completed_checks(rows, day):
    """Account each owned, accepted completed check once, even when its inventory is exhausted."""
    totals = defaultdict(int)
    seen = set()
    for row in rows:
        if row.id in seen or row.state != "independent_assessment" or not row.completed or row.completed_at is None:
            continue
        if row.completed_at.astimezone(ZONE).date() != day:
            continue
        result = (row.step_results or {}).get("result") or {}
        skill = (row.simulation_states or {}).get("skill_id")
        if not isinstance(skill, str) or not skill or result.get("status") != "accepted" or type(result.get("correct")) is not bool or not result.get("attempt_id"):
            continue
        seen.add(row.id)
        totals[skill] += CHECK_MINUTES
    return tuple(ExistingMission("assessment_"+skill, "assessment", "assessment:"+skill,
        skill.split(".", 1)[0], skill, "completed", minutes)
        for skill, minutes in sorted(totals.items()))


def retention_priority(due_at, day):
    """Bounded urgency for due skill-level review cards, not a forgetting probability."""
    if due_at is None or due_at.utcoffset() is None:
        return 0.0
    overdue = (day - due_at.astimezone(ZONE).date()).days
    return min(1.0, .8 + .04 * overdue) if overdue >= 0 else 0.0


def check_priority(skill, due_by_skill, repair_skills, day):
    return retention_priority(due_by_skill.get(skill), day), 1.0 if skill in repair_skills else 0.0
