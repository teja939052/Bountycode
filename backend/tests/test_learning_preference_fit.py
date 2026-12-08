"""Regression tests for advisory personalization; no database needed."""
from datetime import date
from dataclasses import replace
import pytest
from app.services.learning_preference_fit import preference_fit
from app.services.preparation_schedule import Candidate, PlanningContext, schedule_day
from app.services.adaptive_action_planner import score_action


def candidate(key, difficulty, domain, prefs, **overrides):
    return Candidate(key, domain + ".example", domain, "lesson", key, "1", 15,
                     "TRUSTED", "PUBLISHED", True, True, .9,
                     preference_fit(difficulty, domain, prefs), **overrides)


def schedule(items, language="python"):
    return schedule_day(PlanningContext(date(2026, 12, 6), 15, language, {}),
                        items, score_action=score_action)


@pytest.mark.parametrize("difficulty,expected", [("beginner", .9), ("intermediate", .8), ("advanced", .7), ("expert", .6), ("unknown", .8)])
def test_legacy_default(difficulty, expected):
    assert preference_fit(difficulty, "dsa") == expected


@pytest.mark.parametrize("year,first", [(1, "foundation"), (4, "placement")])
def test_academic_year_changes_rank(year, first):
    prefs = {"academic_year": year}
    items = [candidate("foundation", "intermediate", "python", prefs),
             candidate("placement", "intermediate", "aptitude", prefs)]
    assert schedule(items).next_action_id == first


@pytest.mark.parametrize("level,first", [("beginner", "basic"), ("intermediate", "next")])
def test_experience_changes_difficulty_preference(level, first):
    prefs = {"experience_level": level}
    items = [candidate("basic", "beginner", "python", prefs),
             candidate("next", "intermediate", "python", prefs)]
    assert schedule(items).next_action_id == first


def test_preferences_cannot_unlock_prerequisites_or_drafts():
    prefs = {"academic_year": 4, "experience_level": "intermediate"}
    c = candidate("blocked", "intermediate", "dsa", prefs)
    items = [replace(c, prerequisites_met=False),
             replace(c, action_id="draft", content_id="draft", trust_status="UNVERIFIED"),
             replace(c, action_id="wrong_language", content_id="wrong_language", language="java")]
    assert schedule(items).missions == ()


def test_older_beginner_still_prefers_foundations():
    p = {"academic_year": 4, "experience_level": "beginner"}
    assert preference_fit("beginner", "python", p) > preference_fit("intermediate", "dsa", p)


def test_invalid_year_not_treated_as_valid():
    assert preference_fit("beginner", "python", {"academic_year": True}) == .9
