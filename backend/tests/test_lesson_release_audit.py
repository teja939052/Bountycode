import json

from app.scripts.audit_learning_release import audit_versioned_packages, inspect_versioned_package


def _package(**overrides):
    package = {
        "schema_version": 1,
        "lesson_id": "coding.variables.audit_fixture.01",
        "content_version": 1,
        "skill_id": "coding.variables",
        "title": "Audit fixture",
        "estimated_minutes": 8,
        "experience": "concept_journey",
        "activities": [
            {
                "id": "discover",
                "intent": "discover",
                "widget_id": "execution_lab",
                "simulation_engine_id": "programming_state_v1",
                "scored": False,
                "objective": "Observe assignment",
                "parameters": {},
                "allowed_actions": ["step", "reset"],
                "assessment_ref": None,
                "hints": ["Read the name first.", "Then inspect the value."],
                "misconception_ids": [],
                "completion_condition": "student_action_required",
                "personalization_metadata": {},
            },
            {
                "id": "assess",
                "intent": "construct",
                "widget_id": "code_sandbox",
                "simulation_engine_id": None,
                "scored": True,
                "objective": "Apply assignment",
                "parameters": {},
                "allowed_actions": ["submit"],
                "assessment_ref": "coding.variables.audit_fixture.01.assess",
                "hints": [],
                "misconception_ids": [],
                "completion_condition": "student_action_required",
                "personalization_metadata": {},
            },
        ],
        "hints": [],
        "misconception_ids": [],
        "completion_condition": "all_activities_complete",
        "personalization_metadata": {
            "canonical_skill": "coding.variables",
            "transfer_suitable": True,
        },
        "prerequisites": [],
        "source_provenance": {"source": "human-authored fixture"},
        "review_status": "HUMAN_REVIEWED",
        "release_status": "PUBLISHED",
    }
    package.update(overrides)
    return package


def test_release_audit_keeps_structural_and_release_status_separate(tmp_path):
    path = tmp_path / "coding.variables.audit_fixture.01.json"
    path.write_text(json.dumps(_package()), encoding="utf-8")

    item = inspect_versioned_package(path)

    assert item["schema_valid"] is True
    assert item["canonical_contract_valid"] is True
    assert item["automated_checks_clear"] is True
    assert item["reviewed"] is False
    assert item["acceptance"]["content_complete"]["state"] == "complete"
    assert item["acceptance"]["assessment"]["state"] == "blocked"
    assert item["acceptance"]["human_review"]["state"] == "blocked"
    assert item["release_eligible"] is False
    assert "human_review_evidence_missing" in item["blocker_ids"]


def test_release_audit_does_not_treat_missing_review_metadata_as_ready(tmp_path):
    path = tmp_path / "coding.variables.audit_fixture.01.json"
    raw = _package()
    raw.pop("review_status")
    raw.pop("release_status")
    path.write_text(json.dumps(raw), encoding="utf-8")

    report = audit_versioned_packages(tmp_path)

    assert report["schema_valid"] == 1
    assert report["automated_checks_clear"] == 1
    assert report["human_reviewed"] == 0
    assert report["release_eligible"] == 0
    assert report["blockers"]["release_metadata_missing"] == 1


def test_module_report_counts_each_acceptance_field_and_keeps_module_identity(tmp_path):
    path = tmp_path / "coding.variables.audit_fixture.01.json"
    path.write_text(json.dumps(_package()), encoding="utf-8")

    report = audit_versioned_packages(tmp_path)

    assert report["package_files"] == 1
    assert report["acceptance_counts"]["content_complete"] == 1
    assert report["acceptance_counts"]["assessment"] == 0
    assert report["acceptance_counts"]["diagnostic"] == 0
    assert report["acceptance_counts"]["repair"] == 0
    assert report["acceptance_counts"]["compiler"] == 0
    assert report["acceptance_counts"]["browser"] == 0
    assert report["acceptance_counts"]["human_review"] == 0
    module = report["module_inventory"][0]
    assert module["module_id"] == "coding.variables.audit_fixture.01"
    assert module["source_file"].endswith("coding.variables.audit_fixture.01.json")
    assert "human_review_evidence_missing" in module["blocker_ids"]


