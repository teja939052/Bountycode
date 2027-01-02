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
from app.content.curriculum.registry import AMBIGUOUS_LESSON_SLUGS, LESSON_SLUGS, get_lesson_dict
from app.content.lesson_access import lesson_available, lesson_skill_id
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_public import public_lesson_content, _PRIVATE_KEYS
from app.services.skill_taxonomy import is_canonical
from app.services.question_release import exact_choice_family, normalize_question, digest as question_digest
from app.services.cognitive_evidence import mapping_snapshot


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
    return exact_choice_family(question)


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


def assessment_recovery_inventory(lesson_rows, choice_evidence, banks, exposed):
    """Read-only operator inventory; never assign questions or infer a mapping.

    A candidate in the exact skill may need family review, correctness review,
    publication, or a fresh variant. Source inventory alone proves none of them.
    """
    affected = set(choice_evidence["affected_assessment_lesson_ids"])
    groups = defaultdict(set)
    for family, owners in choice_evidence["cross_role_exact_choice_families"].items():
        for owner in owners:
            if owner["role"] == "assessment":
                groups[owner["lesson_id"]].add(family)
    targets = {slug: lesson_skill_id(row) for slug, row in lesson_rows if slug in affected}
    wanted = set(targets.values()) - {None}
    candidates = defaultdict(list)
    excluded = Counter()
    for bank, rows in banks:
        for raw in rows:
            if raw.get("assessment_only") is not True:
                continue
            binding = raw.get("candidate_binding")
            skill = binding.get("skill_id") if isinstance(binding, dict) else None
            if not isinstance(skill, str) or not is_canonical(skill):
                excluded["missing_exact_candidate_binding"] += 1
                continue
            if skill not in wanted:
                excluded["outside_affected_skills"] += 1
                continue
            try:
                q = normalize_question(raw)
                source_hash = question_digest(raw)
            except (ValueError, TypeError):
                excluded["invalid_source_contract"] += 1
                continue
            family = exact_choice_family(q)
            if q.get("format") != "single" or not family:
                excluded["unsupported_independent_choice_format"] += 1
                continue
            if family in exposed:
                excluded["already_exposed_in_lesson"] += 1
                continue
            version, minutes = binding.get("version"), binding.get("estimated_minutes")
            if not isinstance(version, str) or not version.strip() or type(minutes) is not int or not 1 <= minutes <= 120:
                excluded["invalid_candidate_binding"] += 1
                continue
            mapping = mapping_snapshot({**q, "skill_id": skill})
            candidates[skill].append({"source_bank": bank, "question_id": q["id"],
                                      "source_sha256": source_hash, "choice_fingerprint": family,
                                      "version": version, "reviewed_mapping_present": mapping is not None})
    skills = []
    for skill in sorted(wanted):
        lessons = [{"lesson_id": slug, "exposed_check_families": len(groups[slug])}
                   for slug in sorted(targets) if targets[slug] == skill]
        pool = candidates[skill]
        skills.append({"skill_id": skill, "lessons": lessons,
                       "distinct_exact_candidate_fingerprints": len({c["choice_fingerprint"] for c in pool}),
                       "candidates_for_operator_review": pool})
    return {
        "affected_lessons": len(affected), "affected_canonical_skills": len(wanted),
        "lessons_without_exact_skill": sorted(slug for slug, skill in targets.items() if not skill),
        "skills_with_source_candidates": sum(bool(s["candidates_for_operator_review"]) for s in skills),
        "lessons_with_source_candidates_in_same_skill": sum(len(s["lessons"]) for s in skills if s["candidates_for_operator_review"]),
        "excluded_source_records": dict(excluded), "skills": skills,
        "independent_replacements_certified": 0, "publication_authorized": False,
    }


def inspect_recovery_supply(lesson_rows, choice_evidence):
    from app.services.question_store import ALLOWED_BANKS, _bank_index
    from app.services.lesson_choice_exposure import lesson_choice_fingerprints
    banks, missing = [], []
    for bank in sorted(ALLOWED_BANKS):
        try:
            banks.append((bank, _bank_index(bank).values()))
        except (OSError, ValueError, TypeError):
            missing.append(bank)
    exposed = set(lesson_choice_fingerprints()) | set(choice_evidence["cross_role_exact_choice_families"])
    report = assessment_recovery_inventory(lesson_rows, choice_evidence, banks, exposed)
    return {**report, "banks_scanned": len(banks), "unavailable_banks": missing,
            "scope": "Allowed repository source banks only; no live DB publication or semantic family verification."}


