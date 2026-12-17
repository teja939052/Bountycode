"""Read-only scheduling signals. Never grade, grant mastery, close repairs or write SRS."""
from collections import defaultdict
from datetime import timedelta
from zoneinfo import ZoneInfo
from app.services.preparation_schedule import ExistingMission
from app.services.cognitive_evidence import repair_events

ZONE = ZoneInfo("Asia/Kolkata")
CHECK_MINUTES = 5
CHECK_VERSION = "assessment-session-v1"


def completed_checks(rows, day):
    """Account each owned, accepted completed check once, even when its inventory is exhausted."""
    totals = defaultdict(int)
    seen = set()
    repair_totals = defaultdict(int)
    for row in rows:
        if row.state == "cognitive_repair_protocol":
            for step in repair_events(row):
                key = ('repair',step['encounter'])
                if key in seen or step['timestamp'].astimezone(ZONE).date()!=day:
                    continue
                seen.add(key)
                target = totals if step['role']=='retest' else repair_totals
                target[step['skill']] += step['estimated_minutes']
            continue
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
        for skill, minutes in sorted(totals.items())) + tuple(
        ExistingMission('repair_work_'+skill,'repair','repair-work:'+skill,
            skill.split('.',1)[0],skill,'completed',minutes)
        for skill,minutes in sorted(repair_totals.items()))


def retention_priority(due_at, day):
    """Bounded urgency for due skill-level review cards, not a forgetting probability."""
    if due_at is None or due_at.utcoffset() is None:
        return 0.0
    overdue = (day - due_at.astimezone(ZONE).date()).days
    return min(1.0, .8 + .04 * overdue) if overdue >= 0 else 0.0


def check_priority(skill, due_by_skill, repair_skills, day):
    return retention_priority(due_by_skill.get(skill), day), 1.0 if skill in repair_skills else 0.0


def adaptive_difficulty(base_fit, difficulty, evidence):
    """Blend onboarding fit with measured skill-specific performance.

    This heuristic changes ranking only. It never changes mastery thresholds,
    unlocks prerequisites or claims a calibrated success probability.
    """
    from math import isfinite
    if not evidence or evidence.get("status") == "insufficient_evidence":
        return base_fit
    count = evidence.get("distinct_questions", 0)
    p = evidence.get("mastery_probability")
    if type(count) is not int or count < 3 or isinstance(p, bool) or not isinstance(p, (int, float)) or not isfinite(p) or not 0 <= p <= 1:
        return base_fit
    difficulty = {"easy":"beginner","medium":"intermediate","hard":"advanced"}.get(difficulty,difficulty)
    desired = 0 if p < .45 else 1 if p < .8 else 2
    rank = {"beginner":0,"intermediate":1,"advanced":2,"expert":3}.get(difficulty)
    if rank is None:
        return base_fit
    fit = max(.35, 1.0 - .25 * abs(rank-desired))
    weight = min(.8, count / (count + 6))
    return max(0., min(1., (1-weight)*base_fit + weight*fit))


def without_competing_checks(records, *, remaining):
    """Suppress generic checks only when an actionable repair is in this plan.

    Keep actual retention checks and other skills. Forecast days without live
    repair records retain ordinary assessments; no evidence is written here.
    """
    repairing = {r.skill_id for r in records if r.kind == "repair" and r.available and r.minutes <= remaining}
    return [r for r in records if not (r.kind == "assessment" and r.skill_id in repairing and r.retention_urgency <= 0)]
