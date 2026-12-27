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
    assert item["reviewed"] is True
    assert item["release_eligible"] is True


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
