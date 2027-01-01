from datetime import date, timedelta
from types import SimpleNamespace
from app.services.study_horizon import capacity_between, curriculum_horizon, weekly_pace
from app.services.consistency import project_consistency

MONDAY = date(2026, 12, 7)


def test_capacity_accounts_for_rest_days_and_partial_weeks():
    weekly = [120, 0, 60, 0, 90, 0, 0]
    assert capacity_between(MONDAY, MONDAY + timedelta(days=9), weekly) == (5, 450)
    assert capacity_between(MONDAY, MONDAY - timedelta(days=1), weekly) == (0, 0)


def test_pace_allocates_exact_minutes_without_exceeding_weekly_capacity():
    weeks = weekly_pace(MONDAY, MONDAY + timedelta(days=20), [60]*5+[0,0],
                        {"dsa": 500, "python": 275, "aptitude": 125})
    assert len(weeks) == 3
    totals = {}
    for week in weeks:
        assert week["allocated_minutes"] <= week["capacity_minutes"]
        assert sum(d["minutes"] for d in week["domains"]) == week["allocated_minutes"]
        for row in week["domains"]:
            totals[row["domain"]] = totals.get(row["domain"], 0) + row["minutes"]
    assert totals == {"dsa": 500, "python": 275, "aptitude": 125}


def test_horizon_excludes_drafts_other_languages_duplicates_and_completed_versions():
    def item(content_id, skill, minutes=20, language=None, trust="TRUSTED", prerequisites=()):
        return SimpleNamespace(content_id=content_id, version="1", skill_id=skill,
            kind="lesson", minutes=minutes, language=language, trust=trust,
            publication="PUBLISHED", available=True, prerequisites=prerequisites, prerequisite_mapping_known=True)
    first = item("one", "python.variables", 30)
    result = curriculum_horizon(today=MONDAY, deadline=MONDAY, weekly=[20]*7,
        language="python", required={"python.variables", "dsa.search", "python.loops"},
        records=[first, first, item("two","dsa.search",30, prerequisites=("python.variables",)),
                 item("three","python.loops", trust="UNVERIFIED"),
                 item("foreign","python.loops",language="java")],
        completed={("one","1")}, mastery_levels={})
    assert result["remaining_activities"] == 1
    assert result["missing_skills"] == 1
    assert result["blocked_activities"] == 1
    assert result["inventory_gap_minutes"] == 10
    assert sum(d["allocated_minutes"] for d in result["domains"]) == 20


def test_consistency_counts_same_day_once_and_preserves_best_streak():
    today = MONDAY + timedelta(days=10)
    history = [(MONDAY + timedelta(days=i), 1) for i in range(7)]
    v = project_consistency(today, history, [(MONDAY, 2), (today, 1)])
    assert v["active_days"] == 8
    assert v["longest_streak"] == 7
    assert v["streak"] == 1
    assert v["today_active"]
    assert next(b for b in v["consistency_badges"] if b["id"] == "streak_7")["earned"]


def test_yesterdays_streak_can_be_continued_today():
    v = project_consistency(MONDAY, [(MONDAY - timedelta(days=1), 1)], [])
    assert v["streak"] == 1 and not v["today_active"]
    expired = project_consistency(MONDAY, [(MONDAY - timedelta(days=2), 1)], [])
    assert expired["streak"] == 0 and expired["longest_streak"] == 1


def test_empty_history_never_awards_milestones():
    v = project_consistency(MONDAY, [], [])
    assert not any(b["earned"] for b in v["consistency_badges"])
    assert len(v["calendar"]) == 84
