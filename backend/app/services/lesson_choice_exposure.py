"""Prevent exact lesson choices from being reserved as independent questions.

The authored teaching corpus is immutable within a deployed revision. Cache
only fingerprints, never question keys, student exposure or release metadata.
Consider unpublished lessons too: an authored preview may already have been
seen, and publication order must not make a reserved item unsafe later.
"""
from functools import lru_cache
import json
from pathlib import Path

from app.services.question_release import exact_choice_family


def choice_fingerprints(value):
    if isinstance(value, dict):
        options = value.get("options")
        if isinstance(options, list):
            # The existing lesson adapter converts numeric choices to text.
            normalized = [o.get("text") if isinstance(o, dict) else str(o) for o in options]
            fingerprint = exact_choice_family({
                "question": value.get("question") or value.get("prompt") or value.get("text"),
                "options": normalized,
            })
            if fingerprint:
                yield fingerprint
        for child in value.values():
            yield from choice_fingerprints(child)
    elif isinstance(value, list):
        for child in value:
            yield from choice_fingerprints(child)


@lru_cache(maxsize=1)
def lesson_choice_fingerprints():
    from app.content.curriculum.registry import LESSON_REGISTRY, WORLD_REGISTRY

    result = set()
    for row in LESSON_REGISTRY.values():
        result.update(choice_fingerprints(row))
    # Scan raw world rows even when their current route is ambiguous.
    for world in WORLD_REGISTRY.values():
        result.update(choice_fingerprints(world.model_dump()))
    package_dir = Path(__file__).resolve().parents[1] / "content" / "lesson_packages"
    if not package_dir.is_dir():
        raise ValueError("Lesson package source inventory unavailable")
    for path in package_dir.glob("*.json"):
        result.update(choice_fingerprints(json.loads(path.read_bytes())))
    return frozenset(result)


def lesson_choice_exposure_blocker(question):
    if question.get("assessment_only") is not True:
        return None
    fingerprint = exact_choice_family(question)
    if not fingerprint:
        # This guard currently covers choice items only.
        return None
    try:
        known = lesson_choice_fingerprints()
    except (OSError, ValueError, TypeError):
        return "Lesson choice exposure inventory unavailable"
    if fingerprint in known:
        return "Independent choice is already present in authored lesson content"
    return None
