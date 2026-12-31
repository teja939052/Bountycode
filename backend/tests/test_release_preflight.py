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
