"""Regression coverage for the three vertical packages with invalid intents."""

from __future__ import annotations

import json
from pathlib import Path

from app.content.curriculum_manifest import INSTRUCTIONAL_INTENT
from app.content.lesson_package import LessonPackage, validate_lesson_package


PACKAGE_DIR = Path(__file__).parents[1] / "app" / "content" / "lesson_packages"
VERTICAL_PACKAGE_NAMES = (
    "c.pointers.memory.vertical.01.json",
    "cpp.references.ownership.vertical.01.json",
    "python.mutability.aliasing.vertical.01.json",
)


def _load_package(name: str) -> LessonPackage:
    raw = json.loads((PACKAGE_DIR / name).read_text(encoding="utf-8"))
    return LessonPackage.model_validate(raw)


def test_vertical_packages_use_only_canonical_instructional_intents():
    for name in VERTICAL_PACKAGE_NAMES:
        package = _load_package(name)

        assert {activity.intent for activity in package.activities} <= set(INSTRUCTIONAL_INTENT)
        arena = next(activity for activity in package.activities if activity.id == "assessment_arena")
        assert arena.intent == "transfer"
        assert arena.scored is True
        assert arena.assessment_ref

        errors = validate_lesson_package(
            package,
            skill_ids=set(),
            intent_ids=set(INSTRUCTIONAL_INTENT),
        )
        assert errors == []
