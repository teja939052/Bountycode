"""Read-only aggregate coverage audit. Never emits prompts, answers or private tests."""
from collections import Counter, defaultdict
import json


def summarize(skill_ids, lessons, practice, reserved, mapping_snapshot):
    skills = sorted(set(skill_ids))
    known = set(skills)
    rows = {s: {"lessons": set(), "practice": set(), "reserved": set(),
                "families": set(), "unmapped_reserved": 0} for s in skills}
    issues = Counter()
    for identity, skill in lessons:
        if skill in known and identity:
            rows[skill]["lessons"].add(identity)
        else:
            issues["unknown_lesson_skill_or_id"] += 1
    grouped = defaultdict(list)
    for kind, source in (("practice", practice), ("reserved", reserved)):
        for q in source:
            if not isinstance(q, dict) or not isinstance(q.get("id"), str) or not q["id"]:
                issues["missing_question_id"] += 1
                continue
            grouped[q["id"]].append((kind, q))
    for qid, entries in grouped.items():
        if len(entries) != 1:
            issues["duplicate_question_identity"] += 1
            continue
        kind, q = entries[0]
        skill = q.get("skill_id")
        if not isinstance(skill, str) or skill not in known:
            issues["unknown_question_skill"] += 1
            continue
        row = rows[skill]
        row[kind].add(qid)
        if kind == "reserved":
            mapping = mapping_snapshot(q)
            if mapping:
                row["families"].add(mapping["family"])
            else:
                row["unmapped_reserved"] += 1
    result = []
    for skill, row in rows.items():
        counts = {k: len(v) if isinstance(v, set) else v for k, v in row.items()}
        gaps = [k for k in ("lessons", "practice", "reserved", "families") if not counts[k]]
        result.append({"skill_id": skill, **counts, "gaps": gaps})
    return {"scope": "resolved_inventory_not_student_eligibility_or_certification",
            "skills": len(skills), "issues": dict(issues), "coverage": result,
            "totals": {k: sum(r[k] for r in result) for k in
                       ("lessons", "practice", "reserved", "unmapped_reserved")},
            "limitations": ["Lesson metadata gate is not full content review.",
                            "Practice inventory includes formats not yet launchable.",
                            "Reserved inventory is the existing single-choice path.",
                            "Family counts are per skill, not proof of unseen availability.",
                            "Cognitive protocol inventory is excluded."]}



def domain_report(report, practice, protocol, protocol_item):
    """Count actionable formats and reviewed repair paths, never expose private payloads."""
    from app.services.repair_route_matching import route_possible
    coverage = {row["skill_id"]: row for row in report["coverage"]}
    known = set(coverage)
    # A duplicate identity must not satisfy a coverage requirement.
    ids = Counter(x.get("id") for x in practice if isinstance(x, dict) and isinstance(x.get("id"), str) and x["id"])
    launchable = Counter(x["skill_id"] for x in practice if isinstance(x, dict)
                         and isinstance(x.get("id"), str) and x["id"] and ids[x["id"]] == 1
                         and isinstance(x.get("skill_id"), str) and x["skill_id"] in known and x.get("format") == "single")
    protocol_ids = Counter(x["id"] for x in protocol if isinstance(x, dict) and isinstance(x.get("id"), str) and x["id"])
    paths = defaultdict(lambda: defaultdict(set))
    for item in protocol:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"] or protocol_ids[item["id"]] != 1:
            continue
        skill = item.get("skill_id")
        if not isinstance(skill, str) or skill not in known:
            continue
        mapping = protocol_item(item)
        if mapping:
            paths[(skill, mapping["discriminator"])][mapping["role"]].add(mapping["family"])
    repair_ready = set()
    for (skill, _), roles in paths.items():
        d, i, r = (roles[k] for k in ("diagnostic", "intervention", "retest"))
        if route_possible(roles, {"diagnostic":2,"intervention":1,"retest":2}):
            repair_ready.add(skill)
    domains = defaultdict(lambda: {"skills": 0, "lesson_covered": 0, "launchable_practice_covered": 0,
                                    "independent_check_covered": 0, "six_families_covered": 0,
                                    "repair_path_covered": 0, "complete_inventory_path": 0})
    gaps = []
    for skill, row in sorted(coverage.items()):
        domain = domains[skill.split(".", 1)[0]]
        flags = {"lesson_covered": bool(row["lessons"]),
                 "launchable_practice_covered": bool(launchable[skill] and row["practice"]),
                 "independent_check_covered": bool(row["reserved"]),
                 "six_families_covered": row["families"] >= 6,
                 "repair_path_covered": skill in repair_ready}
        domain["skills"] += 1
        for k, value in flags.items():
            domain[k] += int(value)
        domain["complete_inventory_path"] += int(all(flags.values()))
        missing = [k for k, value in flags.items() if not value]
        if missing:
            gaps.append({"skill_id": skill, "missing": missing})
    return {"domains": dict(sorted(domains.items())), "skill_gaps": gaps,
            "scope": "inventory_only_not_learner_readiness_or_release_certification",
            "limitations": ["Six mapped families is an inventory threshold, not mastery.",
                            "Repair path counts do not guarantee availability to a learner.",
                            "Only single-choice practice is counted as launchable in this audit."]}

async def run():
    from app.database import get_session_factory
    from app.content.curriculum.registry import LESSON_SLUGS, get_lesson_dict
    from app.content.lesson_access import lesson_available, lesson_skill_id
    from app.services.skill_taxonomy import all_canonical_ids
    from app.services.question_store import find, reserved_assessment_items, cognitive_protocol_items
    from app.services.cognitive_evidence import mapping_snapshot
    from app.services.cognitive_protocol import protocol_item
    lessons = set()
    for slug in LESSON_SLUGS:
        raw = get_lesson_dict(slug)
        if lesson_available(raw, slug):
            identity = raw.get("lesson_id") or raw.get("id") or raw.get("slug") or slug
            lessons.add((identity, lesson_skill_id(raw)))
    async with get_session_factory()() as session:
        practice = await find(session=session)
        reserved = await reserved_assessment_items(session)
        protocol = await cognitive_protocol_items(session, None)
    report = summarize(all_canonical_ids(), lessons, practice, reserved, mapping_snapshot)
    report['domain_coverage'] = domain_report(report, practice, protocol, protocol_item)
    return report


if __name__ == "__main__":
    import asyncio
    print(json.dumps(asyncio.run(run()), indent=2))
