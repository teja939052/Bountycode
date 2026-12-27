"""Authenticated, explicit preview loader for unreleased Kinetic candidates.

Candidate lessons never enter the normal lesson cache.  This loader is only
used by the dedicated preview route after the environment flag is checked.
It returns the same public projection used by the normal runtime, so private
assessment contracts cannot cross the review boundary.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.content.curriculum.kinetic_intake import load_kinetic_intake
from app.content.curriculum.kinetic_lesson_upgrade import (
    CANDIDATE_PACKAGE_DIR,
    upgrade_row_to_package,
)
from app.content.lesson_access import lesson_available, preview_enabled
from app.content.lesson_package import LessonPackage, package_to_lesson_definition
from app.content.lesson_public import public_lesson_content


def _candidate_path(slug: str, directory: Path) -> Path | None:
    if not slug.startswith("kinetic.") or "/" in slug or "\\" in slug or ".." in slug:
        return None
    path = (directory / f"{slug}.json").resolve()
    if directory.resolve() not in path.parents:
        return None
    return path


def load_candidate_package(slug: str, *, directory: Path | str | None = None) -> LessonPackage | None:
    """Load one candidate from emitted artifacts or deterministically upgrade its intake row."""
    if not preview_enabled():
        return None
    root = Path(directory) if directory is not None else CANDIDATE_PACKAGE_DIR
    path = _candidate_path(slug, root)
    if path is not None and path.is_file():
        try:
            return LessonPackage.model_validate_json(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, json.JSONDecodeError):
            return None
    row = load_kinetic_intake().get(slug)
    if row is None:
        return None
    try:
        package, _ = upgrade_row_to_package(row)
        return LessonPackage.model_validate(package)
    except (TypeError, ValueError, KeyError):
        return None


def load_candidate_preview(slug: str, *, directory: Path | str | None = None) -> dict[str, Any] | None:
    """Return a public, review-only lesson definition or ``None`` when blocked."""
    package = load_candidate_package(slug, directory=directory)
    if package is None:
        return None
    raw = package.model_dump()
    if not lesson_available(raw, slug, preview=True):
        return None
    definition = package_to_lesson_definition(package)
    definition["preview_only"] = True
    definition["trust_status"] = "UNVERIFIED"
    definition["publication_status"] = "UNPUBLISHED"
    definition["candidate_namespace"] = "kinetic"
    return public_lesson_content(definition)


def list_candidate_previews(*, directory: Path | str | None = None) -> list[dict[str, Any]]:
    """List candidate metadata without exposing answer-bearing contracts."""
    if not preview_enabled():
        return []
    result = []
    for slug in sorted(load_kinetic_intake()):
        package = load_candidate_package(slug, directory=directory)
        if package is None:
            continue
        result.append({
            "id": package.lesson_id,
            "title": package.title,
            "skill_id": package.skill_id,
            "estimated_minutes": package.estimated_minutes,
            "preview_only": True,
            "trust_status": "UNVERIFIED",
            "publication_status": "UNPUBLISHED",
        })
    return result
