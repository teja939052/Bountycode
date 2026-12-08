"""Advisory preferences for the existing planner; never evidence or eligibility.

Academic year and self-reported experience influence only bounded ranking
heuristics. Unknown values preserve the historical defaults. No diagnostics,
prerequisite bypass, company weights or new mastery writer are introduced.
"""

def preference_fit(difficulty: str, domain: str, preferences: dict | None = None) -> float:
    """Canonical bounded preference policy; never changes eligibility."""
    prefs = preferences or {}
    level = prefs.get("experience_level")
    difficulty = {"easy": "beginner", "medium": "intermediate", "hard": "advanced"}.get(difficulty, difficulty)
    if level == "beginner":
        fit = {"beginner": 1., "intermediate": .65, "advanced": .45, "expert": .35}
    elif level == "intermediate":
        fit = {"beginner": .9, "intermediate": 1., "advanced": .75, "expert": .6}
    else:
        fit = {"beginner": .9, "intermediate": .8, "advanced": .7, "expert": .6}
    base = fit.get(difficulty, .8)
    year = prefs.get("academic_year")
    foundations = {"coding", "computational_thinking", "pseudocode", "c", "cpp", "python", "java"}
    applications = {"dsa", "sql", "dbms", "cs_fundamentals", "os", "networking"}
    placement = {"aptitude", "reasoning", "verbal", "interview", "communication"}
    if type(year) is int and 1 <= year <= 4:
        favored = foundations if year == 1 else applications if year == 2 else applications | placement
        # A bounded year preference must never substitute for prerequisite evidence.
        if domain in favored:
            base = min(1., base + .05)
    return base

