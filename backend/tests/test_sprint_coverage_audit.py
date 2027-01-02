import csv
import json
from pathlib import Path

import pytest

from app.scripts import audit_sprint_coverage as audit


def design_fixture(tmp_path, rows=None):
    source = b"# Chapter\nA model: read input.\nAnother model: sum inputs.\n"
    source_path = tmp_path / audit.PRD
    source_path.parent.mkdir(parents=True)
    source_path.write_bytes(source)
    ledger = tmp_path / audit.LEDGER_DIR
    ledger.mkdir(parents=True)
    default = {"design_ref": "H3.1-L2", "priority": "C", "model": "read input",
               "recipe": "CODE", "subgroup": "", "teaching_brief": "Read a token.",
               "verification_or_trap": "Whitespace", "mapping_status": "UNMAPPED_DESIGN"}
    rows = rows or [default]
    with (ledger / "programming.tsv").open("w", newline="") as fh:
        writer = csv.DictWriter(fh, delimiter="\t", fieldnames=audit.FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return audit.git_blob(source), {"programming": len(rows)}, default


def test_valid_design_locator_does_not_assert_runtime_mapping(tmp_path):
    pin, counts, _ = design_fixture(tmp_path)
    report = audit.scan_design_ledgers(tmp_path, prd_pin=pin, planned=counts)
    assert report["validated_design_locators"] == report["blocked_for_verified_mapping"] == 1
    assert report["verified_runtime_mappings"] == 0
    assert report["outcome_released"] is None
    assert len(report["rows"][0]["ledger_row_sha256"]) == 64


def test_changed_pinned_source_fails_closed(tmp_path):
    pin, counts, _ = design_fixture(tmp_path)
    (tmp_path / audit.PRD).write_text("changed")
    with pytest.raises(ValueError, match="PRD source changed"):
        audit.scan_design_ledgers(tmp_path, prd_pin=pin, planned=counts)


def test_unverified_mapping_status_is_not_review(tmp_path):
    pin, counts, _ = design_fixture(tmp_path)
    path = tmp_path / audit.LEDGER_DIR / "programming.tsv"
    path.write_text(path.read_text().replace("UNMAPPED_DESIGN", "PUBLISHED"))
    result = audit.scan_design_ledgers(tmp_path, prd_pin=pin, planned=counts)
    assert result["verified_runtime_mappings"] == 0
    assert not result["rows"][0]["verified_runtime_mapping"]


def test_wrong_line_duplicate_and_count_rejected(tmp_path):
    pin, counts, _ = design_fixture(tmp_path)
    path = tmp_path / audit.LEDGER_DIR / "programming.tsv"
    original = path.read_text()
    path.write_text(original.replace("H3.1-L2", "H3.1-L3"))
    with pytest.raises(ValueError, match="does not match"):
        audit.scan_design_ledgers(tmp_path, prd_pin=pin, planned=counts)
    path.write_text(original + original.splitlines()[1] + "\n")
    with pytest.raises(ValueError, match="expected 1"):
        audit.scan_design_ledgers(tmp_path, prd_pin=pin, planned=counts)
    with pytest.raises(ValueError, match="duplicate"):
        audit.scan_design_ledgers(tmp_path, prd_pin=pin, planned={"programming": 2})


def test_real_ledgers_pinned_and_all_design_refs_unique():
    report = audit.scan_design_ledgers(audit.ROOT)
    assert report["validated_design_locators"] == 1359
    assert report["by_stream"] == audit.PLANNED
    assert len({r["design_ref"] for r in report["rows"]}) == 1359
    assert report["blocked_for_verified_mapping"] == 1359


def test_renderer_registry_duplicate_rejected_without_js_execution(tmp_path):
    path = tmp_path / "registry.js"
    path.write_text('export const registry={"a":{},"a":{}};\n')
    with pytest.raises(ValueError, match="duplicate"):
        audit.read_renderer_registry(path)
    path.write_text('export const registry={"a":{"renderer":"base"}};\n')
    assert audit.read_renderer_registry(path) == {"a": {"renderer": "base"}}


def test_graph_coverage_distinguishes_missing_explicit_nodes_from_roots():
    result = audit.graph_inventory(["a.x", "a.y", "a.x"], {"a.x": {}, "b.z": {}}, ["cycle"])
    assert result["canonical_skill_ids"] == 2
    assert result["duplicate_skill_ids"] == ["a.x"]
    assert result["skills_without_explicit_node"] == ["a.y"]
    assert result["noncanonical_graph_nodes"] == ["b.z"]
    assert result["reference_or_cycle_errors"] == ["cycle"]


def test_actual_renderer_alignment_does_not_certify_semantic_coverage():
    report = audit.capability_inventory(audit.engine.FAMILIES, audit.read_renderer_registry(audit.ROOT / audit.REGISTRY))
    assert report["backend_families"] == report["renderer_registry_entries"] == len(audit.engine.FAMILIES)
    assert not report["missing_renderer_ids"] and not report["renderer_only_ids"]
    assert report["initial_projection_smoke_passed"] == report["backend_families"]
    assert not report["behavior_or_review_coverage_certified"]


def test_dependency_fingerprint_changes_on_content_change(tmp_path, monkeypatch):
    path = tmp_path / "engine.py"
    path.write_text("a")
    monkeypatch.setattr(audit, "DEPENDENCIES", {"engine": ["engine.py"]})
    report = {"banks": []}
    first = audit.dependency_inventory(tmp_path, report)
    assert first == audit.dependency_inventory(tmp_path, report)
    path.write_text("b")
    second = audit.dependency_inventory(tmp_path, report)
    assert first["engine"]["sha256"] != second["engine"]["sha256"]
    path.unlink()
    assert audit.dependency_inventory(tmp_path, report)["engine"]["unresolved_patterns"] == ["engine.py"]


def test_question_preflight_never_turns_source_flags_into_release_count():
    report = audit.question_inventory({"banks": [{"bank": "a", "source_count": 3, "items": [
        {"id": "x", "hash": "hash", "assessment_only": True}, {"id": "x"}, {"id": "y"}]}],
        "duplicate_question_ids": {"x": ["a"]}, "published_by_this_script": 0})
    assert report["distinct_nonempty_source_ids"] == 2
    assert report["duplicate_source_ids"] == 1
    assert report["live_reviewed_or_released_count"] is None
    assert report["independent_family_eligibility_count"] is None


def test_package_inventory_rejects_unknown_skill_or_mismatched_identity(tmp_path):
    source = audit.ROOT / "backend/app/content/lesson_packages/c.arrays.01.json"
    data = json.loads(source.read_text())
    data["skill_id"] = "fictional.skill"
    (tmp_path / "wrong-name.json").write_text(json.dumps(data))
    result = audit.package_inventory(tmp_path, set(audit.all_canonical_ids()))
    assert result["structural_checks_clear"] == 0
    assert result["structural_blockers"] == {"filename_identity_conflict": 1, "skill": 1}
    assert not result["reviewed_or_released_certified"]


def test_legacy_relationships_are_review_candidates_not_automatic_graph_mutations(tmp_path):
    path = tmp_path / "contract.json"
    path.write_text(json.dumps({"version": "old", "prerequisite_relationships": {
        "a.x": ["a.y"], "a.y": [], "a.z": ["a.x"], "a.invalid": ["fake.id"]}}))
    graph = {"a.x": {"prerequisites": []}, "a.y": {"prerequisites": []}}
    original = json.loads(json.dumps(graph))
    report = audit.legacy_graph_reconciliation(path, {"a.x", "a.y", "a.z"}, graph)
    assert report["statuses"] == {"conflicting_edges": 1, "matches_current": 1,
                                 "missing_current_node": 1, "noncanonical_reference": 1}
    assert not report["graph_changes_authorized"]
    assert graph == original


def actual_binding_fixture():
    design = audit.scan_design_ledgers(audit.ROOT)
    document = json.loads((audit.ROOT / audit.BINDING_CANDIDATES).read_text())
    return design, document


def test_candidate_crosswalk_checks_exact_sources_without_mapping_or_release_credit():
    design, document = actual_binding_fixture()
    report = audit.scan_binding_candidates(audit.ROOT, design, document)
    assert report["candidate_bindings"] == report["source_identity_checks_passed"] == len(document["bindings"])
    assert report["candidate_outcomes_with_valid_source_identity"] == len({r["design_ref"] for r in document["bindings"]})
    assert report["verified_runtime_mappings"] == report["approved_or_released_by_scan"] == 0
    rows = {r["design_ref"]: r for r in report["rows"]}
    assert {"H3.1-L1827", "I3.1-L2495"} <= rows.keys()
    for row in rows.values():
        assert row["graph_defined"] == (row["canonical_skill_id"] in audit.SKILL_PREREQUISITES)
        assert not row["verified_runtime_mapping"]
        assert "human_mapping_review" in row["pending_review_dependencies"]


def test_candidate_crosswalk_rejects_changed_hashes_unregistered_path_or_skill_identity():
    design, document = actual_binding_fixture()
    document["bindings"][0]["ledger_row_sha256"] = "0" * 64
    document["bindings"][0]["lesson_source_sha256"] = "0" * 64
    document["bindings"][0]["canonical_skill_id"] = "java.variables"
    document["bindings"][1]["lesson_source_path"] = "../../unregistered/private.json"
    report = audit.scan_binding_candidates(audit.ROOT, design, document)
    assert report["source_identity_checks_passed"] == 0
    assert set(report["rows"][0]["identity_blockers"]) == {"unknown_or_changed_design_source", "changed_lesson_source_hash", "canonical_skill_identity_conflict"}
    assert report["rows"][1]["identity_blockers"] == ["source_not_in_registered_intake"]


def test_candidate_crosswalk_does_not_accept_approval_labels_or_duplicate_bindings():
    design, document = actual_binding_fixture()
    document["bindings"].append(dict(document["bindings"][0]))
    with pytest.raises(ValueError, match="duplicated candidate binding"):
        audit.scan_binding_candidates(audit.ROOT, design, document)
    document["bindings"].pop()
    document["bindings"][0]["status"] = "APPROVED"
    with pytest.raises(ValueError, match="candidate-only"):
        audit.scan_binding_candidates(audit.ROOT, design, document)


def test_affected_components_detect_add_delete_missing_and_route_only_existing_tests():
    prior = {"design": {"files": {"a": "1", "b": "1"}, "unresolved_patterns": []},
             "graph_and_lesson": {"files": {"graph": "1"}, "unresolved_patterns": []},
             "browser_runtime": {"files": {"runtime": "1"}, "unresolved_patterns": []}}
    current = {"design": {"files": {"a": "2", "c": "1"}, "unresolved_patterns": []},
               "graph_and_lesson": prior["graph_and_lesson"],
               "browser_runtime": {"files": {"runtime": "1"}, "unresolved_patterns": ["artifact"]},
               "new_group": {"files": {"new": "1"}, "unresolved_patterns": []}}
    result = audit.dependency_changes(audit.ROOT, current, prior)
    assert result["groups"]["design"]["changed_path_sample"] == ["a", "b", "c"]
    assert result["groups"]["graph_and_lesson"]["status"] == "unchanged"
    assert result["groups"]["browser_runtime"]["missing_inputs"] == ["artifact"]
    assert result["groups"]["browser_runtime"]["frontend_or_runtime_acceptance_required"]
    assert result["unrouted_affected_groups"] == ["new_group"]
    assert "backend/tests/test_sprint_coverage_audit.py" in result["affected_test_paths"]
    assert "backend/tests/test_prerequisite_graph.py" not in result["affected_test_paths"]
    assert not result["missing_test_paths"]
    assert result["full_integrated_release_checks_required"]
    assert not result["tests_executed_by_plan"] and not result["review_credit"]

def test_package_inventory_reports_schema_paths_without_echoing_invalid_values(tmp_path):
    directory = tmp_path / "packages"
    directory.mkdir()
    (directory / "broken.json").write_text(json.dumps({
        "schema_version": 1,
        "title": "PRIVATE INVALID INPUT SENTINEL",
    }), encoding="utf-8")

    report = audit.package_inventory(directory, {"code.variables"})
    assert report["structural_blockers"] == {"schema_rejected": 1}
    assert report["schema_rejected_packages"] == [{
        "file": "broken.json",
        "error_types": ["missing"],
        "error_locations": ["activities", "content_version", "estimated_minutes", "experience",
                            "lesson_id", "skill_id"],
    }]
    assert "PRIVATE INVALID INPUT SENTINEL" not in json.dumps(report["schema_rejected_packages"])


def test_schema_reject_diagnostics_stay_out_of_mechanical_cache(tmp_path):
    directory = tmp_path / "packages"
    directory.mkdir()
    (directory / "broken.json").write_text(json.dumps({
        "schema_version": 1,
        "title": "PRIVATE INVALID INPUT SENTINEL",
    }), encoding="utf-8")
    cache_dir = tmp_path.parent / f"{tmp_path.name}-validation-cache"
    cache = audit.MechanicalValidationCache(cache_dir, tmp_path, "test-context")

    first = audit.package_inventory(directory, {"code.variables"}, cache)
    second = audit.package_inventory(directory, {"code.variables"}, cache)

    expected = [{
        "file": "broken.json",
        "error_types": ["missing"],
        "error_locations": ["activities", "content_version", "estimated_minutes", "experience",
                            "lesson_id", "skill_id"],
    }]
    assert first["schema_rejected_packages"] == second["schema_rejected_packages"] == expected
    assert cache.misses == 2
    assert cache.hits == 0
    assert not list(cache_dir.glob("*.json"))
    assert "PRIVATE INVALID INPUT SENTINEL" not in json.dumps(second["schema_rejected_packages"])


def test_probability_lesson_keeps_scored_answer_out_of_public_package():
    path = audit.ROOT / "backend/app/content/lesson_packages/aptitude.probability.01.json"
    package = audit.LessonPackage.model_validate_json(path.read_bytes())

    scored = [activity for activity in package.activities if activity.scored]
    assert len(scored) == 1
    assert scored[0].assessment_ref == "aptitude.probability.01.assess"
    assert "expected" not in scored[0].parameters
    assert not audit.validate_lesson_package(
        package, skill_ids=set(audit.all_canonical_ids()),
        prerequisite_skills=set(audit.all_canonical_ids()),
    )


def test_without_replacement_probability_keeps_scored_answer_private():
    path = audit.ROOT / "backend/app/content/lesson_packages/aptitude.probability.without_replacement.01.json"
    package = audit.LessonPackage.model_validate_json(path.read_bytes())

    scored = [activity for activity in package.activities if activity.scored]
    assert len(scored) == 1
    assert scored[0].assessment_ref == "aptitude.probability.without_replacement.01.assess"
    assert "expected" not in scored[0].parameters
    assert not audit.validate_lesson_package(
        package, skill_ids=set(audit.all_canonical_ids()),
        prerequisite_skills=set(audit.all_canonical_ids()),
    )


def test_functional_dependency_lesson_keeps_scored_answer_private():
    path = audit.ROOT / "backend/app/content/lesson_packages/sql.normalization.fds.01.json"
    package = audit.LessonPackage.model_validate_json(path.read_bytes())

    scored = [activity for activity in package.activities if activity.scored]
    assert len(scored) == 1
    assert scored[0].assessment_ref == "sql.normalization.fds.01.assess"
    assert "expected" not in scored[0].parameters
    assert not audit.validate_lesson_package(
        package, skill_ids=set(audit.all_canonical_ids()),
        prerequisite_skills=set(audit.all_canonical_ids()),
    )


def test_c_pointer_lesson_uses_supported_intent_and_keeps_answers_private():
    path = audit.ROOT / "backend/app/content/lesson_packages/c.pointers.memory.vertical.01.json"
    package = audit.LessonPackage.model_validate_json(path.read_bytes())

    assert package.activities[5].intent == "retrieve"
    scored = [activity for activity in package.activities if activity.scored]
    assert [activity.assessment_ref for activity in scored] == [
        "c.pointers.memory.vertical.01.predict.assess",
        "c.pointers.memory.vertical.01.swap.assess",
        "c.pointers.memory.vertical.01.debug.assess",
        "c.pointers.memory.vertical.01.assessment.assess",
    ]
    private_keys = {
        "correct_index", "expected_answer", "test_cases", "expected_failure", "explanation",
    }
    def contains_private_key(value):
        if isinstance(value, dict):
            return bool(private_keys.intersection(value)) or any(
                contains_private_key(child) for child in value.values()
            )
        if isinstance(value, list):
            return any(contains_private_key(child) for child in value)
        return False

    assert all(not contains_private_key(activity.parameters) for activity in scored)
    assert not audit.validate_lesson_package(
        package, skill_ids=set(audit.all_canonical_ids()),
        prerequisite_skills=set(audit.all_canonical_ids()),
    )


def test_cpp_reference_lesson_uses_supported_intent_and_keeps_answers_private():
    path = audit.ROOT / "backend/app/content/lesson_packages/cpp.references.ownership.vertical.01.json"
    package = audit.LessonPackage.model_validate_json(path.read_bytes())

    assert package.activities[5].intent == "retrieve"
    scored = [activity for activity in package.activities if activity.scored]
    assert [activity.assessment_ref for activity in scored] == [
        "cpp.references.ownership.vertical.01.predict.assess",
        "cpp.references.ownership.vertical.01.rule_of_three.assess",
        "cpp.references.ownership.vertical.01.debug.assess",
        "cpp.references.ownership.vertical.01.assessment.assess",
    ]
    private_keys = {
        "correct_index", "expected_answer", "test_cases", "expected_failure", "explanation",
    }
    def contains_private_key(value):
        if isinstance(value, dict):
            return bool(private_keys.intersection(value)) or any(
                contains_private_key(child) for child in value.values()
            )
        if isinstance(value, list):
            return any(contains_private_key(child) for child in value)
        return False

    assert all(not contains_private_key(activity.parameters) for activity in scored)
    assert not audit.validate_lesson_package(
        package, skill_ids=set(audit.all_canonical_ids()),
        prerequisite_skills=set(audit.all_canonical_ids()),
    )


def test_java_dispatch_lesson_uses_supported_intent_and_keeps_answers_private():
    path = audit.ROOT / "backend/app/content/lesson_packages/java.references.dispatch.vertical.01.json"
    package = audit.LessonPackage.model_validate_json(path.read_bytes())

    assert package.activities[5].intent == "retrieve"
    scored = [activity for activity in package.activities if activity.scored]
    assert [activity.assessment_ref for activity in scored] == [
        "java.references.dispatch.vertical.01.predict.assess",
        "java.references.dispatch.vertical.01.dispatch.assess",
        "java.references.dispatch.vertical.01.debug.assess",
        "java.references.dispatch.vertical.01.assessment.assess",
    ]
    private_keys = {
        "correct_index", "expected_answer", "test_cases", "expected_failure", "explanation",
    }
    def contains_private_key(value):
        if isinstance(value, dict):
            return bool(private_keys.intersection(value)) or any(
                contains_private_key(child) for child in value.values()
            )
        if isinstance(value, list):
            return any(contains_private_key(child) for child in value)
        return False

    assert all(not contains_private_key(activity.parameters) for activity in scored)
    assert not audit.validate_lesson_package(
        package, skill_ids=set(audit.all_canonical_ids()),
        prerequisite_skills=set(audit.all_canonical_ids()),
    )


def test_python_aliasing_lesson_uses_supported_intent_and_keeps_answers_private():
    path = audit.ROOT / "backend/app/content/lesson_packages/python.mutability.aliasing.vertical.01.json"
    package = audit.LessonPackage.model_validate_json(path.read_bytes())

    assert package.activities[5].intent == "retrieve"
    scored = [activity for activity in package.activities if activity.scored]
    assert [activity.assessment_ref for activity in scored] == [
        "python.mutability.aliasing.vertical.01.predict.assess",
        "python.mutability.aliasing.vertical.01.construct.assess",
        "python.mutability.aliasing.vertical.01.debug.assess",
        "python.mutability.aliasing.vertical.01.assessment.assess",
    ]
    private_keys = {
        "correct_index", "expected_answer", "test_cases", "expected_failure", "explanation",
    }
    def contains_private_key(value):
        if isinstance(value, dict):
            return bool(private_keys.intersection(value)) or any(
                contains_private_key(child) for child in value.values()
            )
        if isinstance(value, list):
            return any(contains_private_key(child) for child in value)
        return False

    assert all(not contains_private_key(activity.parameters) for activity in scored)
    assert not audit.validate_lesson_package(
        package, skill_ids=set(audit.all_canonical_ids()),
        prerequisite_skills=set(audit.all_canonical_ids()),
    )


def test_semantic_diagnostics_are_bounded_and_survive_cache_hits(tmp_path):
    directory = tmp_path / "packages"
    directory.mkdir()
    package = {
        "schema_version": 1,
        "lesson_id": "diagnostic.fixture",
        "content_version": 1,
        "skill_id": "code.variables",
        "title": "Diagnostic fixture",
        "estimated_minutes": 5,
        "experience": "discovery_lab",
        "activities": [{
            "id": "discover",
            "intent": "discover",
            "widget_id": "memory_pointer",
            "scored": False,
            "objective": "Inspect an incomplete pointer scenario.",
            "parameters": {},
            "allowed_actions": ["inspect"],
            "hints": [],
            "completion_condition": None,
        }],
    }
    (directory / "diagnostic.fixture.json").write_text(json.dumps(package), encoding="utf-8")
    cache_dir = tmp_path.parent / f"{tmp_path.name}-semantic-cache"
    cache = audit.MechanicalValidationCache(cache_dir, tmp_path, "semantic-context")

    first = audit.package_inventory(directory, {"code.variables"}, cache)
    second = audit.package_inventory(directory, {"code.variables"}, cache)

    expected = first["semantic_diagnostics"]
    assert expected == second["semantic_diagnostics"]
    assert expected[0]["file"] == "diagnostic.fixture.json"
    assert all(set(issue) == {"activity_id", "field_path", "severity"}
               for issue in expected[0]["issues"])
    assert {issue["field_path"] for issue in expected[0]["issues"]} >= {
        "parameters.array_size", "parameters.element_size",
        "parameters.base_address", "parameters.initial_values",
    }
    assert not any("message" in issue or "input" in issue for issue in expected[0]["issues"])
    assert cache.hits == 1


def test_c_pointer_visual_parameters_match_existing_widget_contract():
    path = audit.ROOT / "backend/app/content/lesson_packages/c.pointers.memory.vertical.01.json"
    package = audit.LessonPackage.model_validate_json(path.read_bytes())
    activity = next(activity for activity in package.activities if activity.id == "interactive_lab")

    assert activity.parameters["array_size"] == len(activity.parameters["initial_values"])
    assert activity.parameters["initial_values"] == activity.parameters["array_values"]
    errors = [issue for issue in audit.validate_semantic(package)
              if issue.activity_id == "interactive_lab" and issue.severity == "error"]
    assert not errors
