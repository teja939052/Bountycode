import copy
import json
import sys

import pytest

from app.tools import generate_lesson_packages as generator


def existing_package_fixture():
    # Reuse a real existing package solely as a mechanically valid test input.
    # No human approval/release assertion or generated question keys.
    p = generator.REPOSITORY_ROOT / "backend/app/content/lesson_packages/aptitude.algebra.01.json"
    return json.loads(p.read_text())


def test_valid_existing_package_composes_in_external_quarantine(tmp_path):
    source = existing_package_fixture()
    original = copy.deepcopy(source)
    assert generator.emit(source, tmp_path) == []
    candidate = json.loads((tmp_path / f'{source["lesson_id"]}.json').read_text())
    assert candidate["lesson_id"] == source["lesson_id"]
    assert candidate["skill_id"] == source["skill_id"]
    assert source == original
    assert candidate.get("publication_status") != "PUBLISHED"


def test_candidate_rejects_noncanonical_skill_and_prerequisite(tmp_path):
    source = existing_package_fixture()
    source["skill_id"] = "unknown.invalid"
    source["prerequisites"] = ["unknown.prerequisite"]
    errors = generator.emit(source, tmp_path)
    assert len(errors) == 1
    assert "not a canonical skill" in errors[0]
    assert "prerequisite skill" in errors[0]
    assert not list(tmp_path.iterdir())


def test_candidate_rejects_semantic_failure(tmp_path):
    source = existing_package_fixture()
    source["activities"][0]["parameters"] = {}
    assert generator.emit(source, tmp_path)
    assert not list(tmp_path.iterdir())


def test_output_never_overwrites_existing_candidate(tmp_path):
    source = existing_package_fixture()
    target = tmp_path / f'{source["lesson_id"]}.json'
    target.write_bytes(b"original artifact")
    assert "already exists" in generator.emit(source, tmp_path)[0]
    assert target.read_bytes() == b"original artifact"


def test_live_source_path_and_symlink_refused(tmp_path):
    live = generator.REPOSITORY_ROOT / "backend/app/content/lesson_packages"
    source = existing_package_fixture()
    before = (live / f'{source["lesson_id"]}.json').read_bytes()
    assert generator.emit(source, live)
    symlink = tmp_path / "redirect"
    symlink.symlink_to(live, target_is_directory=True)
    assert generator.emit(source, symlink)
    assert (live / f'{source["lesson_id"]}.json').read_bytes() == before


def test_traversal_id_rejected(tmp_path):
    source = existing_package_fixture()
    source["lesson_id"] = "../not-a-candidate"
    assert generator.emit(source, tmp_path) == ["invalid candidate lesson_id"]
    assert not list(tmp_path.iterdir())


def test_run_reports_blocked_and_composed_not_release(tmp_path, monkeypatch):
    source = existing_package_fixture()
    bad = {**source, "skill_id": "unknown.invalid", "lesson_id": "test.invalid"}
    monkeypatch.setattr(generator, "LESSONS", [source, bad])
    monkeypatch.setattr(sys, "argv", ["generator", "--out", str(tmp_path)])
    assert generator.main() == 1
    report_path = tmp_path / "candidate-generation-report.json"
    report = json.loads(report_path.read_text())
    assert report["definitions_checked"] == 2
    assert report["composed_quarantine"] == report["blocked"] == 1
    assert report["candidate_only"] is True
    assert report["reviewed_by_generator"] == report["released_by_generator"] == 0
    assert report["source_bound_outcome_coverage_verified"] is False
    before = report_path.read_bytes()
    assert generator.main() == 1
    assert report_path.read_bytes() == before


def test_invalid_limit_does_not_generate(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["generator", "--out", str(tmp_path), "--limit", "0"])
    with pytest.raises(SystemExit) as error:
        generator.main()
    assert error.value.code == 2
    assert not list(tmp_path.iterdir())
