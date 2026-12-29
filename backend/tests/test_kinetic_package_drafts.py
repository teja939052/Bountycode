"""Contracts for the isolated Kinetic intake -> draft package conversion."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.content.curriculum.kinetic_intake import load_kinetic_intake
from app.content.curriculum.kinetic_package_drafts import (
    DRAFT_PACKAGE_DIR,
    RUNTIME_PACKAGE_DIR,
    convert_kinetic_intake,
    draft_to_package,
    emit_kinetic_drafts,
)
from app.content.curriculum_manifest import INSTRUCTIONAL_INTENT
from app.content.lesson_package import LessonPackage, validate_lesson_package
from app.services.skill_taxonomy import is_canonical


def test_conversion_count_matches_registered_intake_and_dedupes_existing_ids():
    intake = load_kinetic_intake()
    converted = convert_kinetic_intake()
    assert len(converted) == len(intake) == 2204

    one_id = next(iter(intake))
    deduped = convert_kinetic_intake({one_id})
    assert len(deduped) == len(converted) - 1
    assert one_id not in {package["lesson_id"] for package in deduped}


def test_every_converted_package_uses_canonical_skill_and_remains_draft():
    packages = convert_kinetic_intake()
    for package in packages:
        assert is_canonical(package["skill_id"])
        metadata = package["personalization_metadata"]
        assert metadata["trust_status"] == "UNVERIFIED"
        assert metadata["publication_status"] == "UNPUBLISHED"
        assert metadata["draft_only"] is True
        assert validate_lesson_package(LessonPackage.model_validate(package), skill_ids=set()) == []


def test_private_answer_fields_never_cross_into_a_draft_package():
    source = next(iter(load_kinetic_intake().values()))
    package = draft_to_package(source)
    serialized = json.dumps(package)

    forbidden = {
        "correct_index",
        "correct_answer",
        "expected_output",
        "expected_stdout",
        "hidden_tests",
        "private_answer",
        "private_tests",
        "solution",
        "test_cases",
    }

    def walk(value):
        if isinstance(value, dict):
            for key, child in value.items():
                assert key not in forbidden
                yield from walk(child)
        elif isinstance(value, list):
            for child in value:
                yield from walk(child)

    list(walk(package))
    assert "correct_index" not in serialized
    assert all(
        activity["assessment_ref"].startswith("draft:")
        for activity in package["activities"]
        if activity["scored"]
    )


@pytest.mark.parametrize(
    ("domain", "expected_widget"),
    [
        ("c", "execution_lab"),
        ("dsa", "data_structure_lab"),
        ("quant", "math_lab"),
        ("reasoning", "constraint_lab"),
        ("verbal", "language_lab"),
        ("sql", "relational_lab"),
        ("os", "system_lab"),
        ("cn", "network_lab"),
        ("git_se", "git_lab"),
        ("interview", "interview_lab"),
    ],
)
def test_domain_selects_a_registered_widget(domain, expected_widget):
    source = next(row for row in load_kinetic_intake().values() if row["domain"] == domain)
    package = draft_to_package(source)
    assert package["activities"][0]["widget_id"] == expected_widget


def test_each_package_contains_the_seven_canonical_activity_intents():
    source = next(iter(load_kinetic_intake().values()))
    package = draft_to_package(source)
    draft_intents = [
        "discover", "predict", "construct", "debug", "compare", "transfer", "retrieve",
    ]
    assert [activity["intent"] for activity in package["activities"]] == draft_intents
    assert set(draft_intents) <= set(INSTRUCTIONAL_INTENT)
    assert len({activity["id"] for activity in package["activities"]}) == 7


def test_emitter_is_draft_only_and_does_not_touch_runtime_packages(tmp_path: Path):
    destination = tmp_path / "drafts" / "kinetic"
    result = emit_kinetic_drafts(destination, existing_package_dir=tmp_path / "empty-runtime")
    assert result.output_dir == destination.resolve()
    assert result.manifest_path == (tmp_path / "drafts" / "kinetic.manifest.json").resolve()
    assert len(result.emitted_ids) == 2204
    assert len(list(destination.glob("*.json"))) == 2204
    manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
    assert manifest["converted_count"] == 2204
    assert manifest["runtime_serving"] is False
    assert manifest["trust_status"] == "UNVERIFIED"
    assert not (RUNTIME_PACKAGE_DIR / "kinetic.c.005.v1.json").exists()
    assert DRAFT_PACKAGE_DIR != RUNTIME_PACKAGE_DIR
    with pytest.raises(ValueError, match="runtime directory"):
        emit_kinetic_drafts(RUNTIME_PACKAGE_DIR, existing_package_dir=tmp_path / "empty-runtime")
