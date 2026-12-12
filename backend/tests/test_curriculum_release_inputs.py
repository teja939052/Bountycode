"""Regression coverage for fail-closed curriculum validation inputs."""
import json

import pytest

from app.tools.validate_curriculum import _load_skill_ids, main


def test_release_requires_registry(tmp_path):
    assert main([str(tmp_path), "--release-check"]) == 2


def test_explicit_missing_registry_is_error(tmp_path):
    assert main([str(tmp_path), "--skills", str(tmp_path / "missing.json")]) == 2


def test_empty_validation_target_is_error(tmp_path):
    assert main([str(tmp_path)]) == 2


@pytest.mark.parametrize("data", [
    {},
    {"domains": {}},
    {"domains": {"coding": {"skills": []}}},
    {"domains": {"coding": {"skills": [{"id": ""}]}}},
    {"domains": {"coding": {"skills": [{"id": "a"}, {"id": "a"}]}}},
    {"domains": {"coding": {"skills": [{"id": 2}]}}},
])
def test_invalid_registry_is_rejected(tmp_path, data):
    path = tmp_path / "skills.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        _load_skill_ids(str(path))


def test_valid_registry(tmp_path):
    path = tmp_path / "skills.json"
    path.write_text(json.dumps({"domains": {"coding": {"skills": [
        {"id": "coding.variables"}, {"id": "coding.loops"}
    ]}}}), encoding="utf-8")
    assert _load_skill_ids(str(path)) == {"coding.variables", "coding.loops"}
