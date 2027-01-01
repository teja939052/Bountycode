from collections import Counter

import pytest

from app.content.curriculum.registry import (
    AMBIGUOUS_LESSON_SLUGS,
    LESSON_REGISTRY,
    LESSON_SLUGS,
    get_lesson_dict,
)
from app.content.lesson_access import lesson_available
from app.data.worlds_data import WORLD_REGISTRY


@pytest.mark.parametrize("slug", ["d-1", "d-2", "d-boss"])
def test_actual_conflicting_legacy_sources_preserved_but_blocked(slug):
    source_levels = [(w.id, t.id, level) for w in WORLD_REGISTRY.values()
                     for t in w.towns for level in t.levels if level.id == slug]
    assert {world for world, _, _ in source_levels} == {"recursion", "dynamic"}
    assert len({level.title for _, _, level in source_levels}) == 2
    assert slug in AMBIGUOUS_LESSON_SLUGS
    assert Counter(LESSON_SLUGS)[slug] == 2  # Source inventory is not silently deduplicated.
    assert get_lesson_dict(slug) is None
    for _, _, level in source_levels:
        raw = level.model_dump()
        assert not lesson_available(raw, slug, preview=True)
        assert not lesson_available(raw, slug, preview=False)
        # Even a different supplied route slug cannot make the ambiguous source ID eligible.
        assert not lesson_available(raw, "different-route", preview=True)


def test_all_detected_legacy_collisions_are_blocked_without_renaming():
    duplicates = {key for key, n in Counter(LESSON_SLUGS).items() if n > 1}
    assert duplicates == AMBIGUOUS_LESSON_SLUGS
    assert all(get_lesson_dict(slug) is None for slug in duplicates)


def test_unambiguous_existing_registry_and_world_lookup_unchanged():
    assert get_lesson_dict("variables_state") is LESSON_REGISTRY["variables_state"]
    world_level = next(level for world in WORLD_REGISTRY.values() for town in world.towns
                       for level in town.levels
                       if level.id not in AMBIGUOUS_LESSON_SLUGS and level.id not in LESSON_REGISTRY)
    assert get_lesson_dict(world_level.id) == world_level.model_dump()
