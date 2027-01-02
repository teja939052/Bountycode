"""Read-only sprint inventory, augmenting the existing lesson and bank audits.

Run from backend: python -m app.scripts.audit_sprint_coverage --output ../scratch-report.json
This is operator evidence, not a curriculum registry, content author, cache of
human approvals, or release decision. A design locator is never a runtime ID.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re

from pydantic import ValidationError

from app.content.curriculum.kinetic_intake import DRAFT_FILES
from app.content.curriculum.registry import LESSON_REGISTRY, LESSON_SLUGS, get_lesson_dict
from app.content.lesson_access import lesson_available
from app.content.lesson_package import LessonPackage, validate_lesson_package
from app.content.lesson_release import lesson_digest, load_approvals
from app.tools.validate_curriculum_semantic import validate_semantic, normalized_hint
from app.scripts.audit_learning_release import build_report as lesson_audit
from app.scripts.sprint_validation_cache import MechanicalValidationCache, validation_context
from app.services.company_lens import directory
from app.services.learning_studio import engine
from app.services.prerequisite_graph import SKILL_PREREQUISITES, validate_prerequisite_graph
from app.services.skill_taxonomy import all_canonical_ids, graph_skill_id
from scripts.release_preflight import build_report as question_preflight

ROOT = Path(__file__).resolve().parents[3]
PRD = "docs/BOUNTYCODE_FINAL_PRD.md"
PINNED_PRD = "7984ae3ea62b6d0406022b4fe4d47986433b0c1e"
LEDGER_DIR = "docs/final-sprint/module-design"
PLANNED = {"cs-career": 188, "dsa": 240, "programming": 223, "quant": 338,
           "reasoning": 139, "sql-dbms": 100, "verbal": 131}
FIELDS = ["design_ref", "priority", "model", "recipe", "subgroup", "teaching_brief",
          "verification_or_trap", "mapping_status"]
REF = re.compile(r"(?:[GHI]\d+\.\d+|J\d+)-L([1-9]\d*)\Z")
REGISTRY = "frontend/src/components/learning/studio/registry.js"
BINDING_CANDIDATES = f"{LEDGER_DIR}/runtime-binding-candidates.json"
BINDING_FIELDS = {"design_ref", "ledger_row_sha256", "lesson_id", "lesson_source_path", "lesson_version",
                  "lesson_source_sha256", "canonical_skill_id", "status", "mapping_note"}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def git_blob(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def scan_design_ledgers(root: Path, *, prd_pin: str = PINNED_PRD,
                        planned: dict[str, int] = PLANNED) -> dict:
    """Mechanically validate source locators, never infer lesson equivalence."""
    source = (root / PRD).read_bytes()
    actual_pin = git_blob(source)
    if actual_pin != prd_pin:
        raise ValueError("PRD source changed; verify and update pinned ledger references before mapping")
    lines = source.decode("utf-8").splitlines()
    found = {p.stem for p in (root / LEDGER_DIR).glob("*.tsv")}
    if found != set(planned):
        raise ValueError(f"design ledger set mismatch: missing={sorted(set(planned)-found)}, extra={sorted(found-set(planned))}")
    seen = set()
    rows = []
    counts = {}
    for stream, count in sorted(planned.items()):
        path = root / LEDGER_DIR / f"{stream}.tsv"
        with path.open(encoding="utf-8", newline="") as fh:
            reader = csv.DictReader(fh, delimiter="\t")
            if reader.fieldnames != FIELDS:
                raise ValueError(f"{stream}: unexpected ledger header")
            stream_rows = list(reader)
        if len(stream_rows) != count:
            raise ValueError(f"{stream}: expected {count} source rows, found {len(stream_rows)}")
        counts[stream] = len(stream_rows)
        for raw in stream_rows:
            if set(raw) != set(FIELDS) or any(not isinstance(raw[k], str) or
                    (k != "subgroup" and not raw[k].strip()) for k in FIELDS):
                raise ValueError(f"{stream}: malformed design row")
            ref = raw["design_ref"]
            match = REF.fullmatch(ref)
            if ref in seen or not match:
                raise ValueError(f"duplicate or malformed design locator: {ref}")
            line = int(match[1])
            if line > len(lines) or raw["model"].casefold() not in lines[line - 1].casefold():
                raise ValueError(f"{ref}: design model does not match the pinned source line")
            seen.add(ref)
            rows.append({"design_ref": ref, "stream": stream, "recipe_hint": raw["recipe"],
                         "source_line": line, "source_line_sha256": sha256_bytes(lines[line-1].encode()),
                         "ledger_row_sha256": sha256_bytes(json.dumps(raw, sort_keys=True, ensure_ascii=False,
                                                                     separators=(",", ":")).encode()),
                         "ledger_status": raw["mapping_status"],
                         # No reviewed source-bound mapping artifact is accepted by this scan.
                         # A changed label is NOT proof of an outcome/skill/lesson binding.
                         "verified_runtime_mapping": False,
                         "blocking_dependency": "verified_source_bound_runtime_mapping"})
    return {"source_git_blob": actual_pin, "source_sha256": sha256_bytes(source),
            "planned": sum(planned.values()), "validated_design_locators": len(rows),
            "by_stream": counts, "ledger_status_counts": dict(Counter(r["ledger_status"] for r in rows)),
            "recipe_hint_counts": dict(Counter(r["recipe_hint"] for r in rows)),
            "verified_runtime_mappings": 0, "blocked_for_verified_mapping": len(rows),
            "outcome_composed": None, "outcome_validated": None, "outcome_human_reviewed": None,
            "outcome_released": None,
            "composition_validation_review_release": "unverified at design-outcome level; audited separately by lesson/package identity",
            "rows": rows}


def scan_binding_candidates(root: Path, design: dict, document: dict) -> dict:
    """Validate explicit source-bound draft crosswalk identities, not teaching equivalence.

    Only the existing registered Kinetic intake is accepted in v1. Never read a
    caller-selected arbitrary source or accept a candidate label as approval.
    No question mapping or canonical IDs are authored here.
    """
    if (not isinstance(document, dict) or type(document.get("schema_version")) is not int or document["schema_version"] != 1 or
            document.get("source_prd_blob") != design["source_git_blob"] or
            not isinstance(document.get("bindings"), list)):
        raise ValueError("invalid or stale candidate binding envelope")
    design_by_ref = {r["design_ref"]: r for r in design["rows"]}
    allowed = {p.relative_to(root).as_posix(): p for p in DRAFT_FILES if p.is_relative_to(root) and p.resolve().is_relative_to(root.resolve())}
    fetched = {}
    seen = set()
    rows = []
    for binding in document["bindings"]:
        if (not isinstance(binding, dict) or set(binding) != BINDING_FIELDS or
                any(not isinstance(binding[k], str) or not binding[k].strip() for k in BINDING_FIELDS) or
                binding["status"] != "CANDIDATE_NOT_REVIEWED" or len(binding["mapping_note"]) > 1200):
            raise ValueError("candidate binding must contain exact candidate-only fields")
        ref, slug, source = binding["design_ref"], binding["lesson_id"], binding["lesson_source_path"]
        if (ref, slug) in seen:
            raise ValueError(f"duplicated candidate binding: {ref}/{slug}")
        seen.add((ref, slug))
        blockers = []
        ledger = design_by_ref.get(ref)
        if ledger is None or ledger["ledger_row_sha256"] != binding["ledger_row_sha256"]:
            blockers.append("unknown_or_changed_design_source")
        if source not in allowed:
            blockers.append("source_not_in_registered_intake")
        else:
            if source not in fetched:
                try:
                    payload = json.loads(allowed[source].read_text(encoding="utf-8"))
                    fetched[source] = payload if isinstance(payload, list) else None
                except (OSError, ValueError):
                    fetched[source] = None
            raw_rows = fetched[source]
            matches = [r for r in (raw_rows or []) if isinstance(r, dict) and r.get("lesson_id") == slug]
            if len(matches) != 1:
                blockers.append("source_lesson_missing_or_ambiguous")
            else:
                raw = matches[0]
                if raw.get("slug") != slug or str(raw.get("version")) != binding["lesson_version"]:
                    blockers.append("source_identity_or_version_conflict")
                try:
                    current_hash = lesson_digest(raw)
                    if current_hash != binding["lesson_source_sha256"]:
                        blockers.append("changed_lesson_source_hash")
                    if lesson_digest(LESSON_REGISTRY.get(slug)) != current_hash:
                        blockers.append("runtime_registry_source_conflict")
                except (ValueError, TypeError):
                    blockers.append("source_hash_unavailable")
                if (raw.get("skill_id") != binding["canonical_skill_id"] or
                        graph_skill_id(binding["canonical_skill_id"]) != binding["canonical_skill_id"]):
                    blockers.append("canonical_skill_identity_conflict")
        identity_valid = not blockers
        graph_defined = binding["canonical_skill_id"] in SKILL_PREREQUISITES
        gate_open = identity_valid and lesson_available(get_lesson_dict(slug), slug, preview=False)
        # The source draft may be mechanically bound; full semantic/language,
        # seven-beat, private-family, repair/retest and revision acceptance is
        # deliberately not inferred from a free-text alignment note.
        pending = ["human_mapping_review", "source_license_and_teaching_review", "joint_semantic_capability_acceptance",
                   "seven_beat_and_assessment_binding_verification", "independent_family_eligibility",
                   "probe_repair_retest_revision_and_placement_verification"]
        if not graph_defined:
            pending.append("explicit_prerequisite_graph_node")
        if not gate_open:
            pending.append("lesson_release_gate_closed")
        rows.append({"design_ref": ref, "lesson_id": slug, "canonical_skill_id": binding["canonical_skill_id"],
                     "identity_valid": identity_valid, "identity_blockers": blockers,
                     "graph_defined": graph_defined, "lesson_gate_open": bool(gate_open),
                     "pending_review_dependencies": sorted(pending), "verified_runtime_mapping": False})
    valid = [r for r in rows if r["identity_valid"]]
    return {"candidate_bindings": len(rows), "source_identity_checks_passed": len(valid),
            "candidate_outcomes_with_valid_source_identity": len({r["design_ref"] for r in valid}),
            "verified_runtime_mappings": 0, "approved_or_released_by_scan": 0, "rows": rows}


def read_renderer_registry(path: Path) -> dict:
    # This file is generated JSON assigned to a JS export; never execute JS.
    match = re.search(r"^export const registry=(\{.*\});\s*\Z", path.read_text(encoding="utf-8"), re.M)
    if not match:
        raise ValueError("renderer registry is not the expected generated JSON export")
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate renderer registry key: {key}")
            result[key] = value
        return result
    return json.loads(match[1], object_pairs_hook=unique)


def graph_inventory(skills, graph, errors) -> dict:
    counts = Counter(skills)
    ids = set(counts)
    nodes = set(graph)
    return {"canonical_skill_ids": len(ids), "domains": len({s.split('.', 1)[0] for s in ids}),
            "duplicate_skill_ids": sorted(k for k, v in counts.items() if v > 1),
            "explicit_prerequisite_nodes": len(nodes), "skills_without_explicit_node": sorted(ids - nodes),
            "noncanonical_graph_nodes": sorted(nodes - ids), "reference_or_cycle_errors": sorted(errors)}


def legacy_graph_reconciliation(path: Path, skills, graph) -> dict:
    """Compare explicitly authored historical references, never import them.

    The current graph remains authoritative; an older contract may suggest a
    source-bound review candidate but cannot add a root or override an edge.
    """
    source = json.loads(path.read_text(encoding="utf-8"))
    relationships = source.get("prerequisite_relationships")
    if not isinstance(relationships, dict):
        raise ValueError("legacy skill contract relationship map missing")
    ids = set(skills)
    rows = []
    for sid, refs in sorted(relationships.items()):
        if not isinstance(refs, list) or any(not isinstance(ref, str) for ref in refs):
            raise ValueError(f"malformed legacy prerequisite references: {sid}")
        missing_graph_refs = sorted(set(refs) - set(graph))
        invalid_refs = sorted(set(refs) - ids)
        present = sid in graph
        current = sorted(set(graph[sid].get("prerequisites", []))) if present else None
        category = ("noncanonical_reference" if sid not in ids or invalid_refs else
                    "missing_current_node" if not present else
                    "matches_current" if current == sorted(set(refs)) else "conflicting_edges")
        rows.append({"skill_id": sid, "legacy_prerequisites": sorted(set(refs)),
                     "current_prerequisites": current, "missing_graph_refs": missing_graph_refs,
                     "noncanonical_refs": invalid_refs, "reconciliation_status": category,
                     "review_required": category != "matches_current"})
    return {"source_version": source.get("version"), "source_sha256": sha256_file(path),
            "source_relationship_count": len(rows),
            "statuses": dict(Counter(row["reconciliation_status"] for row in rows)),
            "missing_nodes_with_missing_dependency_nodes": sum(row["reconciliation_status"] == "missing_current_node"
                and bool(row["missing_graph_refs"]) for row in rows),
            "graph_changes_authorized": False, "rows": rows}


def capability_inventory(families: dict, renderer: dict) -> dict:
    rows = []
    for family, metadata in sorted(families.items()):
        # The third metadata field is only a declared reference; resolving it
        # does not establish equivalent knowledge or authored outcome coverage.
        sid = graph_skill_id(metadata[2])
        smoke = "passed"
        try:
            first = engine.public(engine.initial(family, seed=7))
            second = engine.public(engine.initial(family, seed=7))
            if first != second:
                smoke = "nondeterministic_initial_projection"
        except Exception as exc:  # Inventory must retain exceptions as blockers.
            smoke = f"initial_projection_failed:{type(exc).__name__}"
        rows.append({"capability_id": family, "declared_skill_ref": metadata[2],
                     "resolved_graph_skill_id": sid, "renderer_registry_entry": family in renderer,
                     "initial_projection_smoke": smoke})
    return {"backend_families": len(families), "renderer_registry_entries": len(renderer),
            "missing_renderer_ids": sorted(families.keys() - renderer.keys()),
            "renderer_only_ids": sorted(renderer.keys() - families.keys()),
            "resolvable_declared_skill_refs": sum(r["resolved_graph_skill_id"] is not None for r in rows),
            "initial_projection_smoke_passed": sum(r["initial_projection_smoke"] == "passed" for r in rows),
            "behavior_or_review_coverage_certified": False, "families": rows}


def package_inventory(directory: Path, skill_ids: set[str],
                      cache: MechanicalValidationCache | None = None) -> dict:
    """Reuse actual structural and capability validators; do not certify content."""
    if not skill_ids:
        raise ValueError("canonical skill set unavailable")
    rows = []
    schema_diagnostics = {}
    semantic_diagnostics = {}
    for path in sorted(directory.glob("*.json")):
        raw = path.read_bytes()
        content_hash = sha256_bytes(raw)
        if cache is not None:
            cached = cache.get(path.name, content_hash)
            if cached is not None and "schema_rejected" not in cached.get("structural_errors", []):
                # Re-run semantic validation for cached rows with issues so the
                # report can expose field locations without caching message text.
                if cached.get("semantic_error_count", 0) or cached.get("semantic_warning_count", 0):
                    package = LessonPackage.model_validate_json(raw)
                    semantic = validate_semantic(package)
                    if semantic:
                        semantic_diagnostics[path.name] = sorted(
                            [{"activity_id": issue.activity_id, "field_path": issue.field_path,
                              "severity": issue.severity} for issue in semantic],
                            key=lambda issue: (issue["severity"], issue["activity_id"], issue["field_path"]),
                        )
                rows.append(cached)
                continue
        row = {"file": path.name, "sha256": content_hash, "structural_errors": [],
               "semantic_error_count": 0, "semantic_warning_count": 0}
        try:
            package = LessonPackage.model_validate_json(raw)
        except ValidationError as exc:
            row["structural_errors"] = ["schema_rejected"]
            # Keep diagnostics outside the cacheable package result and omit invalid values.
            safe_errors = exc.errors(include_input=False)
            schema_diagnostics[path.name] = {
                "error_types": sorted({str(error.get("type", "validation_error")) for error in safe_errors}),
                "error_locations": sorted({".".join(str(part) for part in error.get("loc", ()))
                                           for error in safe_errors}),
            }
        except ValueError:
            row["structural_errors"] = ["schema_rejected"]
            schema_diagnostics[path.name] = {
                "error_types": ["invalid_json_or_value"], "error_locations": [],
            }
        else:
            row["lesson_id"] = package.lesson_id
            row["schema_version"] = package.schema_version
            row["hint_fingerprints"] = [
                [sha256_bytes(normalized_hint(hint).encode()), sha256_bytes(normalized_hint(act.objective).encode())]
                for act in package.activities for hint in act.hints if normalized_hint(hint)
            ]
            if path.stem != package.lesson_id:
                row["structural_errors"].append("filename_identity_conflict")
            row["structural_errors"].extend(sorted({e.category for e in validate_lesson_package(
                package, skill_ids=skill_ids, prerequisite_skills=skill_ids)}))
            try:
                semantic = validate_semantic(package)
                row["semantic_error_count"] = sum(e.severity == "error" for e in semantic)
                row["semantic_warning_count"] = sum(e.severity == "warning" for e in semantic)
                if semantic:
                    semantic_diagnostics[path.name] = sorted(
                        [{"activity_id": issue.activity_id, "field_path": issue.field_path,
                          "severity": issue.severity} for issue in semantic],
                        key=lambda issue: (issue["severity"], issue["activity_id"], issue["field_path"]),
                    )
            except (ValueError, TypeError, KeyError, AttributeError, IndexError, ArithmeticError):
                row["structural_errors"].append("semantic_validator_rejected")
        # Exceptions from the semantic validator require real re-execution.
        if cache is not None and not any(error in row["structural_errors"] for error in
                                        ("semantic_validator_rejected", "schema_rejected")):
            cache.put(path.name, content_hash, row)
        rows.append(row)
    ids = Counter(r["lesson_id"] for r in rows if "lesson_id" in r)
    duplicates = sorted(k for k, n in ids.items() if n > 1)
    # Always recompute collection-level identity, even for cache hits.
    for row in rows:
        if row.get("lesson_id") in duplicates:
            row["structural_errors"].append("duplicate_package_identity")
    # Collection-wide observations are always recomputed, including on warm
    # scans. Fingerprints reveal repetition without exporting pedagogical text.
    hint_objectives = {}
    hint_lessons = {}
    for row in rows:
        for hint, objective in row.get("hint_fingerprints", []):
            hint_objectives.setdefault(hint, set()).add(objective)
            hint_lessons.setdefault(hint, set()).add(row["lesson_id"])
    repeated = sorted(h for h, objectives in hint_objectives.items() if len(objectives) > 1)
    return {"package_files": len(rows), "unique_parsed_package_ids": len(ids),
            "duplicate_package_ids": duplicates,
            "structural_checks_clear": sum(not r["structural_errors"] for r in rows),
            "structural_and_semantic_checks_clear": sum(not r["structural_errors"] and
                not r["semantic_error_count"] and not r["semantic_warning_count"] for r in rows),
            "structural_blockers": dict(Counter(e for r in rows for e in r["structural_errors"])),
            "schema_rejected_packages": [
                {"file": name, **schema_diagnostics[name]} for name in sorted(schema_diagnostics)
            ],
            "with_semantic_errors": sum(r["semantic_error_count"] > 0 for r in rows),
            "with_semantic_warnings": sum(r["semantic_warning_count"] > 0 for r in rows),
            "semantic_diagnostics": [
                {"file": name, "issues": semantic_diagnostics[name]}
                for name in sorted(semantic_diagnostics)
            ],
            "schema_version_counts": dict(Counter(str(r["schema_version"]) for r in rows if "schema_version" in r)),
            "hint_diversity": {"occurrences": sum(len(r.get("hint_fingerprints", [])) for r in rows),
                               "distinct_normalized": len(hint_objectives),
                               "repeated_across_objectives": len(repeated),
                               "affected_lessons": sorted({lid for h in repeated for lid in hint_lessons[h]}),
                               "review_required": bool(repeated)},
            "reviewed_or_released_certified": False, "packages": rows}

def question_inventory(report: dict) -> dict:
    rows = [r for bank in report["banks"] for r in bank["items"]]
    return {"scope": "existing candidate/trusted owner preflight; not all historic banks or live question_metadata",
            "banks_in_scope": len(report["banks"]), "bank_read_failures": sorted(b["bank"] for b in report["banks"] if "error" in b),
            "source_records": sum(b.get("source_count", 0) for b in report["banks"]),
            "distinct_nonempty_source_ids": len({r["id"] for r in rows if r.get("id")}),
            "duplicate_source_ids": len(report["duplicate_question_ids"]),
            "normalization_passed_records": sum("hash" in r for r in rows),
            "reserved_flag_records": sum(r.get("assessment_only") is True for r in rows),
            "normalized_reserved_without_declared_reviewed_family": sum(
                "hash" in r and r.get("assessment_only") is True and not r.get("declared_family") for r in rows),
            "normalized_reserved_with_declared_reviewed_family": sum(
                "hash" in r and r.get("assessment_only") is True and bool(r.get("declared_family")) for r in rows),
            "source_family_role_conflicts": len(report.get("source_family_role_conflicts", [])),
            "published_by_audit": report["published_by_this_script"],
            "live_reviewed_or_released_count": None,
            "independent_family_eligibility_count": None}


# Explicit version inputs for the inventory and conservative offline mechanical
# cache. This is NOT a complete closure for composition, approval or grading.
DEPENDENCIES = {
    "design": [PRD, f"{LEDGER_DIR}/*.tsv", BINDING_CANDIDATES, "docs/prd/*.md"],
    "graph_and_lesson": ["backend/app/content/**/*.py", "backend/app/content/**/*.json",
                        "backend/app/services/skill_taxonomy.py", "backend/app/services/prerequisite_graph.py",
                        "backend/app/data/releases/*.json", "backend/app/data/intake/experience_v1/**/*.json",
                        "backend/app/__init__.py", "backend/app/services/__init__.py"],
    "behavior_and_renderer": ["backend/app/services/learning_studio/*.py", "backend/app/services/learning_studio/*.json",
                             "frontend/src/components/learning/**/*.ts", "frontend/src/components/learning/**/*.tsx",
                             "frontend/src/components/learning/**/*.js", "frontend/src/components/learning/**/*.css",
                             "frontend/src/services/lessonPackage.ts",
                             "frontend/package*.json"],
    "browser_runtime": ["compiler-browser/package*.json", "compiler-browser/host/**/*.mjs",
                        "compiler-browser/host/**/*.js", "frontend/src/services/browserCompiler.ts",
                        "frontend/src/services/compilerVisualization*.ts", "docs/bountyforge-integration-inventory.json",
                        "compiler-browser/java/*.mjs", "compiler-browser/java/*.ts"],
    "planner_and_persistence": ["backend/app/services/daily_planner.py", "backend/app/services/candidate_catalog.py",
                                "backend/app/services/preparation_schedule.py", "backend/app/services/study_horizon.py",
                                "backend/app/services/company_lens.py", "backend/app/routes/company_prep.py",
                                "backend/app/services/curriculum_sequence.py", "backend/app/services/mastery_engine.py",
                                "backend/app/services/learning_continuity.py", "backend/app/services/cognitive*.py",
                                "backend/app/services/postgres_learning.py", "backend/app/services/postgres_assessments.py",
                                "backend/app/routes/study.py", "backend/app/routes/diagnostic.py",
                                "backend/app/routes/adaptive_learning.py", "backend/app/routes/academy_diagnostic.py",
                                "backend/app/repositories/learning.py",
                                "backend/app/models/*.py", "backend/alembic/versions/*.py",
                                "backend/supabase/migrations/*.sql", "backend/scripts/verify_learning_migration_schema.py",
                                "backend/app/repositories/assessments.py"],
    "composer_and_validation": ["backend/app/tools/*lesson*.py", "backend/app/tools/validate_curriculum*.py",
                               "backend/app/scripts/audit_learning_release.py", "backend/app/scripts/audit_sprint_coverage.py",
                               "backend/scripts/release_preflight.py", "backend/scripts/question_release.py",
                               "backend/app/scripts/sprint_validation_cache.py"],
    "judge_and_evidence": ["backend/app/services/*judge*.py", "backend/app/services/interview_evaluator.py",
                           "backend/app/services/interview_progression.py", "backend/app/services/sql_test_runner.py",
                           "backend/app/services/*compiler*.py", "backend/app/services/*evidence*.py",
                           "backend/app/services/*assessment*.py", "backend/app/services/question*.py",
                           "backend/app/services/released_practice.py", "backend/app/services/quiz_service.py",
                           "backend/app/routes/assessments.py", "backend/app/routes/questions.py",
                           "backend/app/routes/repair.py",
                           "backend/app/services/code_executor.py", "backend/app/services/docker_sandbox.py",
                           "backend/app/services/java_ast/*.java", "backend/compiler-service/*.py",
                           "backend/app/data/assessment_definitions.json", "backend/requirements.txt",
                           "backend/app/services/behavioral_judge.py", "backend/Dockerfile.sandbox"],
}


def dependency_inventory(root: Path, question_report: dict) -> dict:
    groups = {name: list(patterns) for name, patterns in DEPENDENCIES.items()}
    groups["candidate_bank_sources"] = [f"backend/{b['bank']}" for b in question_report["banks"]]
    result = {}
    for name, patterns in groups.items():
        paths = set()
        unresolved = []
        for pattern in patterns:
            matches = {p for p in root.glob(pattern) if p.is_file() and p.resolve().is_relative_to(root.resolve())}
            if not matches:
                unresolved.append(pattern)
            paths.update(matches)
        hashes = {p.relative_to(root).as_posix(): sha256_file(p) for p in sorted(paths)}
        fingerprint = sha256_bytes(json.dumps({"files": hashes, "unresolved_patterns": sorted(unresolved)},
                                             sort_keys=True, separators=(",", ":")).encode())
        result[name] = {"sha256": fingerprint, "files": hashes, "unresolved_patterns": sorted(unresolved)}
    return result


# Explicit focused regression routes; paths are verified on each scan. These
# are starting points, never a replacement for the full integrated gates.
FOCUSED_TESTS = {
    "design": ("test_sprint_coverage_audit.py", "test_sprint_validation_cache.py"),
    "graph_and_lesson": ("test_prerequisite_graph.py", "test_lesson_package_contract.py",
                         "test_lesson_access.py", "test_ambiguous_lesson_identity.py",
                         "test_lesson_package_candidate_generation.py", "test_curriculum_tracker.py"),
    "behavior_and_renderer": ("test_learning_studio.py", "test_lesson_package_contract.py"),
    "browser_runtime": ("test_j02_compiler_result.py", "test_j02_docker_evidence.py",
                         "test_compiler_service.py", "test_compiler_sandbox_environment.py"),
    "planner_and_persistence": ("test_planner_missing_prerequisite_mapping.py", "test_planner_progression.py",
                                "test_study_horizon_consistency.py", "test_postgres_learning.py",
                                "test_independent_assessment_postgres.py", "test_foundation_planner_postgres.py",
                                "test_cognitive_protocol.py", "test_j01_java_repair_postgres.py", "test_company_lens.py",
                                "test_legacy_diagnostic_boundary.py", "test_learning_migration_schema.py"),
    "composer_and_validation": ("test_sprint_coverage_audit.py", "test_sprint_validation_cache.py",
                                "test_lesson_package_candidate_generation.py", "test_lesson_package_contract.py"),
    "judge_and_evidence": ("test_released_assessment.py", "test_quiz_session_integrity.py",
                           "test_question_release_contract.py", "test_j02_docker_evidence.py",
                           "test_staged_assessment_boundary.py", "test_cognitive_checks.py",
                           "test_independent_assessment_postgres.py"),
    "candidate_bank_sources": ("test_question_release_contract.py", "test_release_preflight.py",
                               "test_released_practice.py"),
}


def dependency_changes(root: Path, current: dict, prior: dict | None) -> dict:
    """Produce a bounded repo map and deterministic affected-component briefs.

    Compare actual file hashes, not commit count or timestamps. Missing inputs,
    missing tests, and new/unknown groups are explicitly surfaced. A previous
    audit is advisory; this never attests that a regression or review passed.
    """
    baseline = prior if prior is not None else {}
    groups = {}
    selected = set()
    missing_tests = set()
    for group in sorted(current.keys() | baseline.keys()):
        before = baseline.get(group, {})
        after = current.get(group, {})
        previous_files = before.get("files", {})
        files = after.get("files", {})
        changed = sorted(p for p in previous_files.keys() | files.keys()
                         if previous_files.get(p) != files.get(p))
        missing = after.get("unresolved_patterns", [])
        status = "affected" if (prior is None or changed or group not in current or
                                 group not in baseline or missing or
                                 before.get("unresolved_patterns") != missing) else "unchanged"
        test_names = FOCUSED_TESTS.get(group, ())
        tests = [f"backend/tests/{name}" for name in test_names]
        absent = [p for p in tests if not (root / p).is_file()]
        if status == "affected":
            selected.update(p for p in tests if p not in absent)
            missing_tests.update(absent)
        groups[group] = {"status": status, "owner": "joint" if group in
                         {"behavior_and_renderer", "browser_runtime"} else
                         ("Jagadeesh" if group in FOCUSED_TESTS else "unassigned"),
                         "current_files": len(files), "changed_files": len(changed),
                         "changed_path_sample": changed[:20], "missing_inputs": sorted(missing),
                         "focused_tests": tests, "missing_tests": absent,
                         "frontend_or_runtime_acceptance_required": group in
                         {"behavior_and_renderer", "browser_runtime"}}
    return {"baseline_provided": prior is not None, "groups": groups,
            "affected_test_paths": sorted(selected), "missing_test_paths": sorted(missing_tests),
            "unrouted_affected_groups": sorted(k for k, v in groups.items() if
                    v["status"] == "affected" and k not in FOCUSED_TESTS),
            "full_integrated_release_checks_required": True,
            "tests_executed_by_plan": False, "review_credit": False}


def focused_briefs(report: dict) -> list[dict]:
    """Only actual blockers and existing owners. No inferred coverage unlocks."""
    graph = report["graph"]
    candidates = report["binding_candidates"]
    briefs = [{"task": "P02.graph", "owner": "Jagadeesh",
               "blocker_count": len(graph["skills_without_explicit_node"]),
               "owner_paths": ["backend/app/services/prerequisite_graph.py",
                               "backend/app/services/skill_taxonomy.py",
                               "backend/app/content/skill_contract.json"],
               "acceptance": "exact authored identities and prerequisites reviewed; no guessed roots"},
              {"task": "P02.source_bindings", "owner": "Jagadeesh + Teja",
               "blocker_count": sum(not r["verified_runtime_mapping"] for r in candidates["rows"]),
               "owner_paths": [BINDING_CANDIDATES, REGISTRY,
                               "backend/app/tools/generate_lesson_packages.py"],
               "acceptance": "reviewed outcome, scene/semantic contract and private family eligibility"},
              {"task": "P07.question_authority", "owner": "Jagadeesh",
               "blocker_count": len(report["questions"]["bank_read_failures"]),
               "owner_paths": ["backend/scripts/release_preflight.py"],
               "acceptance": "resolve missing candidate sources via actual provenance; no bank authoring or promotion"}]
    # Quantities are dependency observations, not predicted release unlocks.
    return briefs


def build_report(root: Path = ROOT, *, cache_dir: Path | None = None,
                 previous_dependencies: dict | None = None) -> dict:
    design = scan_design_ledgers(root)
    candidates = scan_binding_candidates(root, design, json.loads((root / BINDING_CANDIDATES).read_text(encoding="utf-8")))
    lessons = lesson_audit()
    questions = question_preflight()
    graph = graph_inventory(all_canonical_ids(), SKILL_PREREQUISITES, validate_prerequisite_graph())
    capabilities = capability_inventory(engine.FAMILIES, read_renderer_registry(root / REGISTRY))
    slug_counts = Counter(LESSON_SLUGS)
    dependencies = dependency_inventory(root, questions)
    skills = set(all_canonical_ids())
    context, unresolved = validation_context(dependencies, skills)
    cache = MechanicalValidationCache(cache_dir, root, context) if cache_dir is not None and context else None
    packages = package_inventory(root / "backend/app/content/lesson_packages", skills, cache)
    report = {"schema_version": 1, "mode": "read_only_sprint_inventory",
            "planning_targets": {"teaching_slots": 2200, "named_outcomes": 1359, "skills": 504,
                                 "domains": 27, "units": 36, "unique_questions": 15500,
                                 "formative_questions": 7950, "independent_questions": 7550, "company_lenses": 20},
            "design": design, "binding_candidates": candidates,
            "graph": graph, "legacy_graph_reconciliation": legacy_graph_reconciliation(
                root / "backend/app/content/skill_contract.json", all_canonical_ids(), SKILL_PREREQUISITES),
            "capabilities": capabilities,
            "lessons": {**{k: v for k, v in lessons.items() if k != "lessons"},
                        "duplicate_registered_slugs": sorted(k for k, n in slug_counts.items() if n > 1),
                        "loaded_approval_manifest_entries": len(load_approvals())},
            "lesson_packages": packages,
            "questions": question_inventory(questions),
            "company_lenses": dict(Counter(c["status"] for c in directory())),
            "dependency_inventory": dependencies,
            "mechanical_validation_cache": {"enabled": cache is not None, "context_sha256": context,
                   "unresolved_dependencies": unresolved, "hits": cache.hits if cache else 0,
                   "misses": cache.misses if cache else 0, "write_errors": cache.write_errors if cache else 0,
                   "scope": "offline_package_shape_and_semantics_only", "release_or_grade_cache": False},
            "cache_eligible": False, "release_authorized": False}
    report["affected_components"] = dependency_changes(root, dependencies, previous_dependencies)
    report["focused_task_briefs"] = focused_briefs(report)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, help="Optional local mechanical validation cache; never approvals")
    parser.add_argument("--previous-report", type=Path, help="Compare prior audit dependency fingerprints")
    args = parser.parse_args()
    prior = None
    if args.previous_report is not None:
        previous = json.loads(args.previous_report.read_text(encoding="utf-8"))
        if previous.get("schema_version") != 1 or previous.get("mode") != "read_only_sprint_inventory":
            parser.error("previous report must be a sprint inventory")
        prior = previous["dependency_inventory"]
    report = build_report(cache_dir=args.cache_dir, previous_dependencies=prior)
    # The full report contains only metadata/IDs/hashes, never answer keys or learner data.
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(report, output, ensure_ascii=False, indent=2, sort_keys=True)
        output.write("\n")
    print(json.dumps({**report, "design": {k: v for k, v in report["design"].items() if k != "rows"},
                      "graph": {**report["graph"], "skills_without_explicit_node": len(report["graph"]["skills_without_explicit_node"])},
                      "binding_candidates": {k: v for k, v in report["binding_candidates"].items() if k != "rows"},
                      "capabilities": {k: v for k, v in report["capabilities"].items() if k != "families"},
                      "legacy_graph_reconciliation": {k: v for k, v in report["legacy_graph_reconciliation"].items() if k != "rows"},
                      "lesson_packages": {k: v for k, v in report["lesson_packages"].items() if k != "packages"},
                      "affected_components": {**report["affected_components"], "groups": {k: {**v, "changed_path_sample": []} for k, v in report["affected_components"]["groups"].items()}},
                      "dependency_inventory": {k: {"sha256": v["sha256"], "files": len(v["files"]),
                                                   "unresolved_patterns": v["unresolved_patterns"]}
                                               for k, v in report["dependency_inventory"].items()}}, indent=2))


if __name__ == "__main__":
    main()
