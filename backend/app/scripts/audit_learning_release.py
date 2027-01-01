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
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_public import public_lesson_content, _PRIVATE_KEYS
from app.services.skill_taxonomy import is_canonical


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


def embedded_choice_fingerprint(question):
    """Exact choice family across roles, including reordered choices."""
    prompt = question.get("question") or question.get("prompt")
    options = question.get("options")
    if (not isinstance(prompt, str) or not prompt.strip() or not isinstance(options, list)
            or len(options) < 2 or any(not isinstance(o, str) or not o.strip() for o in options)):
        return None
    return digest({"prompt": prompt.strip(), "options": sorted(o.strip() for o in options)})


def embedded_choice_evidence(lesson_rows):
    """Review-only evidence from existing embedded questions; no key export."""
    families = defaultdict(list)
    identities = defaultdict(list)
    counts = Counter()
    for slug, row in lesson_rows:
        if not isinstance(row, dict):
            continue
        for role, group in choice_groups(row).items():
            for index, question in enumerate(group):
                counts[role] += 1
                if not isinstance(question, dict):
                    continue
                qid = question.get("id")
                owner = {"lesson_id": slug, "role": role, "index": index,
                         "question_id": qid if isinstance(qid, str) else None}
                if isinstance(qid, str) and qid:
                    identities[qid].append(owner)
                if (family := embedded_choice_fingerprint(question)) is not None:
                    families[family].append(owner)
    repeated = {key: owners for key, owners in families.items() if len(owners) > 1}
    cross_role = {key: owners for key, owners in repeated.items()
                  if {o["role"] for o in owners} == {"interactive_practice", "assessment"}}
    return {
        "records_by_role": dict(counts),
        "distinct_question_ids": len(identities),
        "missing_question_ids": sum(counts.values()) - sum(len(x) for x in identities.values()),
        "repeated_question_ids": {key: owners for key, owners in identities.items() if len(owners) > 1},
        "repeated_exact_choice_families": len(repeated),
        "cross_role_exact_choice_families": cross_role,
        "affected_assessment_lesson_ids": sorted({o["lesson_id"] for owners in cross_role.values()
                                                    for o in owners if o["role"] == "assessment"}),
        "publication_authorized": False,
    }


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
    for path in sorted(set(INTAKE.glob("kinetic*.json")) | set(INTAKE.glob("forge_prd*.json")) | {p for p in DRAFT_FILES if p.is_file()}):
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
    lesson_rows = []
    for slug in sorted(all_ids):
        row = get_lesson_dict(slug) if slug in registered else staged[slug]
        item = inspect_lesson(slug, row, registered=slug in registered,
                              source=sources.get(slug, "registry_or_world"))
        entries.append(item)
        lesson_rows.append((slug, staged.get(slug, row)))
        if isinstance(row, dict):
            for group in choice_groups(row).values():
                for q in group:
                    if isinstance(q, dict):
                        prompt = text_key(q.get("question") or q.get("prompt"))
                        if prompt:
                            owners[prompt].add(slug)
    duplicate_ids = {slug for ids in owners.values() if len(ids) > 1 for slug in ids}
    choice_evidence = embedded_choice_evidence(lesson_rows)
    cross_role_affected = set(choice_evidence["affected_assessment_lesson_ids"])
    repeated_id_affected = {owner["lesson_id"] for owners in choice_evidence["repeated_question_ids"].values()
                            for owner in owners}
    for item in entries:
        if item["lesson_id"] in cross_role_affected:
            item["blockers"] = sorted(set(item["blockers"] + ["assessment_choice_family_reused_in_formative"]))
            item["automated_checks_clear"] = False
        if item["lesson_id"] in repeated_id_affected:
            item["blockers"] = sorted(set(item["blockers"] + ["embedded_question_id_reused"]))
            item["automated_checks_clear"] = False
        if item["lesson_id"] in duplicate_ids:
            item["findings"] = sorted(set(item["findings"] + ["cross_lesson_exact_prompt_reuse"]))
    return {
        "scope": "Canonical lesson registry/world slugs and consolidated Kinetic/Forge staged lesson JSON; not the entire question bank.",
        "registered_slugs": len(registered),
        "staged_kinetic_records": len(staged),
        "unregistered_staged_records": len(set(staged) - registered),
        "registered_intake_files": len(registered_files),
        "missing_intake_files": sorted(p.name for p in DRAFT_FILES if not p.is_file()),
        "total_audited": len(entries),
        "embedded_choice_evidence": choice_evidence,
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
    summary = {k: v for k, v in report.items() if k not in {"lessons", "embedded_choice_evidence"}}
    evidence = report["embedded_choice_evidence"]
    summary["embedded_choice_evidence"] = {
        **{k: v for k, v in evidence.items()
           if k not in {"repeated_question_ids", "cross_role_exact_choice_families", "affected_assessment_lesson_ids"}},
        "repeated_question_ids": len(evidence["repeated_question_ids"]),
        "cross_role_exact_choice_families": len(evidence["cross_role_exact_choice_families"]),
        "affected_assessment_lessons": len(evidence["affected_assessment_lesson_ids"]),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
