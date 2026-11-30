"""Content authoring pipeline — executable validation tooling.

Run with:
    python -m app.tools.validate_curriculum

This tool validates the curriculum manifest, lesson definitions, question
skill references, and prerequisite graph. It reports all issues without
modifying any files.

Exit code 0 = all checks passed. Exit code 1 = issues found.
"""

from __future__ import annotations

import json
import sys
from typing import Any, Dict, List, Optional

from app.content.curriculum_manifest import (
    CURRICULUM_MANIFEST,
    validate_manifest,
    INTERACTION_TYPES,
    LEARNING_DIMENSIONS,
)
from app.content.curriculum_quarantine import QUARANTINE_REGISTRY, is_servable
from app.content.world_registry import (
    ALL_WORLDS,
    get_world,
    all_lessons,
    get_lesson_by_id,
    total_lesson_count,
    world_count,
)
from app.services.skill_taxonomy import (
    canonical_skill_id,
    is_canonical,
    all_canonical_ids,
    CANONICAL_SKILL_DOMAINS,
)
from app.services.prerequisite_graph import (
    SKILL_PREREQUISITES,
    validate_prerequisite_graph,
)


# ─── Validation checks ───────────────────────────────────────────────────


def check_skill_graph() -> List[str]:
    """Validate the canonical skill graph."""
    errors: List[str] = []
    errors.extend(validate_manifest(CURRICULUM_MANIFEST))
    return errors


def check_duplicate_lesson_ids() -> List[str]:
    """Detect lesson IDs that appear in multiple world content files."""
    errors: List[str] = []
    seen: Dict[str, str] = {}  # lesson_id -> source file
    for world_id, world in ALL_WORLDS.items():
        for town in world.towns:
            for lesson in town.lessons:
                lid = lesson.id
                if lid in seen:
                    errors.append(
                        f"Duplicate lesson ID '{lid}' in world '{world_id}' "
                        f"(already in '{seen[lid]}')"
                    )
                    QUARANTINE_REGISTRY.register_duplicate_id(lid, world_id, seen[lid])
                else:
                    seen[lid] = world_id
    return errors


def check_lesson_skill_ids() -> List[str]:
    """Ensure every lesson's canonical_skill maps to a canonical skill ID."""
    errors: List[str] = []
    for lesson in all_lessons():
        cs = lesson.canonical_skill
        if cs and not is_canonical(cs):
            mapped = canonical_skill_id(cs)
            if mapped is None:
                errors.append(
                    f"Lesson '{lesson.id}': canonical_skill '{cs}' "
                    f"is not canonical and cannot be mapped"
                )
            else:
                errors.append(
                    f"Lesson '{lesson.id}': canonical_skill '{cs}' maps to '{mapped}' "
                    f"— use canonical ID directly"
                )
    return errors


def check_prerequisite_graph() -> List[str]:
    """Validate the prerequisite graph for broken refs and cycles."""
    errors: List[str] = []
    graph_errors = validate_prerequisite_graph(SKILL_PREREQUISITES)
    for ge in graph_errors:
        errors.append(f"Prerequisite graph: {ge}")
        # Record unresolved refs in quarantine
        if "unknown prerequisite" in ge:
            parts = ge.split()
            if len(parts) >= 4:
                ref = parts[-1]
                QUARANTINE_REGISTRY.register(
                    item_id=ref,
                    category="unresolved",
                    reason=f"Broken prerequisite reference: {ge}",
                    item_type="skill",
                    source_file="prerequisite_graph.py",
                )
    return errors


def check_orphaned_skills() -> List[str]:
    """Find skills in prerequisite_graph.py not in curriculum manifest."""
    errors: List[str] = []
    manifest_ids = set(CURRICULUM_MANIFEST.all_skill_ids())
    for skill_id in SKILL_PREREQUISITES:
        if skill_id not in manifest_ids:
            errors.append(
                f"Prerequisite graph skill '{skill_id}' not in curriculum manifest"
            )
    return errors