def test_smoke_checks_actual_program_execution_without_exporting_outputs(tmp_path):
    path = tmp_path / "coding.variables.audit_fixture.01.json"
    raw = _package()
    raw["activities"][0]["parameters"] = {
        "program": [
            {"op": "print", "expression": {"kind": "literal", "value": 12345678}},
            {"op": "halt"},
        ],
    }
    path.write_text(json.dumps(raw), encoding="utf-8")

    item = inspect_versioned_package(path)
    receipt = item["deterministic_engine_smoke"]
    assert receipt["state"] == "passed_declared"
    assert receipt["activity_state_counts"] == {"passed": 1, "not_declared": 1}
    assert receipt["activities"][0]["check"] == "bounded_program_execution"
    assert receipt["passed_check_counts"] == {"bounded_program_execution": 1}
    assert "12345678" not in json.dumps(receipt)
    assert item["acceptance"]["diagnostic"]["state"] == "blocked"
    assert item["acceptance"]["repair"]["state"] == "blocked"
    assert item["acceptance"]["browser"]["state"] == "blocked"
    assert item["release_eligible"] is False


def test_smoke_distinguishes_missing_registration_unconfigured_and_runtime_failure(tmp_path, monkeypatch):
    # Model a missing actual registration even after the array engine is implemented.
    from app.services import lesson_runtime
    monkeypatch.delitem(lesson_runtime.SIMULATION_ENGINES, "array_algorithm_v1", raising=False)
    path = tmp_path / "coding.variables.audit_fixture.01.json"
    raw = _package()
    template = raw["activities"][0]
    raw["activities"] = [
        {**template, "id": "missing", "simulation_engine_id": "array_algorithm_v1", "parameters": {"array": [4, 2]}},
        {**template, "id": "unconfigured", "parameters": {}},
        {**template, "id": "runtime-error", "parameters": {"program": [
            {"op": "print", "expression": {"kind": "variable", "name": "undefined"}},
            {"op": "halt"},
        ]}},
    ]
    path.write_text(json.dumps(raw), encoding="utf-8")

    report = audit_versioned_packages(tmp_path)
    assert report["deterministic_engine_smoke"]["package_state_counts"] == {"blocked": 1}
    assert report["deterministic_engine_smoke"]["activity_state_counts"] == {
        "missing_registry": 1, "unconfigured": 1, "failed": 1,
    }
    assert report["module_inventory"][0]["deterministic_engine_smoke_state"] == "blocked"
    assert report["packages"][0]["deterministic_engine_smoke"]["activities"][2]["reason"] == "program_did_not_halt_successfully"
    assert report["release_eligible"] == 0


def test_smoke_makes_no_claim_for_absent_declarations_or_invalid_packages(tmp_path):
    path = tmp_path / "coding.variables.audit_fixture.01.json"
    raw = _package()
    raw["activities"][0]["simulation_engine_id"] = None
    path.write_text(json.dumps(raw), encoding="utf-8")
    assert inspect_versioned_package(path)["deterministic_engine_smoke"]["state"] == "not_declared"
    path.write_text("{}", encoding="utf-8")
    assert inspect_versioned_package(path)["deterministic_engine_smoke"]["state"] == "not_checked"


def test_smoke_rejects_default_relational_inputs_and_only_claims_initialization(tmp_path):
    path = tmp_path / "coding.variables.audit_fixture.01.json"
    raw = _package()
    template = raw["activities"][0]
    raw["activities"] = [
        {**template, "id": "configured", "simulation_engine_id": "relational_table_v1", "parameters": {
            "tables": {"orders": [{"id": 1, "dept_id": 7}], "departments": [{"id": 7}]},
        }},
        {**template, "id": "default", "simulation_engine_id": "relational_table_v1", "parameters": {}},
        {**template, "id": "invalid", "simulation_engine_id": "relational_table_v1", "parameters": {
            "tables": {"orders": [{"id": 1}], "departments": [{"id": 7}]},
        }},
    ]
    path.write_text(json.dumps(raw), encoding="utf-8")

    receipt = audit_versioned_packages(tmp_path)["deterministic_engine_smoke"]
    assert receipt["activity_state_counts"] == {"passed": 1, "unconfigured": 1, "failed": 1}
    assert receipt["passed_check_counts"] == {"initialize_public_view": 1}
    assert receipt["package_state_counts"] == {"blocked": 1}


