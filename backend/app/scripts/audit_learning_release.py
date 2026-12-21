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
from app.content.lesson_access import lesson_available
from app.content.rollout_activity import activity_model
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_public import public_lesson_content, _PRIVATE_KEYS
from app.services.skill_taxonomy import is_canonical
from app.services.question_identity import choice_identity


def text_key(value):
    return " ".join(str(value or "").casefold().split())


def digest(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True, ensure_ascii=False,
                                      separators=(",", ":")).encode()).hexdigest()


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
    adapted = None
    try:
        adapted = adapt_for_lesson_player(row, slug)
        public = public_lesson_content(adapted)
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
        model = activity_model(row, slug)
        if model and adapted and any(s.get("activity_model") == model for s in adapted.get("steps", [])):
            findings.append("interactive_activity_implemented_requires_browser_verification")
            blockers.append("interactive_activity_browser_unverified")
        else:
            blockers.append("interactive_activity_spec_only")
    if row.get("teaching_mode") == "interactive_lab":
        findings.append("interactive_lab_requires_browser_verification")
    groups = choice_groups(row)
    prompts = {}
    seen_ids, seen_choices = set(), {}
    for kind, questions in groups.items():
        prompts[kind] = set()
        for q in questions:
            if not isinstance(q, dict):
                blockers.append("invalid_choice_record")
                continue
            item_id = q.get("id")
            if isinstance(item_id, str) and item_id:
                if item_id in seen_ids:
                    blockers.append("duplicate_choice_id_within_lesson")
                seen_ids.add(item_id)
            identity = choice_identity(q)
            if identity:
                key, answer = identity
                if key in seen_choices:
                    blockers.append("duplicate_choice_within_lesson")
                    if seen_choices[key] != answer:
                        blockers.append("conflicting_choice_key_within_lesson")
                else:
                    seen_choices[key] = answer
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
        steps = adapted.get("steps", []) if adapted else []
        prediction = next((i for i, step in enumerate(steps)
                           if step.get("step_type") == "practice" and
                           text_key(step.get("prompt")) == text_key(example.get("problem"))), None)
        reveal = next((i for i, step in enumerate(steps)
                       if step.get("step_id") == slug + ":example"), None)
        if prediction is not None and reveal is not None and prediction < reveal:
            findings.append("worked_example_prediction_before_reveal")
        else:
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
        "lessons": entries,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = build_report()
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "lessons"}, indent=2))


if __name__ == "__main__":
    main()