def inspect_journey_projection(raw, public):
    """Inspect real adapted learner content, not human review or browser evidence.

    The current player renders embedded checks as formative; independent
    eligibility, repair, retest, retrieval and persisted progress require the
    authenticated server path. A source field cannot certify those stages.
    """
    steps = public.get("steps", []) if isinstance(public, dict) else []
    steps = [step for step in steps if isinstance(step, dict)] if isinstance(steps, list) else []
    def kind(step):
        return step.get("step_type") or step.get("type")
    step_ids = [step.get("step_id") or step.get("id") for step in steps]
    assessment = public.get("assessment") if isinstance(public, dict) else None
    checks = assessment.get("questions", []) if isinstance(assessment, dict) else assessment
    checks = checks if isinstance(checks, list) else []
    replay = any(isinstance(step.get("example_visual"), dict) and
                 len(step["example_visual"].get("frames", [])) >= 2 for step in steps)
    comparisons = any(isinstance(step.get("teaching_cases"), list) and
                      len(step["teaching_cases"]) >= 2 for step in steps)
    explicit_prediction = any(kind(step) in {"predict", "predict_output"} for step in steps)
    practice = [step for step in steps if kind(step) == "practice" and step.get("options")]
    return {
        "public_steps": len(steps),
        "stable_unique_step_ids": bool(steps) and all(isinstance(i, str) and i for i in step_ids)
                                 and len(set(step_ids)) == len(step_ids),
        "structured_private_fields_absent": isinstance(public, dict) and not bool(list(private_paths(public))),
        "concept_step_present": any(kind(step) in {"explain", "discover"} and step.get("content") for step in steps),
        "worked_example_replay_present": replay,
        "multiple_teaching_cases_present": comparisons,
        "language_comparison_present": any(isinstance(step.get("language_lenses"), dict) and
                                           len(step["language_lenses"]) >= 2 for step in steps),
        "explicit_prediction_step_present": explicit_prediction,
        "prediction_replay_or_cases_present": replay or comparisons or explicit_prediction,
        "interactive_step_present": any(kind(step) in {"interactive", "ct_interactive", "manipulate",
                                         "code_lab", "sql_lab", "debug_choice", "order_steps"} for step in steps),
        "formative_quiz_steps": len(practice),
        "formative_quiz_hints_present": bool(practice) and all(bool(step.get("hints")) for step in practice),
        "embedded_check_questions": len(checks),
        "embedded_check_role": "FORMATIVE_ONLY" if checks else "ABSENT",
        "transfer_step_present": any(kind(step) == "transfer" or
                                     str(step.get("step_id", "")).endswith(":transfer") for step in steps),
        "source_srs_cards_present": bool(public.get("srs_cards")) if isinstance(public, dict) else False,
        "runtime_evidence": {
            "browser_interaction_and_compare": "NOT_EXECUTED_BY_SOURCE_AUDIT",
            "independent_assessment": "REQUIRES_AUTHENTICATED_ELIGIBLE_ENCOUNTER",
            "diagnostic_probe_repair_fresh_retest": "REQUIRES_AUTHENTICATED_EVIDENCE",
            "retrieval_revision": "REQUIRES_DURABLE_RETRIEVAL_EVIDENCE",
            "progress_overview_today_weekly_oa": "REQUIRES_DURABLE_LEARNER_JOURNEY",
            "release": "NOT_CERTIFIED",
        }
    }


def summarize_journey(entries):
    projections = [row["journey_projection"] for row in entries if row.get("journey_projection")]
    booleans = ("stable_unique_step_ids", "structured_private_fields_absent", "concept_step_present",
                "worked_example_replay_present", "multiple_teaching_cases_present", "language_comparison_present",
                "explicit_prediction_step_present", "prediction_replay_or_cases_present", "interactive_step_present",
                "formative_quiz_hints_present", "transfer_step_present", "source_srs_cards_present")
    return {
        "projected_lesson_rows": len(projections),
        "projection_rejected_or_missing": len(entries) - len(projections),
        **{key: sum(bool(row[key]) for row in projections) for key in booleans},
        "lessons_with_formative_quiz_steps": sum(row["formative_quiz_steps"] > 0 for row in projections),
        "lessons_with_embedded_formative_check": sum(row["embedded_check_questions"] > 0 for row in projections),
        "independent_assessment_certified_by_source_audit": 0,
        "end_to_end_journeys_certified_by_source_audit": 0,
    }


def inspect_lesson(slug, row, *, registered, source):
    blockers = []
    findings = []
    if not isinstance(row, dict):
        return {"lesson_id": slug, "registered": registered, "source": source,
                "blockers": ["invalid_lesson"], "findings": [], "release_candidate": False}
    skill = lesson_skill_id(row)
    if not isinstance(skill, str) or not is_canonical(skill):
        blockers.append("canonical_skill_missing_or_invalid")
    if not registered:
        blockers.append("not_registered")
    serving = lesson_available(row, slug, preview=False)
    if not serving:
        blockers.append("production_gate_closed")
    if row.get("review_state") == "unverified" or row.get("trust_status") == "UNVERIFIED":
        blockers.append("independent_review_not_recorded")
    journey = None
    try:
        public = public_lesson_content(adapt_for_lesson_player(row, slug))
        journey = inspect_journey_projection(row, public)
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
    answer_map = row.get("deterministic_answer_key")
    if isinstance(answer_map, dict):
        for question in groups["assessment"]:
            if not isinstance(question, dict):
                continue
            item_id = question.get("id")
            mapped, graded = answer_map.get(item_id), question.get("correct_index")
            if type(mapped) is int and type(graded) is int and mapped != graded:
                blockers.append("assessment_answer_map_mismatch")
    if text_key(example.get("problem")) in prompts["interactive_practice"]:
        findings.append("worked_example_reused_as_practice")
    if text_key(example.get("problem")) in prompts["assessment"]:
        blockers.append("worked_example_reused_as_assessment")
    return {
        "lesson_id": slug, "source": source, "registered": registered,
        "domain": row.get("domain"), "skill_id": skill, "sha256": digest(row),
        "trust_status": row.get("trust_status"), "publication_status": row.get("publication_status"),
        "production_gate_open": serving, "journey_projection": journey, "blockers": sorted(set(blockers)),
        "findings": sorted(set(findings)),
        "automated_checks_clear": not blockers,
        "release_candidate": False,  # Cannot establish human review, CI, deployment or semantic accuracy here.
    }


