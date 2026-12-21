"""Audit the actual source-bound 400-record checkpoint batch, no writes."""
from collections import Counter
import json

from app.content.curriculum.kinetic_intake import load_kinetic_intake
from app.content.curriculum.mission_rollout import MANIFEST, validate_checkpoint_batch
from app.content.curriculum.registry import LESSON_SLUGS, get_lesson_dict
from app.content.lesson_access import lesson_skill_id
from app.scripts.audit_learning_release import inspect_lesson
from app.services.prerequisite_graph import SKILL_PREREQUISITES


def audit():
    records = load_kinetic_intake()
    groups = validate_checkpoint_batch(json.loads(MANIFEST.read_text(encoding="utf-8")), records)
    ids = [slug for members in groups.values() for slug in members]
    registered = set(LESSON_SLUGS)
    rows = [inspect_lesson(slug, get_lesson_dict(slug), registered=slug in registered, source=MANIFEST.name)
            for slug in ids]
    gaps = Counter(gap for row in rows for gap in row["blockers"])
    findings = Counter(gap for row in rows for gap in row["findings"])
    return {
        "status": "DRAFT_REVIEW_ONLY",
        "modules": len(ids), "checkpoint_groups": len(groups),
        "domains": dict(Counter(records[s]["domain"] for s in ids)),
        "registered": sum(row["registered"] for row in rows),
        "release_eligible": sum(row["release_candidate"] for row in rows),
        "production_gate_open": sum(row["production_gate_open"] for row in rows),
        "explicit_lesson_prerequisites": sum(bool(records[s].get("prerequisites")) for s in ids),
        "skills_in_canonical_prerequisite_graph": sum(lesson_skill_id(records[s]) in SKILL_PREREQUISITES for s in ids),
        "skills_with_graph_prerequisites": sum(bool(SKILL_PREREQUISITES.get(lesson_skill_id(records[s]), {}).get("prerequisites")) for s in ids),
        "blockers": dict(gaps), "findings": dict(findings),
        "modules_by_checkpoint": groups,
        "entries": rows,
    }


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
