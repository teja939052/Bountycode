"""Audit the actual source-bound 400-record checkpoint batch, no writes."""
from collections import Counter
import json

from app.content.curriculum.kinetic_intake import load_kinetic_intake
from app.content.curriculum.mission_rollout import MANIFEST, validate_checkpoint_batch
from app.content.curriculum.registry import LESSON_SLUGS, get_lesson_dict
from app.content.lesson_access import lesson_skill_id
from app.scripts.audit_learning_release import inspect_lesson
from app.services.prerequisite_graph import SKILL_PREREQUISITES, validate_prerequisite_graph
from app.services.concept_assessment_scope import lesson_identity, matches_scope
from app.services.question_release import normalize_question
from pathlib import Path

CONCEPT_BANK = Path(__file__).resolve().parents[1] / "app/data/releases/concept_interview_candidates.json"

def assessment_draft_inventory(ids, records):
    """Inventory only; a structurally valid draft is never assessment supply."""
    scopes = {slug:lesson_identity(records[slug], slug, lesson_skill_id(records[slug])) for slug in ids}
    valid, invalid = Counter(), []
    doc = json.loads(CONCEPT_BANK.read_text(encoding="utf-8"))
    if doc.get("status") != "UNVERIFIED_UNPUBLISHED":
        raise ValueError("Unexpected draft-bank status")
    for raw in doc["questions"]:
        slug = (raw.get("lesson_scope") or {}).get("slug")
        if slug not in scopes:
            continue
        try:
            if not scopes[slug] or not matches_scope(normalize_question(raw), scopes[slug]):
                raise ValueError("Scope mismatch")
            valid[slug] += 1
        except (KeyError, ValueError, TypeError):
            invalid.append({"id":raw.get("id"), "lesson_id":slug})
    return {"structurally_valid_draft_items":sum(valid.values()),
            "modules_with_draft_items":len(valid),
            "modules_without_valid_draft_items":[slug for slug in ids if not valid[slug]],
            "invalid_draft_items":invalid,
            "live_eligible_question_supply":"not_verified"}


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
        "prerequisite_graph_errors": validate_prerequisite_graph(),
        "assessment_draft_inventory": assessment_draft_inventory(ids, records),
        "blockers": dict(gaps), "findings": dict(findings),
        "modules_by_checkpoint": groups,
        "entries": rows,
    }


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
