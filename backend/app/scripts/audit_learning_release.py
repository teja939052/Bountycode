"""Read-only release inventory. A report is evidence of checks, NOT release approval.

Run from backend: python -m app.scripts.audit_learning_release --output lesson-release-audit.json
No database writes, trust promotion, user activity, or grading-key export.
"""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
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
from app.content.lesson_release import load_approvals
from app.services.skill_taxonomy import all_canonical_ids, is_canonical


def text_key(value):
    return " ".join(str(value or "").casefold().split())


def digest(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True, ensure_ascii=False,
                                      separators=(",", ":")).encode()).hexdigest()


def _is_nonempty(value):
    return value is not None and value != "" and value != [] and value != {}


@lru_cache(maxsize=1)
def _private_assessment_keys():
    """Load private assessment records without treating their labels as approval."""
    records = {}
    for path in sorted(INTAKE_DIR.rglob("*.json")):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        rows = raw if isinstance(raw, list) else []
        for row in rows:
            if not isinstance(row, dict):
                continue
            for key in ("assessment_ref", "assessment_id"):
                ref = row.get(key)
                if isinstance(ref, str) and ref.strip():
                    records.setdefault(ref, row)
    return records


def _module_sidecar(module_id, source_sha256, field):
    """Return hash-bound runtime evidence, if an explicit sidecar exists."""
    path = MODULE_EVIDENCE_DIR / f"{module_id}.json"
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(doc, dict) or doc.get("module_id") != module_id:
        return None
    if doc.get("source_sha256") != source_sha256:
        return None
    record = doc.get(field)
    if not isinstance(record, dict) or record.get("passed") is not True:
        return None
    if not isinstance(record.get("evidence_id"), str) or not record["evidence_id"].strip():
        return None
    return record


def _public_activity_evidence(package):
    """Check actual public teaching payloads, ignoring release metadata."""
    activities = [activity for activity in package.activities if not activity.scored]
    if not activities:
        return False, ["content_public_activity_missing"]
    if any(not activity.objective.strip() for activity in activities):
        return False, ["content_objective_missing"]
    if any(not activity.allowed_actions for activity in activities):
        return False, ["content_action_contract_missing"]
    if any(not _is_nonempty(activity.parameters) and not _is_nonempty(activity.completion_condition)
           for activity in activities):
        return False, ["content_runtime_payload_missing"]
    return True, []


def _acceptance_state(complete, evidence, blockers):
    return {
        "state": "complete" if complete else "blocked",
        "evidence": list(evidence),
        "blocker_ids": sorted(set(blockers)),
    }


def _not_applicable_state(reason):
    return {
        "state": "not_applicable",
        "evidence": [reason],
        "blocker_ids": [],
    }


# This smoke check tests the registered, bounded engine rather than inferring
# runtime support from manifest membership. Do not run authored code or
# assessment evaluation, and do not serialize private engine state/results.
_SMOKE_ENGINE_REQUIRED_FIELDS = {
    "programming_state_v1": ("program",),
    "relational_table_v1": ("tables",),
    "c_memory_v1": ("array_values", "base_address", "element_size"),
    "python_reference_v1": ("objects", "names"),
    "java_dispatch_v1": ("classes", "objects"),
    "java_reference_v1": ("variables",),
    "array_algorithm_v1": ("array", "algorithm"),
    "probability_v1": ("population", "draws", "replacement", "target"),
    "cpp_polymorphism_v1": ("classes", "objects"),
    "bfs_v1": ("graph", "start"),
    "round_robin_v1": ("processes", "quantum"),
    "percentage_v1": ("base", "up", "down"),
}
_SMOKE_POLICY = (
    "Read-only smoke of declared engines through the actual runtime registry. "
    "Program IR requires bounded execution to halt; other allowlisted pure engines "
    "require initialization and a serializable public view only. Missing declarations "
    "do not prove backend integration. No browser, assessment, mastery, diagnostic, "
    "repair, human-review or publication evidence is awarded."
)


