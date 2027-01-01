import json
import pytest
from scripts import release_preflight
from scripts.release_preflight import scan_bank


def mcq(**overrides):
    return {"id": "q1", "type": "mcq", "question": "Which number equals 2 + 2?",
            "topic": "arithmetic", "difficulty": "easy", "options": ["3", "4"],
            "correct_index": 1, "skill_id": "coding.variables", "estimated_minutes": 2, **overrides}


def test_legacy_verified_label_does_not_authorize_release():
    r = scan_bank("fixture", [mcq(trust_status="verified")])["items"][0]
    assert len(r["hash"]) == 64
    assert r["publication_authorized"] is False
    assert r["canonical_skill"] == "coding.variables"
    assert "independent review and explicit release authorization required" in r["blockers"]


def test_preflight_flags_missing_identity_and_minutes():
    r = scan_bank("fixture", [mcq(skill_id="unknown.variables", estimated_minutes=None)])["items"][0]
    assert r["canonical_skill"] is None
    assert r["estimated_minutes"] is None
    assert len(r["blockers"]) == 4


def test_duplicate_and_bad_answer_are_not_hash_bound_candidates():
    r = scan_bank("fixture", [mcq(), mcq(), mcq(id="q2", correct_index=9)])["items"]
    assert all("error" in row and "hash" not in row for row in r)


def test_missing_bank_makes_preflight_incomplete(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(release_preflight, "BACKEND_ROOT", tmp_path)
    monkeypatch.setattr(release_preflight, "BANK_OWNERSHIP", [
        {"bank": "missing.json", "trust": "TRUSTED"},
    ])
    monkeypatch.setattr("sys.argv", ["release_preflight"])
    with pytest.raises(SystemExit) as result:
        release_preflight.main()
    report = json.loads(capsys.readouterr().out)
    assert result.value.code == 1
    assert report["complete_for_scope"] is False
    assert report["banks"][0]["bank"] == "missing.json"
    assert "error" in report["banks"][0]


def test_present_bank_reports_complete_without_authorizing_publication(tmp_path, monkeypatch):
    (tmp_path / "questions.json").write_text(json.dumps([mcq()]))
    monkeypatch.setattr(release_preflight, "BACKEND_ROOT", tmp_path)
    monkeypatch.setattr(release_preflight, "BANK_OWNERSHIP", [
        {"bank": "questions.json", "trust": "TRUSTED"},
    ])
    report = release_preflight.build_report()
    assert report["complete_for_scope"] is True
    assert report["banks"][0]["items"][0]["publication_authorized"] is False


def test_reserved_source_family_metadata_never_grants_review_or_publication():
    missing = scan_bank("fixture", [mcq(assessment_only=True)])["items"][0]
    assert "reviewed family mapping required for independent publication" in missing["blockers"]
    assert missing["family_metadata_status"] == "absent"
    declared = scan_bank("fixture", [mcq(assessment_only=True, cognitive_mapping={
        "review_status": "HUMAN_REVIEWED", "version": "fixture-v1", "family": "test-family",
        "components": ["coding.variables.assignment"]})])["items"][0]
    assert declared["family_metadata_status"] == "source_review_label_and_shape_valid"
    assert declared["declared_family"] == "test-family"
    assert not declared["publication_authorized"]


def test_full_inventory_includes_quarantined_banks_without_promoting(tmp_path, monkeypatch):
    (tmp_path / "trusted.json").write_text(json.dumps([mcq()]))
    (tmp_path / "draft.json").write_text(json.dumps([mcq()]))
    monkeypatch.setattr(release_preflight, "BACKEND_ROOT", tmp_path)
    monkeypatch.setattr(release_preflight, "BANK_OWNERSHIP", [
        {"bank": "trusted.json", "trust": "TRUSTED"},
        {"bank": "draft.json", "trust": "UNVERIFIED"},
    ])
    default = release_preflight.build_report()
    assert len(default["banks"]) == 1
    full = release_preflight.build_report(include_unverified=True)
    assert full["scope"] == "all_declared_banks"
    assert full["complete_for_scope"] is True
    assert full["duplicate_question_ids"] == {"q1": ["draft.json", "trusted.json"]}
    draft = full["banks"][1]
    assert draft["in_default_review_scope"] is False
    assert draft["items"][0]["publication_authorized"] is False
    assert "source outside default review scope; explicit operator intake required" in draft["items"][0]["blockers"]
    assert full["published_by_this_script"] == 0