def bank_source_inventory(backend_root):
    """Count declared bank source files; do not imply release eligibility."""
    from app.services.question_governance import BANK_OWNERSHIP
    from app.services.skill_taxonomy import CANONICAL_SKILL_DOMAINS, is_canonical
    inventory = []
    skill_counts = Counter()
    skill_banks = defaultdict(set)
    unmapped_records = 0
    for declaration in BANK_OWNERSHIP:
        relative = declaration.get("bank")
        if not isinstance(relative, str) or not relative:
            continue
        path = (backend_root / relative).resolve()
        if not path.is_relative_to(backend_root.resolve()):
            inventory.append({"bank": relative, "status": "invalid_path", "records": None})
            continue
        row = {"bank": relative, "owner": declaration.get("owner"), "declared_trust": declaration.get("trust")}
        if not path.is_file():
            inventory.append({**row, "status": "missing_source", "records": None})
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8-sig"))
            records = payload.get("questions") if isinstance(payload, dict) else payload
            if not isinstance(records, list):
                raise ValueError("unsupported bank envelope")
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            inventory.append({**row, "status": "invalid_source", "records": None})
            continue
        ids = {item.get("id") for item in records if isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"]}
        for item in records:
            skill = item.get("skill_id") if isinstance(item, dict) else None
            if isinstance(skill, str) and is_canonical(skill):
                skill_counts[skill] += 1
                skill_banks[skill].add(relative)
            else:
                unmapped_records += 1
        inventory.append({**row, "status": "present", "records": len(records), "unique_nonempty_ids": len(ids)})
    all_skills = [domain + "." + subskill for domain, subs in CANONICAL_SKILL_DOMAINS.items() for subskill in subs]
    return {"declared_banks": len(inventory),
            "present_banks": sum(row["status"] == "present" for row in inventory),
            "missing_banks": [row["bank"] for row in inventory if row["status"] == "missing_source"],
            "bank_records": sum(row["records"] or 0 for row in inventory),
            "canonical_skill_count": len(all_skills),
            "skills_with_source_records": sum(bool(skill_counts.get(skill)) for skill in all_skills),
            "skills_without_source_records": [skill for skill in all_skills if not skill_counts.get(skill)],
            "canonical_records_by_skill": dict(sorted(skill_counts.items())),
            "distinct_source_banks_by_skill": {skill: len(banks) for skill, banks in sorted(skill_banks.items())},
            "records_without_canonical_skill": unmapped_records,
            "banks": inventory, "release_eligible_count": None}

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
        if slug in AMBIGUOUS_LESSON_SLUGS:
            item["blockers"] = ["ambiguous_registry_identity"]
            item["production_gate_open"] = False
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
        "scope": "lesson_registry_world_and_kinetic_forge_staging_only",
        "question_bank_reconciled": False,
        "question_bank_reconciliation_status": "not_in_scope",
        "question_bank_source_inventory": bank_source_inventory(Path(__file__).resolve().parents[2]),
        "registered_slugs": len(registered),
        "staged_kinetic_records": len(staged),
        "unregistered_staged_records": len(set(staged) - registered),
        "registered_intake_files": len(registered_files),
        "missing_intake_files": sorted(p.name for p in DRAFT_FILES if not p.is_file()),
        "total_audited": len(entries),
        "embedded_choice_evidence": choice_evidence,
        "assessment_recovery": inspect_recovery_supply(lesson_rows, choice_evidence),
        "connected_journey_projection": summarize_journey(entries),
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
    summary = {k: v for k, v in report.items() if k not in {"lessons", "embedded_choice_evidence", "assessment_recovery"}}
    evidence = report["embedded_choice_evidence"]
    summary["embedded_choice_evidence"] = {
        **{k: v for k, v in evidence.items()
           if k not in {"repeated_question_ids", "cross_role_exact_choice_families", "affected_assessment_lesson_ids"}},
        "repeated_question_ids": len(evidence["repeated_question_ids"]),
        "cross_role_exact_choice_families": len(evidence["cross_role_exact_choice_families"]),
        "affected_assessment_lessons": len(evidence["affected_assessment_lesson_ids"]),
    }
    summary["assessment_recovery"] = {k: v for k, v in report["assessment_recovery"].items() if k != "skills"}
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
