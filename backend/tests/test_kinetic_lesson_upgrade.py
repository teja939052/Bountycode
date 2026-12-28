"""Semantic, privacy and review-boundary tests for upgraded Kinetic candidates."""

from __future__ import annotations

import json

import pytest

from app.content.curriculum import candidate_preview
from app.content.curriculum.kinetic_lesson_upgrade import (
    assert_public_package,
    upgrade_recovered_lessons,
)
from app.content.lesson_package import LessonPackage
from app.tools.validate_curriculum_semantic import validate_semantic
from app.services.skill_taxonomy import all_canonical_ids
import app.routes.lesson_runtime as lesson_runtime_route
import app.services.lesson_runtime as lesson_runtime_service


def test_full_intake_is_upgraded_with_private_contracts_and_topic_rules():
    packages, contracts, report = upgrade_recovered_lessons()

    assert report["source_count"] == 2204
    assert report["candidate_count"] == 2204
    assert len(contracts) == 2204 * 5
    assert report["trust_status"] == "UNVERIFIED"
    assert report["publication_status"] == "UNPUBLISHED"
    assert report["runtime_serving"] is False
    assert len(report["topic_rules"]) >= 15

    for package_data in packages:
        assert_public_package(package_data)
        package = LessonPackage.model_validate(package_data)
        assert len(package.activities) == 7
        assert {activity.intent for activity in package.activities} == {
            "feel", "discover", "predict", "construct", "debug", "transfer", "retrieve"
        }
        assert package.prerequisites
        assert package.misconception_ids
        assert all(len(activity.hints) == 3 for activity in package.activities)
        assert all(
            activity.assessment_ref in contracts
            for activity in package.activities
            if activity.scored
        )


def test_candidate_packages_are_semantically_valid_and_prompts_are_not_repeated():
    packages, _, _ = upgrade_recovered_lessons()
    canonical = set(all_canonical_ids())
    for data in packages:
        package = LessonPackage.model_validate(data)
        errors = validate_semantic(package)
        assert not [error for error in errors if error.severity == "error"], package.lesson_id
        prompts = [
            activity.parameters.get("prompt")
            for activity in package.activities
            if isinstance(activity.parameters.get("prompt"), str)
        ]
        assert len(prompts) == len(set(prompts)), package.lesson_id
        assert package.skill_id in canonical


def test_scored_activity_public_contracts_are_exact_and_repairs_are_linked():
    packages, contracts, _ = upgrade_recovered_lessons()
    for data in packages:
        for activity in data["activities"]:
            if not activity["scored"]:
                continue
            contract = contracts[activity["assessment_ref"]]
            assert contract["question"] == activity["parameters"]["prompt"]
            assert contract["options"] == activity["parameters"].get("options", [])
            assert "answer_key" not in activity
        metadata = data["personalization_metadata"]
        assert metadata["repair_links"]["repair_activity_id"].endswith(".debug")
        assert metadata["repair_links"]["retest_activity_id"].endswith(".transfer")


def test_dns_and_specialized_lessons_get_real_scenarios():
    packages, contracts, _ = upgrade_recovered_lessons()
    dns = next(package for package in packages if package["personalization_metadata"]["topic_key"] == "dns_ttl_cache")
    discover = next(activity for activity in dns["activities"] if activity["intent"] == "discover")
    assert discover["widget_id"] == "network_lab"
    assert discover["parameters"]["network_scenario"] == "dns_ttl_cache"
    assert discover["parameters"]["records"][0]["ttl_seconds"] > 0

    specialized = next(package for package in packages if package["personalization_metadata"]["topic_key"] == "c_pointer_memory")
    pointer_discover = next(activity for activity in specialized["activities"] if activity["intent"] == "discover")
    assert pointer_discover["simulation_engine_id"] == "c_memory_v1"
    assert pointer_discover["parameters"]["initial_values"]
    ref = next(activity["assessment_ref"] for activity in specialized["activities"] if activity["intent"] == "predict")
    assert contracts[ref]["status"] == "UNVERIFIED"
    assert "answer_key" in contracts[ref]


@pytest.mark.asyncio
async def test_candidate_preview_is_flagged_and_public_only(monkeypatch):
    monkeypatch.setattr(candidate_preview, "preview_enabled", lambda: True)
    preview = candidate_preview.load_candidate_preview("kinetic.c.005.v1")
    assert preview is not None
    assert preview["preview_only"] is True
    assert preview["trust_status"] == "UNVERIFIED"
    serialized = json.dumps(preview)
    for forbidden in ("correct_index", "answer_key", "private_tests", "expected_output"):
        assert forbidden not in serialized


def test_candidate_preview_rejects_path_traversal_and_disabled_preview(monkeypatch):
    monkeypatch.setattr(candidate_preview, "preview_enabled", lambda: False)
    assert candidate_preview.load_candidate_preview("kinetic.c.005.v1") is None
    assert candidate_preview.load_candidate_package("../secret") is None


@pytest.mark.asyncio
async def test_preview_route_is_separate_from_public_content_cache(monkeypatch):
    monkeypatch.setattr(lesson_runtime_route, "preview_enabled", lambda: True)
    monkeypatch.setattr(candidate_preview, "preview_enabled", lambda: True)
    response = await lesson_runtime_route.get_candidate_preview("kinetic.c.005.v1", user={"id": "reviewer", "is_admin": True})
    assert response["preview_only"] is True
    assert response["publication_status"] == "UNPUBLISHED"
    assert "kinetic.c.005.v1" not in lesson_runtime_route.LESSON_CONTENT_CACHE

    with pytest.raises(Exception) as forbidden:
        await lesson_runtime_route.get_candidate_preview("kinetic.c.005.v1", user={"id": "student", "is_admin": False, "role": "student"})
    assert getattr(forbidden.value, "status_code", None) == 403

    monkeypatch.setattr(lesson_runtime_route, "preview_enabled", lambda: False)
    with pytest.raises(Exception) as exc:
        await lesson_runtime_route.get_candidate_preview("kinetic.c.005.v1", user={"id": "reviewer"})
    assert getattr(exc.value, "status_code", None) == 404


def test_review_runtime_adapts_candidate_without_promoting_it(monkeypatch):
    monkeypatch.setattr(lesson_runtime_service, "preview_enabled", lambda: True)
    monkeypatch.setattr(candidate_preview, "preview_enabled", lambda: True)
    lesson = lesson_runtime_service._available_runtime_lesson("kinetic.c.005.v1")
    assert lesson is not None
    assert len(lesson["steps"]) == 7
    assert lesson["personalization_metadata"]["preview_only"] is True
    assert "kinetic.c.005.v1" not in lesson_runtime_route.LESSON_CONTENT_CACHE