def _engine_smoke_activity(activity):
    engine_id = activity.simulation_engine_id
    record = {
        "activity_id": activity.id,
        "widget_id": activity.widget_id,
        "engine_id": engine_id,
        "state": "not_declared",
        "check": None,
    }
    if engine_id is None:
        return record
    from app.services.lesson_runtime import get_simulation_engine

    engine = get_simulation_engine(engine_id)
    if engine is None:
        return {**record, "state": "missing_registry", "reason": "runtime_engine_not_registered"}
    required = _SMOKE_ENGINE_REQUIRED_FIELDS.get(engine_id)
    if required is None:
        return {**record, "state": "not_checked", "reason": "engine_not_in_safe_smoke_allowlist"}
    params = activity.parameters
    missing = [key for key in required if key not in params or not _is_nonempty(params[key])]
    if missing:
        return {
            **record, "state": "unconfigured", "reason": "explicit_engine_parameters_missing",
            "missing_fields": missing,
        }
    check = "initialize_public_view"
    if engine_id == "programming_state_v1":
        check = "bounded_program_execution"
    record["check"] = check
    try:
        # Fixed seed, bounded input, and only the trusted implementation.
        # The receipt intentionally omits parameter values, views and outputs.
        if len(json.dumps(params, allow_nan=False)) > 65536:
            return {**record, "state": "not_checked", "reason": "smoke_input_size_limit"}
        from copy import deepcopy
        state = engine.initialize(deepcopy(params), seed=42)
        view = engine.public_view(state)
        if not isinstance(view, dict):
            return {**record, "state": "failed", "reason": "invalid_public_view"}
        json.dumps(view, allow_nan=False)
        if engine_id == "programming_state_v1":
            from app.services.program_machine import MAX_STEPS
            for _ in range(MAX_STEPS + 1):
                if view.get("status") != "running":
                    break
                state = engine.transition(state, "step_forward", {})
                view = engine.public_view(state)
            if view.get("status") != "halted" or not engine.completion_condition(state):
                return {**record, "state": "failed", "reason": "program_did_not_halt_successfully"}
            json.dumps(view, allow_nan=False)
    except (TypeError, ValueError, KeyError, IndexError, AttributeError, ArithmeticError, RecursionError) as exc:
        # Exception messages may contain authored inputs/answer material.
        return {**record, "state": "failed", "reason": "engine_smoke_exception", "error_type": type(exc).__name__}
    return {**record, "state": "passed"}


def _package_engine_smoke(package):
    records = [_engine_smoke_activity(activity) for activity in package.activities]
    declared = [record for record in records if record["engine_id"] is not None]
    return {
        "state": (
            "not_declared" if not declared
            else "passed_declared" if all(record["state"] == "passed" for record in declared)
            else "blocked"
        ),
        "declared_activity_count": len(declared),
        "activity_state_counts": dict(Counter(record["state"] for record in records)),
        "passed_check_counts": dict(Counter(record["check"] for record in records if record["state"] == "passed")),
        "activities": records,
    }


def _unavailable_engine_smoke(reason):
    return {
        "state": "not_checked",
        "reason": reason,
        "declared_activity_count": 0,
        "activity_state_counts": {},
        "passed_check_counts": {},
        "activities": [],
    }


