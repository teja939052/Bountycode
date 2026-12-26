"""Read-only release inventory. A report is evidence of checks, NOT release approval.

Run from backend: python -m app.scripts.audit_learning_release --output lesson-release-audit.json
No database writes, trust promotion, user activity, or grading-key export.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re

from app.content.curriculum.kinetic_intake import INTAKE, DRAFT_FILES
from app.content.curriculum.registry import LESSON_SLUGS, get_lesson_dict
from app.content.curriculum_manifest import (
    INSTRUCTIONAL_INTENT,
    SIMULATION_ENGINE_TYPES,
    WIDGET_TYPES,
)
from app.content.lesson_access import lesson_available
from app.content.lesson_package import LessonPackage, validate_lesson_package
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_public import public_lesson_content, _PRIVATE_KEYS
from app.services.skill_taxonomy import all_canonical_ids, is_canonical


def text_key(value):
    return " ".join(str(value or "").casefold().split())


def digest(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True, ensure_ascii=False,
                                      separators=(",", ":")).encode()).hexdigest()


PACKAGE_DIR = Path(__file__).resolve().parents[1] / "content" / "lesson_packages"
REVIEWED_STATES = {"HUMAN_REVIEWED", "TRUSTED", "APPROVED"}
PUBLISHED_STATES = {"PUBLISHED", "RELEASE_ELIGIBLE", "DEPLOYED"}


def inspect_versioned_package(path: Path, *, skill_ids=None):
    """Audit one versioned lesson package without opening its release gate.

    The package schema is the authoring contract, but schema validity is not
    content approval. This function deliberately returns separate structural,
    review, and release signals so callers cannot mistake a parsed package for
    a trusted lesson.
    """
    skill_ids = set(skill_ids or all_canonical_ids())
    raw = json.loads(path.read_text(encoding="utf-8"))
    item = {
        "package_file": path.name,
        "lesson_id": raw.get("lesson_id") if isinstance(raw, dict) else None,
        "source_sha256": digest(raw),
        "schema_valid": False,
        "canonical_contract_valid": False,
        "automated_checks_clear": False,
        "reviewed": False,
        "release_eligible": False,
        "review_status": raw.get("review_status") or raw.get("review_state") if isinstance(raw, dict) else None,
        "release_status": raw.get("release_status") or raw.get("publication_status") if isinstance(raw, dict) else None,
        "blockers": [],
        "findings": [],
    }
    if not isinstance(raw, dict):
        item["blockers"].append("package_not_an_object")
        return item
    if raw.get("lesson_id") != path.stem:
        item["blockers"].append("filename_id_mismatch")

    try:
        package = LessonPackage.model_validate(raw)
    except Exception as exc:  # Pydantic exposes multiple validation error types.
        item["blockers"].append("schema_validation_failed")
        item["schema_error"] = str(exc).splitlines()[0]
        return item

    item["schema_valid"] = True
    validation_errors = validate_lesson_package(
        package,
        skill_ids=skill_ids,
        widget_ids=set(WIDGET_TYPES),
        engine_ids=set(SIMULATION_ENGINE_TYPES),
        intent_ids=set(INSTRUCTIONAL_INTENT),
        prerequisite_skills=skill_ids,
    )
    item["validation_errors"] = [error.model_dump() for error in validation_errors]
    item["canonical_contract_valid"] = not validation_errors
    if validation_errors:
        item["blockers"].append("canonical_contract_invalid")

    scored = [activity for activity in package.activities if activity.scored]
    teaching = [activity for activity in package.activities if not activity.scored]
    intents = {activity.intent for activity in package.activities}
    if not scored:
        item["blockers"].append("independent_assessment_missing")
    if "transfer" not in intents and not package.personalization_metadata.get("transfer_suitable"):
        item["blockers"].append("transfer_evidence_contract_missing")
    if any(len(activity.hints) < 2 for activity in teaching):
        item["findings"].append("progressive_hints_missing")
    if not package.personalization_metadata.get("canonical_skill"):
        item["findings"].append("canonical_skill_not_repeated_in_metadata")

    missing_metadata = [
        key for key in ("source_provenance", "review_status", "release_status")
        if not raw.get(key)
    ]
    if missing_metadata:
        item["blockers"].append("release_metadata_missing")
        item["missing_release_metadata"] = missing_metadata

    item["automated_checks_clear"] = item["schema_valid"] and item["canonical_contract_valid"]
    item["reviewed"] = item["review_status"] in REVIEWED_STATES
    item["release_eligible"] = (
        item["automated_checks_clear"]
        and item["reviewed"]
        and item["release_status"] in PUBLISHED_STATES
        and not item["blockers"]
    )
    return item


def audit_versioned_packages(package_dir: Path = PACKAGE_DIR):
    """Return an evidence report for versioned lesson-package files."""
    skill_ids = set(all_canonical_ids())
    items = []
    by_id = defaultdict(list)
    paths = sorted(package_dir.glob("*.json"))
    for path in paths:
        try:
            item = inspect_versioned_package(path, skill_ids=skill_ids)
        except (OSError, json.JSONDecodeError) as exc:
            item = {
                "package_file": path.name,
                "lesson_id": None,
                "source_sha256": None,
                "schema_valid": False,
                "canonical_contract_valid": False,
                "automated_checks_clear": False,
                "reviewed": False,
                "release_eligible": False,
                "blockers": ["package_read_failed"],
                "findings": [],
                "error": str(exc),
            }
        items.append(item)
        if item.get("lesson_id"):
            by_id[item["lesson_id"]].append(item)

    for lesson_id, records in by_id.items():
        if len(records) > 1:
            for record in records:
                record["blockers"] = sorted(set(record["blockers"] + ["duplicate_lesson_id"]))
                record["release_eligible"] = False

    return {
        "scope": "Versioned lesson packages under backend/app/content/lesson_packages; no publication or trust promotion",
        "package_files": len(paths),
        "unique_lesson_ids": len(by_id),
        "schema_valid": sum(bool(item["schema_valid"]) for item in items),
        "canonical_contract_valid": sum(bool(item["canonical_contract_valid"]) for item in items),
        "automated_checks_clear": sum(bool(item["automated_checks_clear"]) for item in items),
        "human_reviewed": sum(bool(item["reviewed"]) for item in items),
        "release_eligible": sum(bool(item["release_eligible"]) for item in items),
        "blockers": dict(Counter(blocker for item in items for blocker in item["blockers"])),
        "findings": dict(Counter(finding for item in items for finding in item["findings"])),
        "packages": items,
    }


def private_paths(value, path="$"):
    if isinstance(value, dict):
        for key, item in value.items():
            child = f"{path}.{key}"
            if key in _PRIVATE_KEYS:
                yield child
            yield from private_paths(item, child)
    elif isinstance(value, list):
        for i, item in enumerate(value):
            yield from private_paths(item, f"{path}[{i}]")


def choice_groups(raw):
    groups = {}
    for key in ("interactive_practice", "assessment"):
        val = raw.get(key, [])
        if isinstance(val, dict):
            val = val.get("questions", [])
        groups[key] = val if isinstance(val, list) else []
    return groups


def inspect_lesson(slug, row, *, registered, source):
    blockers = []
    findings = []
    if not isinstance(row, dict):
        return {"lesson_id": slug, "registered": registered, "source": source,
                "blockers": ["invalid_lesson"], "findings": [], "release_candidate": False}
    skill = row.get("skill_id") or row.get("canonical_skill") or row.get("srs_concept_tag")
    if not isinstance(skill, str) or not is_canonical(skill):
        blockers.append("canonical_skill_missing_or_invalid")
    if not registered:
        blockers.append("not_registered")
    serving = lesson_available(row, slug, preview=False)
    if not serving:
        blockers.append("production_gate_closed")
    if row.get("review_state") == "unverified" or row.get("trust_status") == "UNVERIFIED":
        blockers.append("independent_review_not_recorded")
    try:
        public = public_lesson_content(adapt_for_lesson_player(row, slug))
        if list(private_paths(public)):
            blockers.append("structured_private_data_in_public_projection")
    except (ValueError, TypeError, KeyError, AttributeError, IndexError):
        blockers.append("runtime_adapter_rejected")
    example = row.get("worked_example")
    if not isinstance(example, dict):
        example = {}
    lenses = example.get("language_lenses")
    if row.get("domain") == "dsa" and slug.startswith("kinetic."):
        if not isinstance(lenses, dict) or set(lenses) != {"c", "cpp", "python", "java"}:
            blockers.append("four_language_instruction_missing")
        elif any(not isinstance(lens, dict) or not lens.get("compile_standard")
                 or not lens.get("teaching_cases") for lens in lenses.values()):
            blockers.append("executable_language_cases_missing")
    if example.get("code") and (not example.get("compile_standard") or
                                not isinstance(example.get("expected_stdout"), str)):
        findings.append("worked_code_execution_contract_incomplete")
    if row.get("activity_design", {}).get("status") == "SPEC_ONLY":
        blockers.append("interactive_activity_spec_only")
    if row.get("teaching_mode") == "interactive_lab":
        findings.append("interactive_lab_requires_browser_verification")
    groups = choice_groups(row)
    prompts = {}
    for kind, questions in groups.items():
        prompts[kind] = set()
        for q in questions:
            if not isinstance(q, dict):
                blockers.append("invalid_choice_record")
                continue
            prompt = text_key(q.get("question") or q.get("prompt"))
            if prompt:
                prompts[kind].add(prompt)
            options = q.get("options")
            idx = q.get("correct_index")
            if options is not None and (not isinstance(options, list) or
                 len(options) < 2 or type(idx) is not int or not 0 <= idx < len(options)):
                blockers.append("invalid_choice_key")
            if options is not None and not q.get("hints"):
                findings.append("choice_hint_missing")
    if prompts["interactive_practice"] & prompts["assessment"]:
        blockers.append("practice_assessment_exact_reuse")
    if text_key(example.get("problem")) in prompts["interactive_practice"]:
        findings.append("worked_example_reused_as_practice")
    if text_key(example.get("problem")) in prompts["assessment"]:
        blockers.append("worked_example_reused_as_assessment")
    return {
        "lesson_id": slug, "source": source, "registered": registered,
        "domain": row.get("domain"), "skill_id": skill, "sha256": digest(row),
        "trust_status": row.get("trust_status"), "publication_status": row.get("publication_status"),
        "production_gate_open": serving, "blockers": sorted(set(blockers)),
        "findings": sorted(set(findings)),
        "automated_checks_clear": not blockers,
        "release_candidate": False,  # Cannot establish human review, CI, deployment or semantic accuracy here.
    }


def build_report():
    entries = []
    owners = defaultdict(set)
    registered = set(LESSON_SLUGS)
    registered_files = {p.name for p in DRAFT_FILES}
    sources = {}
    staged = {}
    for path in sorted(INTAKE.glob("kinetic*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            continue
        for row in data:
            if not isinstance(row, dict) or not str(row.get("lesson_id", "")).startswith("kinetic."):
                continue
            slug = row["lesson_id"]
            if slug in staged:
                raise ValueError(f"Duplicate staged identity: {slug}")
            staged[slug] = row
            sources[slug] = path.name
    all_ids = registered | set(staged)
    for slug in sorted(all_ids):
        row = get_lesson_dict(slug) if slug in registered else staged[slug]
        item = inspect_lesson(slug, row, registered=slug in registered,
                              source=sources.get(slug, "registry_or_world"))
        entries.append(item)
        if isinstance(row, dict):
            for group in choice_groups(row).values():
                for q in group:
                    if isinstance(q, dict):
                        prompt = text_key(q.get("question") or q.get("prompt"))
                        if prompt:
                            owners[prompt].add(slug)
    duplicate_ids = {slug for ids in owners.values() if len(ids) > 1 for slug in ids}
    for item in entries:
        if item["lesson_id"] in duplicate_ids:
            item["findings"] = sorted(set(item["findings"] + ["cross_lesson_exact_prompt_reuse"]))
    package_report = audit_versioned_packages()
    return {
        "scope": "Canonical lesson registry/world slugs and consolidated Kinetic staged lesson JSON; not the entire question bank.",
        "registered_slugs": len(registered),
        "staged_kinetic_records": len(staged),
        "unregistered_staged_records": len(set(staged) - registered),
        "registered_intake_files": len(registered_files),
        "missing_intake_files": sorted(p.name for p in DRAFT_FILES if not p.is_file()),
        "total_audited": len(entries),
        "production_gate_open": sum(bool(x.get("production_gate_open")) for x in entries),
        "automated_checks_clear": sum(bool(x.get("automated_checks_clear")) for x in entries),
        "release_candidates_certified": 0,
        "blockers": dict(Counter(b for x in entries for b in x["blockers"])),
        "findings": dict(Counter(b for x in entries for b in x["findings"])),
        "versioned_lesson_packages": package_report,
        "lessons": entries,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = build_report()
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    summary = {k: v for k, v in report.items() if k not in {"lessons", "versioned_lesson_packages"}}
    summary["versioned_lesson_packages"] = {
        k: v for k, v in report["versioned_lesson_packages"].items() if k != "packages"
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
