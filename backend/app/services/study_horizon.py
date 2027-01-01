"""Read-only planning horizon over the canonical scheduler inventory."""
from collections import defaultdict
from datetime import timedelta

LANGUAGES = {"c", "cpp", "python", "java"}


def selected_languages(preferences):
    primary = preferences.get("language", "python")
    if primary not in LANGUAGES:
        primary = "python"
    return (primary, *dict.fromkeys(l for l in (preferences.get("additional_languages") or ()) if l in LANGUAGES and l != primary))


def language_matches(record_language, language, additional_languages=()):
    return record_language is None or record_language in (language, *additional_languages)


def capacity_between(start, end, weekday_minutes):
    if end < start:
        return 0, 0
    days = (end - start).days + 1
    weeks, remainder = divmod(days, 7)
    active = weeks * sum(m > 0 for m in weekday_minutes)
    capacity = weeks * sum(weekday_minutes)
    for offset in range(remainder):
        m = weekday_minutes[(start.weekday() + offset) % 7]
        active += int(m > 0)
        capacity += m
    return active, capacity


def weekly_pace(start, deadline, weekly, allocation):
    """Allocate domain time to calendar weeks without assigning unearned prerequisites."""
    if deadline is None or deadline < start:
        return []
    remaining = dict(allocation)
    weeks = []
    cursor = start
    while cursor <= deadline:
        end = min(deadline, cursor + timedelta(days=6-cursor.weekday()))
        days, capacity = capacity_between(cursor, end, weekly)
        total = sum(remaining.values())
        budget = min(capacity, total)
        assigned = {}
        if total and budget:
            shares = [(domain, budget * minutes // total, budget * minutes % total)
                      for domain, minutes in sorted(remaining.items())]
            extra = budget - sum(n for _, n, _ in shares)
            bonus = {domain for domain, _, _ in sorted(shares, key=lambda row: (-row[2], row[0]))[:extra]}
            for domain, n, _ in shares:
                used = n + int(domain in bonus)
                if used:
                    assigned[domain] = used
                    remaining[domain] -= used
        weeks.append({"start": cursor.isoformat(), "end": end.isoformat(),
                      "study_days": days, "capacity_minutes": capacity,
                      "allocated_minutes": budget,
                      "domains": [{"domain": domain, "minutes": n} for domain, n in sorted(assigned.items())]})
        cursor = end + timedelta(days=1)
    return weeks


def curriculum_horizon(*, today, deadline, weekly, language, required, records, completed, mastery_levels, additional_languages=()):
    """Inventory estimate, not a promised completion date or readiness score."""
    groups = defaultdict(lambda: {"required_skills": 0, "mastered_skills": 0,
        "released_skills": 0, "missing_skills": 0, "remaining_activities": 0,
        "remaining_minutes": 0, "blocked_activities": 0, "prerequisite_mapping_blocked_activities": 0})
    seen = set()
    covered = set()
    for record in records:
        if record.skill_id not in required or not language_matches(record.language, language, additional_languages):
            continue
        if not record.available or record.trust != "TRUSTED" or record.publication != "PUBLISHED":
            continue
        key = (record.kind, record.content_id, record.version)
        if key in seen:
            continue
        seen.add(key)
        covered.add(record.skill_id)
        if (record.content_id, record.version) in completed:
            continue
        if mastery_levels.get(record.skill_id, 0) == 5:
            continue
        group = groups[record.skill_id.split(".", 1)[0]]
        group["remaining_activities"] += 1
        group["remaining_minutes"] += record.minutes
        unknown_mapping = not record.prerequisite_mapping_known
        group["prerequisite_mapping_blocked_activities"] += int(unknown_mapping)
        group["blocked_activities"] += int(unknown_mapping or any(mastery_levels.get(p, 0) < 3 for p in record.prerequisites))
    for skill in required:
        g = groups[skill.split(".", 1)[0]]
        g["required_skills"] += 1
        g["mastered_skills"] += int(mastery_levels.get(skill, 0) == 5)
        g["released_skills"] += int(skill in covered)
        g["missing_skills"] += int(skill not in covered and mastery_levels.get(skill, 0) != 5)
    totals = {key: sum(g[key] for g in groups.values()) for key in (
        "required_skills", "mastered_skills", "released_skills", "missing_skills",
        "remaining_activities", "remaining_minutes", "blocked_activities", "prerequisite_mapping_blocked_activities")}
    active, capacity = capacity_between(today, deadline, weekly) if deadline else (None, None)
    # Include today in capacity; actual daily override and already-spent time are separate.
    gap = max(0, totals["remaining_minutes"] - capacity) if capacity is not None else None
    # A pacing estimate allocates available capacity across the remaining released inventory.
    # It is deliberately not a future assignment or an assumption that mastery will increase.
    work = totals["remaining_minutes"]
    usable = min(capacity, work) if capacity is not None else None
    if usable is not None and work:
        shares = [(domain, usable * g["remaining_minutes"] // work, usable * g["remaining_minutes"] % work)
                  for domain, g in sorted(groups.items())]
        extra = usable - sum(n for _, n, _ in shares)
        bonus = {d for d, _, _ in sorted(shares, key=lambda row: (-row[2], row[0]))[:extra]}
        for d, n, _ in shares:
            groups[d]["allocated_minutes"] = n + int(d in bonus)
    else:
        for g in groups.values():
            g["allocated_minutes"] = 0 if usable is not None else None
    return {"deadline": deadline.isoformat() if deadline else None,
            "days_remaining": max(0, (deadline-today).days+1) if deadline else None,
            "study_days": active, "capacity_minutes": capacity,
            "inventory_gap_minutes": gap, **totals,
            "domains": [{"domain": domain, **g} for domain, g in sorted(groups.items())],
            "weeks": weekly_pace(today, deadline, weekly, {d: g["allocated_minutes"] or 0 for d,g in groups.items()}),
            "status": "no_deadline" if deadline is None else "deadline_passed" if deadline < today else
                      "capacity_shortfall" if gap else "coverage_gap" if (totals["missing_skills"] or totals["prerequisite_mapping_blocked_activities"]) else "inventory_fits",
            "note": "Released inventory estimate only. Future learning, retests, review and repair can require additional time. Blocked activities are not yet eligible."}

def scope_skills(preferences):
    from app.services.skill_taxonomy import all_canonical_ids
    from app.services.prerequisite_graph import SKILL_PREREQUISITES
    languages = set(selected_languages(preferences))
    goal = preferences.get("preparation_goal", "placements")
    canonical = set(all_canonical_ids())
    domains = {"computational_thinking", "pseudocode", "coding", "programming", "c", "cpp", "python", "java", "dsa"}
    if goal == "internships":
        domains |= {"sql", "dbms", "cs_fundamentals", "os", "networking", "projects", "git", "software_engineering", "interview", "technical_interview", "architecture", "sdlc", "internet"}
    # Company targets rank the shared curriculum, rather than hiding placement subjects.
    selected = canonical if goal == "placements" else {sid for sid in canonical if sid.split(".", 1)[0] in domains}
    selected = {s for s in selected if s.split(".", 1)[0] not in LANGUAGES - languages}
    pending = list(selected)
    while pending:
        for prerequisite in SKILL_PREREQUISITES.get(pending.pop(), {}).get("prerequisites", []):
            if prerequisite in canonical and prerequisite not in selected and prerequisite.split(".", 1)[0] not in LANGUAGES - languages:
                selected.add(prerequisite)
                pending.append(prerequisite)
    return selected


def curriculum_tracker(*, language, required, records, completed, mastery_levels,
                       skills, taught, practiced, prerequisites, due_skills, repair_skills, additional_languages=(), curriculum=None):
    """Project the same scoped evidence and versioned inventory as the horizon.

    Status describes evidence; release availability and obligations are orthogonal.
    This projection cannot award mastery, unlock activities, or persist progress.
    """
    evidence = {s["skill_id"]: s for s in skills}
    inventory = defaultdict(dict)
    for record in records:
        if (record.skill_id in required and language_matches(record.language, language, additional_languages)
                and record.available and record.trust == "TRUSTED"
                and record.publication == "PUBLISHED"):
            inventory[record.skill_id][(record.kind, record.content_id, record.version)] = record
    groups = defaultdict(list)
    for skill in sorted(required, key=lambda s: ((curriculum or {}).get(s, {}).get("rank", 999999), s)):
        row = evidence.get(skill, {})
        count = int(row.get("distinct_questions", 0))
        level = mastery_levels.get(skill, 0)
        # The planner requires six distinct observations before trusting a level.
        measured = count >= 6 and skill in mastery_levels
        status = ("mastered" if measured and level == 5 else "developing" if measured else
                  "learning" if skill in taught or skill in practiced or count > 0 else "unmeasured")
        available = list(inventory[skill].values())
        remaining = [r for r in available if (r.content_id, r.version) not in completed]
        blockers = sorted({p for p in prerequisites.get(skill, {}).get("prerequisites", [])
                           if mastery_levels.get(p, 0) < 3})
        mapping_blocked = sum(not r.prerequisite_mapping_known for r in remaining)
        eligible = [r for r in remaining if r.prerequisite_mapping_known and
                    all(mastery_levels.get(p, 0) >= 3 for p in r.prerequisites)]
        activity_status = ("no_release" if not available else "completed_inventory" if not remaining
                           else "available" if eligible else "prerequisite_blocked")
        groups[skill.split(".", 1)[0]].append({
            "skill_id": skill, "status": status,
            "mastery_level": level if measured else None,
            "independent_count": count,
            "formative_completed": skill in taught or skill in practiced,
            "released_activities": len(available), "remaining_activities": len(remaining),
            "inventory_status": activity_status,
            "prerequisite_mapping_blocked_activities": mapping_blocked,
            "prerequisite_graph_defined": skill in prerequisites,
            "prerequisites": sorted(set(prerequisites.get(skill, {}).get("prerequisites", []))),
            "unmet_prerequisites": blockers,
            "review_due": skill in due_skills, "repair_open": skill in repair_skills,
            **({"curriculum": curriculum[skill]} if curriculum and skill in curriculum else {}),
        })
    def summarize(rows):
        return {"required": len(rows), **{s: sum(r["status"] == s for r in rows)
                for s in ("mastered", "developing", "learning", "unmeasured")},
                "review_due": sum(r["review_due"] for r in rows),
                "repair_open": sum(r["repair_open"] for r in rows),
                "content_gap": sum(r["inventory_status"] == "no_release" and r["status"] != "mastered" for r in rows),
                "prerequisite_mapping_blocked_activities": sum(r["prerequisite_mapping_blocked_activities"] for r in rows),
                "skills_without_graph_definition": sum(not r["prerequisite_graph_defined"] for r in rows)}
    rows = [r for group in groups.values() for r in group]
    return {"version": 1, "summary": summarize(rows), "domains": [
        {"domain": domain, **summarize(group), "skills": group}
        for domain, group in sorted(groups.items())]}