def _module_acceptance(raw, package, item, *, assessment_keys, approvals):
    """Build fail-closed, per-module acceptance states."""
    module_id = item["lesson_id"]
    source_sha256 = item["source_sha256"]
    acceptance = {}
    acceptance_blockers = []

    content_ok, content_blockers = _public_activity_evidence(package)
    content_blockers = list(content_blockers)
    if not item["schema_valid"]:
        content_blockers.append("schema_validation_failed")
    if not item["canonical_contract_valid"]:
        content_blockers.append("canonical_contract_invalid")
    acceptance["content_complete"] = _acceptance_state(
        content_ok and item["schema_valid"] and item["canonical_contract_valid"],
        ["public_activity_payload"] if content_ok else [],
        content_blockers,
    )
    acceptance_blockers.extend(content_blockers)

    scored = [activity for activity in package.activities if activity.scored]
    refs = [activity.assessment_ref for activity in scored if activity.assessment_ref]
    missing_refs = [ref for ref in refs if ref not in assessment_keys]
    weak_keys = [
        ref for ref in refs
        if ref in assessment_keys and not _is_nonempty(
            assessment_keys[ref].get("grading")
            or assessment_keys[ref].get("correct_option_ids")
            or assessment_keys[ref].get("expected_integer")
            or assessment_keys[ref].get("reference_answer")
        )
    ]
    assessment_blockers = []
    if not scored:
        assessment_blockers.append("assessment_activity_missing")
    if missing_refs:
        assessment_blockers.append("assessment_key_missing")
    if weak_keys:
        assessment_blockers.append("assessment_key_not_gradable")
    assessment_ok = bool(scored) and not missing_refs and not weak_keys
    acceptance["assessment"] = _acceptance_state(
        assessment_ok,
        [f"private_assessment:{ref}" for ref in refs if ref in assessment_keys and ref not in weak_keys],
        assessment_blockers,
    )
    acceptance_blockers.extend(assessment_blockers)

    for field, blocker in (
        ("diagnostic", "diagnostic_runtime_evidence_missing"),
        ("repair", "repair_runtime_evidence_missing"),
        ("compiler", "compiler_execution_evidence_missing"),
        ("browser", "browser_runtime_evidence_missing"),
    ):
        if field == "compiler" and not any(
            activity.widget_id == "code_sandbox"
            or any(key in activity.parameters for key in ("code", "starter_code", "compile_standard"))
            for activity in package.activities
        ):
            acceptance[field] = _not_applicable_state("no_compiler_activity_in_package")
            continue
        record = _module_sidecar(module_id, source_sha256, field)
        acceptance[field] = _acceptance_state(
            record is not None,
            [record["evidence_id"]] if record else [],
            [] if record else [blocker],
        )
        if record is None:
            acceptance_blockers.append(blocker)

    approval = approvals.get(module_id)
    approval_ok = (
        isinstance(approval, dict)
        and approval.get("lesson_id") == module_id
        and approval.get("decision") == "APPROVED"
        and approval.get("source_sha256") == source_sha256
        and all(isinstance(approval.get(key), str) and approval[key].strip()
                for key in ("reviewer", "review_evidence", "reviewed_at"))
    )
    acceptance["human_review"] = _acceptance_state(
        approval_ok,
        ["hash_bound_human_approval"] if approval_ok else [],
        [] if approval_ok else ["human_review_evidence_missing"],
    )
    if not approval_ok:
        acceptance_blockers.append("human_review_evidence_missing")

    item["acceptance"] = acceptance
    item["acceptance_complete"] = all(
        value["state"] == "complete" for value in acceptance.values()
    )
    item["acceptance_blockers"] = sorted(set(acceptance_blockers))
    item["blocker_ids"] = sorted(set(item.get("blockers", []) + acceptance_blockers))
    item["release_eligible"] = item["acceptance_complete"]
    return item


