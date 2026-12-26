"""Advisory preferences for the existing planner; never evidence or eligibility.

Academic year and self-reported experience influence only bounded ranking
heuristics. Unknown values preserve the historical defaults. No diagnostics,
prerequisite bypass, company weights or new mastery writer are introduced.
"""

_FOUNDATION = frozenset({"computational_thinking", "pseudocode", "c", "cpp", "python", "java", "programming"})
_APPLICATION = frozenset({"dsa", "coding", "sql", "dbms", "cs_fundamentals", "os", "networking", "software_engineering"})
_PLACEMENT = frozenset({"aptitude", "reasoning", "verbal", "communication", "interview"})


def preference_fit(difficulty: str, domain: str, preferences: dict | None = None) -> float:
    """A bounded fit, not a measurement of the learner's competence."""
    prefs = preferences or {}
    base = {"beginner": .9, "intermediate": .8, "advanced": .7, "expert": .6}.get(difficulty, .8)
    level = prefs.get("experience_level")
    if level == "beginner":
        base = {"beginner": 1., "intermediate": .65, "advanced": .45, "expert": .35}.get(difficulty, .8)
    elif level == "intermediate":
        base = {"beginner": .9, "intermediate": 1., "advanced": .75, "expert": .6}.get(difficulty, .8)
    year = prefs.get("academic_year")
    if type(year) is int and 1 <= year <= 4:
        # A modest preference only: an older beginner still needs foundations.
        favored = _FOUNDATION if year == 1 else _APPLICATION if year == 2 else _APPLICATION | _PLACEMENT
        if domain in favored:
            base = min(1., base + .05)
    return base
