"""Prove cache invalidation, corruption recovery and no inherited release credit."""
import json
import pytest

from app.scripts import audit_sprint_coverage as audit
from app.scripts.sprint_validation_cache import MechanicalValidationCache, validation_context


def dependencies():
    return {name: {"files": {f"{name}/owner.py": "a"}, "unresolved_patterns": []}
            for name in ("design", "graph_and_lesson", "behavior_and_renderer",
                         "browser_runtime", "planner_and_persistence", "composer_and_validation",
                         "judge_and_evidence", "candidate_bank_sources")}


def package_bytes():
    return (audit.ROOT / "backend/app/content/lesson_packages/c.arrays.01.json").read_bytes()


def test_context_invalidates_each_dependency_group_and_missing_inputs():
    deps = dependencies()
    first, blockers = validation_context(deps, {"a.x"})
    assert first and not blockers
    for name, group in deps.items():
        if name == "candidate_bank_sources":
            continue
        key = next(iter(group["files"]))
        group["files"][key] = "changed"
        assert validation_context(deps, {"a.x"})[0] != first
        group["files"][key] = "a"
    assert validation_context(deps, {"a.y"})[0] != first
    deps["judge_and_evidence"]["unresolved_patterns"] = ["judge.py"]
    assert validation_context(deps, {"a.x"}) == (None, ["judge_and_evidence:judge.py"])


def test_package_bytes_are_per_item_and_missing_bank_never_cached_as_release():
    deps = dependencies()
    before, _ = validation_context(deps, {"a.x"})
    deps["graph_and_lesson"]["files"]["backend/app/content/lesson_packages/x.json"] = "changed"
    deps["candidate_bank_sources"]["unresolved_patterns"] = ["missing-bank.json"]
    assert validation_context(deps, {"a.x"}) == (before, [])


def test_cache_honors_content_and_filename_and_rechecks_global_collision(tmp_path):
    packages = tmp_path / "packages"
    packages.mkdir()
    first = packages / "c.arrays.01.json"
    first.write_bytes(package_bytes())
    skills = set(audit.all_canonical_ids())
    context, _ = validation_context(dependencies(), skills)
    cache = MechanicalValidationCache(tmp_path / "cache", audit.ROOT, context)
    initial = audit.package_inventory(packages, skills, cache)
    assert (cache.hits, cache.misses) == (0, 1)
    assert not initial["reviewed_or_released_certified"]

    same = MechanicalValidationCache(tmp_path / "cache", audit.ROOT, context)
    assert audit.package_inventory(packages, skills, same) == initial
    assert (same.hits, same.misses) == (1, 0)

    # Rename/copy cannot inherit filename check, sibling ID duplication is live.
    duplicate = packages / "copy.json"
    duplicate.write_bytes(first.read_bytes())
    collision = audit.package_inventory(packages, skills, same)
    assert collision["duplicate_package_ids"] == ["c.arrays.01"]
    assert all("duplicate_package_identity" in r["structural_errors"] for r in collision["packages"])
    duplicate.unlink()
    assert audit.package_inventory(packages, skills, same) == initial

    doc = json.loads(first.read_bytes())
    doc["skill_id"] = "fictional.skill"
    first.write_text(json.dumps(doc))
    changed = audit.package_inventory(packages, skills, same)
    assert "skill" in changed["packages"][0]["structural_errors"]
    assert changed["structural_checks_clear"] == 0
    assert not changed["reviewed_or_released_certified"]


def test_corrupt_entry_is_revalidated_and_cache_forbids_release_fields(tmp_path):
    packages = tmp_path / "packages"
    packages.mkdir()
    source = packages / "c.arrays.01.json"
    source.write_bytes(package_bytes())
    skills = set(audit.all_canonical_ids())
    context, _ = validation_context(dependencies(), skills)
    cache = MechanicalValidationCache(tmp_path / "cache", audit.ROOT, context)
    initial = audit.package_inventory(packages, skills, cache)
    entry = next(cache.directory.glob("*.json"))
    entry.write_text('{"row":{"approved":true}}')
    repaired = audit.package_inventory(packages, skills, cache)
    assert repaired == initial
    assert (cache.hits, cache.misses) == (0, 2)
    row = repaired["packages"][0]
    with pytest.raises(ValueError, match="mechanical results"):
        cache.put(row["file"], row["sha256"], {**row, "approved": True})


def test_cache_rejects_repository_publishing_path_and_symlink(tmp_path):
    with pytest.raises(ValueError, match="ignored sprint cache"):
        MechanicalValidationCache(audit.ROOT / "backend/app/data/releases", audit.ROOT, "x")
    outside = tmp_path / "outside"
    outside.mkdir()
    link = tmp_path / "linked"
    link.symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError, match="symbolic links"):
        MechanicalValidationCache(link, audit.ROOT, "x")


def test_cross_objective_hint_repetition_recomputed_on_warm_cache(tmp_path):
    packages = tmp_path / "packages"
    packages.mkdir()
    original = json.loads(package_bytes())
    for index, objective in enumerate(("Array traversal", "Array bounds")):
        doc = {**original, "lesson_id": f"example.{index}", "activities": [
            {**original["activities"][0], "objective": objective,
             "hints": ["Inspect the value!"] if index == 0 else ["inspect THE VALUE"]},
        ]}
        (packages / f"example.{index}.json").write_text(json.dumps(doc))
    skills = set(audit.all_canonical_ids())
    context, _ = validation_context(dependencies(), skills)
    cache = MechanicalValidationCache(tmp_path / "cache", audit.ROOT, context)
    cold = audit.package_inventory(packages, skills, cache)
    assert cold["hint_diversity"] == {"occurrences": 2, "distinct_normalized": 1,
        "repeated_across_objectives": 1, "affected_lessons": ["example.0", "example.1"], "review_required": True}
    assert "Inspect the value" not in json.dumps(cold)
    assert audit.package_inventory(packages, skills, cache) == cold
    assert (cache.hits, cache.misses) == (2, 2)
    (packages / "example.1.json").unlink()
    assert audit.package_inventory(packages, skills, cache)["hint_diversity"]["repeated_across_objectives"] == 0