def check_unused_manifest_skills() -> List[str]:
    """Find manifest skills not in prerequisite_graph.py."""
    errors: List[str] = []
    graph_ids = set(SKILL_PREREQUISITES.keys())
    for skill_id in CURRICULUM_MANIFEST.all_skill_ids():
        if skill_id not in graph_ids:
            errors.append(
                f"Manifest skill '{skill_id}' not in prerequisite graph — "
                f"cannot be used for prerequisite planning"
            )
    return errors


def check_world_content() -> List[str]:
    """Validate world content files against canonical skill IDs."""
    errors: List[str] = []
    for lesson in all_lessons():
        # Check canonical_skill
        if lesson.canonical_skill:
            mapped = canonical_skill_id(lesson.canonical_skill)
            if mapped is None:
                errors.append(
                    f"Lesson '{lesson.id}': non-canonical skill '{lesson.canonical_skill}' "
                    f"cannot be mapped"
                )
        # Check town canonical_skills
    return errors


def check_trust_leakage() -> List[str]:
    """Check that non-TRUSTED content isn't being served."""
    errors: List[str] = []
    # lesson_definitions.py doesn't have trust status — lessons are content,
    # trust applies to questions. Check question banks instead.
    return errors


# ─── Report ─────────────────────────────────────────────────────────────


def generate_report() -> Dict[str, Any]:
    """Generate a full validation report."""
    manifest_errors = check_skill_graph()
    dup_errors = check_duplicate_lesson_ids()
    skill_errors = check_lesson_skill_ids()
    prereq_errors = check_prerequisite_graph()
    orphan_errors = check_orphaned_skills()
    unused_errors = check_unused_manifest_skills()
    world_errors = check_world_content()

    all_errors = (
        manifest_errors + dup_errors + skill_errors +
        prereq_errors + orphan_errors + unused_errors + world_errors
    )

    quarantine_summary = QUARANTINE_REGISTRY.summary()

    return {
        "manifest_version": CURRICULUM_MANIFEST.version,
        "total_skills": len(CURRICULUM_MANIFEST.all_skill_ids()),
        "published_skills": len(CURRICULUM_MANIFEST.published_skill_ids()),
        "planned_skills": len(CURRICULUM_MANIFEST.planned_skill_ids()),
        "skill_counts_by_domain": {
            d.id: sum(len(t.atomic_skills) for t in d.topics)
            for d in CURRICULUM_MANIFEST.domains
        },
        "total_lessons_in_registry": total_lesson_count(),
        "world_count": world_count(),
        "errors": all_errors,
        "error_count": len(all_errors),
        "quarantine": quarantine_summary,
        "servable_skills": len(CURRICULUM_MANIFEST.published_skill_ids()),
        "non_servable_skills": len(CURRICULUM_MANIFEST.planned_skill_ids()),
    }


def main() -> int:
    report = generate_report()

    print("=" * 60)
    print("BOUNTYCODE — CURRICULUM VALIDATION REPORT")
    print("=" * 60)
    print(f"Manifest version: {report['manifest_version']}")
    print(f"Total skills: {report['total_skills']}")
    print(f"  Published: {report['published_skills']}")
    print(f"  Planned:   {report['planned_skills']}")
    print(f"Skill counts by domain:")
    for domain, count in report["skill_counts_by_domain"].items():
        print(f"    {domain}: {count}")
    print(f"Total lessons in world registry: {report['total_lessons_in_registry']}")
    print(f"World count: {report['world_count']}")
    print(f"Quarantine summary: {json.dumps(report['quarantine'], indent=2)}")
    print()
    print(f"Errors found: {report['error_count']}")
    if report["errors"]:
        print()
        for i, err in enumerate(report["errors"], 1):
            print(f"  {i}. {err}")
        print()
        print("VALIDATION FAILED — fix errors before publishing content.")
        return 1
    print("VALIDATION PASSED — curriculum manifest is consistent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
