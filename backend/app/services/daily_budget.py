"""Date-scoped daily budget, separate from profile and learning evidence."""
from datetime import date

KEY = "preparation_daily_budget_v1"

def saved_budget(onboarding, day: date):
    raw = (onboarding or {}).get(KEY)
    if not isinstance(raw, dict) or raw.get("date") != day.isoformat():
        return None, 0
    minutes, revision = raw.get("minutes"), raw.get("revision")
    if type(minutes) is not int or not 0 <= minutes <= 720 or type(revision) is not int or revision < 1:
        return None, 0
    return minutes, revision

def budget_update(onboarding, day: date, minutes: int, revision: int):
    previous, current = saved_budget(onboarding, day)
    if type(minutes) is not int or not 0 <= minutes <= 720 or type(revision) is not int or revision < 0:
        raise ValueError("Invalid budget")
    if revision == current:
        if previous == minutes:
            return None
        return {**(onboarding or {}), KEY: {"date": day.isoformat(), "minutes": minutes, "revision": current + 1}}
    if revision + 1 == current and previous == minutes:
        return None
    raise ValueError("Budget changed on another device; reload")