PACKAGE_DIR = Path(__file__).resolve().parents[1] / "content" / "lesson_packages"
INTAKE_DIR = Path(__file__).resolve().parents[1] / "data" / "intake"
MODULE_EVIDENCE_DIR = Path(__file__).resolve().parents[1] / "data" / "releases" / "lesson_module_evidence"
REVIEWED_STATES = {"HUMAN_REVIEWED", "TRUSTED", "APPROVED"}
PUBLISHED_STATES = {"PUBLISHED", "RELEASE_ELIGIBLE", "DEPLOYED"}
ACCEPTANCE_FIELDS = (
    "content_complete",
    "assessment",
    "diagnostic",
    "repair",
    "compiler",
    "browser",
    "human_review",
)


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
        "deterministic_engine_smoke": _unavailable_engine_smoke("package_not_validated"),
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
        item["acceptance"] = {
            field: _acceptance_state(False, [], ["schema_validation_failed"])
            for field in ACCEPTANCE_FIELDS
        }
        item["acceptance_blockers"] = ["schema_validation_failed"]
        item["blocker_ids"] = ["schema_validation_failed"]
        return item

    item["schema_valid"] = True
    item["deterministic_engine_smoke"] = _package_engine_smoke(package)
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
    approvals = load_approvals()
    item["reviewed"] = bool(
        isinstance(approvals.get(item["lesson_id"]), dict)
        and approvals[item["lesson_id"]].get("decision") == "APPROVED"
    )
    return _module_acceptance(
        raw,
        package,
        item,
        assessment_keys=_private_assessment_keys(),
        approvals=approvals,
    )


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
                "acceptance": {
                    field: _acceptance_state(False, [], ["package_read_failed"])
                    for field in ACCEPTANCE_FIELDS
                },
                "acceptance_blockers": ["package_read_failed"],
                "blocker_ids": ["package_read_failed"],
                "error": str(exc),
                "deterministic_engine_smoke": _unavailable_engine_smoke("package_read_failed"),
            }
        items.append(item)
        if item.get("lesson_id"):
            by_id[item["lesson_id"]].append(item)

    for lesson_id, records in by_id.items():
        if len(records) > 1:
            for record in records:
                record["blockers"] = sorted(set(record["blockers"] + ["duplicate_lesson_id"]))
                record["blocker_ids"] = sorted(set(record.get("blocker_ids", []) + ["duplicate_lesson_id"]))
                record["acceptance_blockers"] = sorted(set(record.get("acceptance_blockers", []) + ["duplicate_lesson_id"]))
                record["release_eligible"] = False

    acceptance_counts = {
        field: sum(item.get("acceptance", {}).get(field, {}).get("state") == "complete" for item in items)
        for field in ACCEPTANCE_FIELDS
    }
    acceptance_state_counts = {
        field: dict(Counter(
            item.get("acceptance", {}).get(field, {}).get("state", "blocked")
            for item in items
        ))
        for field in ACCEPTANCE_FIELDS
    }
    module_blockers = dict(Counter(
        blocker for item in items for blocker in item.get("blocker_ids", item.get("blockers", []))
    ))
    blockers_by_module_id = {
        str(item["lesson_id"]): list(item.get("blocker_ids", item.get("blockers", [])))
        for item in items
        if item.get("lesson_id") and item.get("blocker_ids", item.get("blockers"))
    }
    module_inventory = [
        {
            "module_id": item.get("lesson_id"),
            "source_file": f"backend/app/content/lesson_packages/{item['package_file']}",
            "acceptance": {
                field: item.get("acceptance", {}).get(field, {}).get("state", "blocked")
                for field in ACCEPTANCE_FIELDS
            },
            "blocker_ids": list(item.get("blocker_ids", item.get("blockers", []))),
            "deterministic_engine_smoke_state": item["deterministic_engine_smoke"]["state"],
        }
        for item in items
        if item.get("lesson_id")
    ]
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
        "acceptance_counts": acceptance_counts,
        "acceptance_state_counts": acceptance_state_counts,
        "deterministic_engine_smoke": {
            "policy": _SMOKE_POLICY,
            "package_state_counts": dict(Counter(item["deterministic_engine_smoke"]["state"] for item in items)),
            "activity_state_counts": dict(Counter(
                activity["state"] for item in items
                for activity in item["deterministic_engine_smoke"]["activities"]
            )),
            "passed_check_counts": dict(Counter(
                activity["check"] for item in items
                for activity in item["deterministic_engine_smoke"]["activities"]
                if activity["state"] == "passed"
            )),
            "declared_engine_state_counts": {
                engine_id: dict(Counter(
                    activity["state"] for item in items
                    for activity in item["deterministic_engine_smoke"]["activities"]
                    if activity["engine_id"] == engine_id
                ))
                for engine_id in sorted({
                    activity["engine_id"] for item in items
                    for activity in item["deterministic_engine_smoke"]["activities"]
                    if activity["engine_id"] is not None
                })
            },
        },
        "module_blockers": module_blockers,
        "blockers_by_module_id": blockers_by_module_id,
        "module_inventory": module_inventory,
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
        "module_scope": package_report["scope"],
        "module_acceptance_counts": package_report["acceptance_counts"],
        "module_acceptance_state_counts": package_report["acceptance_state_counts"],
        "module_deterministic_engine_smoke": package_report["deterministic_engine_smoke"],
        "module_blocker_counts": package_report["module_blockers"],
        "module_blockers_by_id": package_report["blockers_by_module_id"],
        "versioned_lesson_packages": package_report,
        "lessons": entries,
    }


