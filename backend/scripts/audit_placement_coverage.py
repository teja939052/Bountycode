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
        if skill not in known:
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


async def run():
    from app.database import get_session_factory
    from app.content.curriculum.registry import LESSON_SLUGS, get_lesson_dict
    from app.content.lesson_access import lesson_available, lesson_skill_id
    from app.services.skill_taxonomy import all_canonical_ids
    from app.services.question_store import find, reserved_assessment_items
    from app.services.cognitive_evidence import mapping_snapshot
    lessons = set()
    for slug in LESSON_SLUGS:
        raw = get_lesson_dict(slug)
        if lesson_available(raw, slug):
            identity = raw.get("lesson_id") or raw.get("id") or raw.get("slug") or slug
            lessons.add((identity, lesson_skill_id(raw)))
    async with get_session_factory()() as session:
        practice = await find(session=session)
        reserved = await reserved_assessment_items(session)
    return summarize(all_canonical_ids(), lessons, practice, reserved, mapping_snapshot)


if __name__ == "__main__":
    import asyncio
    print(json.dumps(asyncio.run(run()), indent=2))