def test_smoke_checks_current_array_probability_and_java_reference_registrations(tmp_path):
    path = tmp_path / "coding.variables.audit_fixture.01.json"
    raw = _package()
    template = raw["activities"][0]
    raw["activities"] = [
        {**template, "id": "array", "simulation_engine_id": "array_algorithm_v1", "parameters": {
            "array": [1, 4, 7], "algorithm": "binary_search", "target": 4,
        }},
        {**template, "id": "probability", "simulation_engine_id": "probability_v1", "parameters": {
            "population": ["red", "blue"], "draws": 1, "replacement": False, "target": "red",
        }},
        {**template, "id": "java-reference", "simulation_engine_id": "java_reference_v1", "parameters": {
            "variables": [{"name": "count", "type": "int", "value": 3}],
        }},
    ]
    path.write_text(json.dumps(raw), encoding="utf-8")

    receipt = audit_versioned_packages(tmp_path)["deterministic_engine_smoke"]
    assert receipt["package_state_counts"] == {"passed_declared": 1}
    assert receipt["passed_check_counts"] == {"initialize_public_view": 3}


def _run_authored_program(module_id, activity_id):
    from app.scripts.audit_learning_release import PACKAGE_DIR
    from app.services.lesson_runtime import get_simulation_engine
    from app.services.program_machine import MAX_STEPS

    path = PACKAGE_DIR / f"{module_id}.json"
    package = json.loads(path.read_text(encoding="utf-8"))
    activity = next(item for item in package["activities"] if item["id"] == activity_id)
    assert activity["simulation_engine_id"] == "programming_state_v1"
    engine = get_simulation_engine(activity["simulation_engine_id"])
    state = engine.initialize(activity["parameters"], seed=42)
    frames = [engine.public_view(state)]
    for _ in range(MAX_STEPS + 1):
        if frames[-1]["status"] != "running":
            break
        state = engine.transition(state, "step_forward", {})
        frames.append(engine.public_view(state))
    assert frames[-1]["status"] == "halted"
    assert engine.completion_condition(state)
    return frames


def test_c_integer_division_authored_trace_preserves_positive_integer_result():
    frames = _run_authored_program("c.type_conversion.01", "discover")
    assert frames[-1]["variables"] == {"a": 7, "b": 2, "r": 3}
    assert type(frames[-1]["variables"]["r"]) is int


def test_invariant_sum_authored_trace_checks_every_completed_iteration():
    frames = _run_authored_program("computational_thinking.invariant_sum.01", "discover")
    checks = [
        frame["variables"]
        for frame in frames
        if (frame.get("event") or {}).get("op") == "jump"
    ]
    assert [(state["i"], state["total"]) for state in checks] == [(1, 0), (2, 1), (3, 3)]
    assert all(state["total"] == sum(range(state["i"])) for state in checks)
    assert frames[-1]["variables"] == {"total": 3, "i": 3}


def test_loop_tracing_missing_progress_is_preserved_in_authored_counterexample():
    frames = _run_authored_program("computational_thinking.loop_tracing.01", "break")
    assert frames[-1]["variables"] == {"i": 1, "total": 1}
    assert frames[-1]["output"] == [1]
    unchanged = next(frame for frame in frames if (frame.get("event") or {}).get("pc") == 3)
    assert unchanged["event"]["changed"] == []


def test_java_method_authored_traces_distinguish_return_assignment_from_discarding_result():
    discover = _run_authored_program("java.methods.01", "discover")
    entry = next(frame for frame in discover if (frame.get("event") or {}).get("kind") == "method_entry")
    assert [frame["function"] for frame in entry["call_frames"]] == ["main", "add"]
    assert entry["call_frames"][-1]["params"] == {"a": 4, "b": 3}
    returned = next(frame for frame in discover if (frame.get("event") or {}).get("kind") == "method_return")
    assert returned["event"]["return_value"] == 7
    assert [frame["function"] for frame in returned["call_frames"]] == ["main"]
    assert discover[-1]["variables"]["total"] == 7
    assert discover[-1]["output"] == [7]

    debug = _run_authored_program("java.methods.01", "debug")
    discarded = next(frame for frame in debug if (frame.get("event") or {}).get("kind") == "method_return")
    assert discarded["event"]["return_value"] == 12
    assert discarded["variables"]["answer"] == 0
    assert debug[-1]["output"] == [0]