def build_coverage_ledger(report, repo_root: Path):
    """Attach the current module audit to the existing evidence ledger."""
    from scripts.build_launch_coverage_ledger import build_ledger

    ledger = build_ledger(repo_root)
    package_report = report["versioned_lesson_packages"]
    current = ledger["current_audit"]
    current["module_audit_schema_version"] = 1
    current["module_scope"] = report["module_scope"]
    current["module_acceptance_counts"] = report["module_acceptance_counts"]
    current["module_acceptance_state_counts"] = report["module_acceptance_state_counts"]
    current["module_deterministic_engine_smoke"] = report["module_deterministic_engine_smoke"]
    current["module_blocker_counts"] = report["module_blocker_counts"]
    current["module_blockers_by_id"] = report["module_blockers_by_id"]
    current["module_inventory"] = package_report["module_inventory"]
    current["acceptance_policy"] = {
        "content_complete": "Actual public activity payloads plus schema and canonical contract; metadata is ignored.",
        "assessment": "A scored activity must resolve to a private gradable key; package metadata is insufficient.",
        "diagnostic": "Requires hash-bound module runtime evidence; no inferred diagnosis from fields or labels.",
        "repair": "Requires hash-bound module runtime evidence; no inferred repair from fields or labels.",
        "compiler": "Requires hash-bound execution evidence; browser/compiler capability is not assumed from widget names.",
        "browser": "Requires hash-bound browser runtime evidence.",
        "human_review": "Requires a matching APPROVED lesson_approvals record with reviewer, evidence, and timestamp.",
    }
    ledger["module_audit"] = {
        "source": "backend/app/scripts/audit_learning_release.py",
        "scope": report["module_scope"],
        "counts": report["module_acceptance_counts"],
        "state_counts": report["module_acceptance_state_counts"],
        "deterministic_engine_smoke": report["module_deterministic_engine_smoke"],
        "blocker_counts": report["module_blocker_counts"],
        "module_ids": [item["module_id"] for item in package_report["module_inventory"]],
    }
    return ledger


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ledger-output", type=Path)
    args = parser.parse_args()
    report = build_report()
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    if args.ledger_output:
        repo_root = Path(__file__).resolve().parents[3]
        ledger = build_coverage_ledger(report, repo_root)
        args.ledger_output.parent.mkdir(parents=True, exist_ok=True)
        args.ledger_output.write_text(
            json.dumps(ledger, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    summary = {
        k: v for k, v in report.items()
        if k not in {"lessons", "versioned_lesson_packages", "module_blockers_by_id"}
    }
    summary["versioned_lesson_packages"] = {
        k: v for k, v in report["versioned_lesson_packages"].items()
        if k not in {"packages", "module_inventory", "blockers_by_module_id"}
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
