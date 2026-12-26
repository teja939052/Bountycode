"""CLI curriculum validator for BountyCode lesson packages.

Usage:
    python -m app.tools.validate_curriculum <path> [--skills skills.json]

Validates every ``*.json`` lesson package under ``path`` (file or directory)
against the versioned lesson-package schema and the canonical registries
(skill contract, widget types, simulation engines, instructional intents).

Returns exit code 0 if all packages are valid, nonzero otherwise. Errors are
actionable: lesson_id, activity_id, field_path, category, message, expected.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Set

# Allow running as ``python -m app.tools.validate_curriculum`` from the backend
# root or installed package.
try:  # pragma: no cover - executed when invoked as a module
    from app.content.lesson_package import (
        LessonPackage,
        PackageValidationError,
        validate_lesson_package,
    )
    from app.content.curriculum_manifest import (
        INSTRUCTIONAL_INTENT,
        SIMULATION_ENGINE_TYPES,
        WIDGET_TYPES,
    )
except Exception:  # pragma: no cover - fallback for direct script execution
    from content.lesson_package import (  # type: ignore[no-redef]
        LessonPackage,
        PackageValidationError,
        validate_lesson_package,
    )
    from content.curriculum_manifest import (  # type: ignore[no-redef]
        INSTRUCTIONAL_INTENT,
        SIMULATION_ENGINE_TYPES,
        WIDGET_TYPES,
    )


def _load_skill_ids(path: str | None) -> Set[str]:
    if path is None:
        return set()
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    domains = data.get("domains") if isinstance(data, dict) else None
    if not isinstance(domains, dict) or not domains:
        raise ValueError("skill contract must contain nonempty domains")
    ids: Set[str] = set()
    for domain_name, domain in domains.items():
        skills = domain.get("skills") if isinstance(domain, dict) else None
        if not isinstance(skills, list):
            raise ValueError(f"domain {domain_name!r} must contain a skills list")
        for skill in skills:
            sid = skill.get("id") if isinstance(skill, dict) else None
            if not isinstance(sid, str) or not sid.strip():
                raise ValueError(f"invalid skill ID in domain {domain_name!r}")
            if sid in ids:
                raise ValueError(f"duplicate canonical skill ID: {sid}")
            ids.add(sid)
    if not ids:
        raise ValueError("skill contract contains no canonical skill IDs")
    return ids


def _iter_json_files(path: Path) -> List[Path]:
    if path.is_file():
        return [path]
    return sorted(p for p in path.rglob("*.json") if p.is_file())


def validate_package_file(
    file_path: Path, skill_ids: Set[str]
) -> List[PackageValidationError]:
    try:
        raw = json.loads(file_path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        return [
            PackageValidationError(
                lesson_id=file_path.stem,
                activity_id=None,
                field_path="",
                category="schema",
                message=f"invalid JSON: {exc}",
                expected="a valid JSON lesson package",
            )
        ]
    except Exception as exc:  # pragma: no cover - defensive
        return [
            PackageValidationError(
                lesson_id=file_path.stem,
                activity_id=None,
                field_path="",
                category="schema",
                message=f"could not read file: {exc}",
                expected="a readable JSON lesson package",
            )
        ]

    try:
        package = LessonPackage.model_validate(raw)
    except Exception as exc:  # pydantic ValidationError -> structured
        return [
            PackageValidationError(
                lesson_id=raw.get("lesson_id", file_path.stem) if isinstance(raw, dict) else file_path.stem,
                activity_id=None,
                field_path="",
                category="schema",
                message=str(exc),
                expected="a lesson package conforming to the schema",
            )
        ]

    return validate_lesson_package(
        package,
        skill_ids=skill_ids,
        widget_ids=set(WIDGET_TYPES),
        engine_ids=set(SIMULATION_ENGINE_TYPES),
        intent_ids=set(INSTRUCTIONAL_INTENT),
    )


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate BountyCode lesson packages")
    parser.add_argument("path", help="Lesson package file or directory to validate")
    parser.add_argument(
        "--skills",
        default=None,
        help="Path to skill_contract.json (validates skill_id references)",
    )
    parser.add_argument(
        "--release-check", action="store_true",
        help="Require a readable nonempty canonical skill contract for release validation",
    )
    args = parser.parse_args(argv)
    if args.release_check and args.skills is None:
        print("error: --release-check requires --skills", file=sys.stderr)
        return 2

    root = Path(args.path)
    if not root.exists():
        print(f"error: path not found: {root}", file=sys.stderr)
        return 2

    try:
        skill_ids = _load_skill_ids(args.skills)
    except (OSError, ValueError) as exc:
        print(f"error: invalid skill contract: {exc}", file=sys.stderr)
        return 2
    files = _iter_json_files(root)

    if not files:
        print(f"error: no JSON lesson packages found under {root}", file=sys.stderr)
        return 2

    total_errors = 0
    for file_path in files:
        errors = validate_package_file(file_path, skill_ids)
        if errors:
            total_errors += len(errors)
            print(f"\n{file_path}")
            for e in errors:
                act = f" [{e.activity_id}]" if e.activity_id else ""
                field = f" -> {e.field_path}" if e.field_path else ""
                expected = f" (expected: {e.expected})" if e.expected else ""
                print(
                    f"  [{e.category}]{act}{field}: {e.message}{expected}"
                )
        else:
            print(f"ok: {file_path}")

    print(f"\n{len(files)} package(s) validated, {total_errors} error(s).")
    return 1 if total_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
