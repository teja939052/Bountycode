"""Reconcile the reviewed-lesson target without promoting draft inventory.

This audit deliberately keeps four different things separate:

* versioned lesson packages (the only source inspected for actual authored
  module content);
* staged Kinetic intake (draft candidates, never completion);
* the two historical recovery blobs (existing but still unverified drafts); and
* the recent Git batch (changed files, never a module count).

The report is evidence, not a release decision.  It does not read a coverage
ledger or count metadata rows as lessons.

Run from ``backend``::

    python scripts/audit_curriculum_reconciliation.py \
      --head c7646b9298b3dee47daffade1f12d205addcdf65 \
      --output ../docs/content/production-rollout/CURRICULUM_INVENTORY_RECONCILIATION.json
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import subprocess
import sys
from typing import Any, Iterable

# ``python scripts/<tool>.py`` does not add ``backend`` to sys.path on all
# supported launchers; make the repository-local package import explicit.
BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.scripts.audit_learning_release import audit_versioned_packages
from app.content.curriculum.kinetic_intake import load_kinetic_intake


TARGET_REVIEWED_LESSONS = 2_000
CHECKPOINT = "c7646b9298b3dee47daffade1f12d205addcdf65"

# These are the two explicitly named recovery commits in the curriculum
# history.  Their rows are retained as recovery evidence, not re-served.
RECOVERY_SOURCES = (
    {
        "commit": "05eddced",
        "path": "backend/app/data/intake/experience_v1/consolidated/"
        "kinetic_expansion02_systems_and_reasoning.json",
    },
    {
        "commit": "2efc643e",
        "path": "backend/app/data/intake/experience_v1/consolidated/"
        "kinetic_expansion01_applied_gaps.json",
    },
)


def _git(repo_root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo_root), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def _json_rows_from_blob(repo_root: Path, commit: str, path: str) -> list[dict[str, Any]]:
    raw = json.loads(_git(repo_root, "show", f"{commit}:{path}"))
    if not isinstance(raw, list) or any(not isinstance(row, dict) for row in raw):
        raise ValueError(f"recovery blob must be a list of objects: {commit}:{path}")
    return raw


def _scan_package_identity(package_dir: Path) -> dict[str, Any]:
    """Scan package IDs without treating any other JSON field as completion."""
    rows: list[dict[str, Any]] = []
    parse_errors: list[str] = []
    for path in sorted(package_dir.glob("*.json")):
        try:
            raw = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            parse_errors.append(f"{path.name}:{type(exc).__name__}")
            raw = None
        lesson_id = raw.get("lesson_id") if isinstance(raw, dict) else None
        rows.append(
            {
                "file": path.name,
                "lesson_id": lesson_id if isinstance(lesson_id, str) and lesson_id else None,
                "filename_id": path.stem,
            }
        )

    by_id: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        if row["lesson_id"]:
            by_id[row["lesson_id"]].append(row["file"])
    duplicate_ids = sorted(key for key, files in by_id.items() if len(files) > 1)
    missing_ids = sorted(row["file"] for row in rows if not row["lesson_id"])
    mismatches = sorted(
        (
            {
                "file": row["file"],
                "lesson_id": row["lesson_id"],
            }
            for row in rows
            if row["lesson_id"] != row["filename_id"]
        ),
        key=lambda row: row["file"],
    )
    return {
        "package_files": len(rows),
        "unique_lesson_ids": len(by_id),
        "duplicate_ids": duplicate_ids,
        "duplicate_records": sum(len(files) - 1 for files in by_id.values() if len(files) > 1),
        "missing_ids": missing_ids,
        "filename_id_mismatches": mismatches,
        "parse_errors": parse_errors,
    }


def _engine_coverage(package_dir: Path) -> dict[str, Any]:
    """Count declared engines and compare them with the actual runtime registry."""
    activity_counts: Counter[str] = Counter()
    module_ids_by_engine: dict[str, set[str]] = defaultdict(set)
    modules_without_engine = 0
    for path in sorted(package_dir.glob("*.json")):
        try:
            raw = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        module_id = raw.get("lesson_id") if isinstance(raw, dict) else None
        declared = {
            activity.get("simulation_engine_id")
            for activity in (raw.get("activities", []) if isinstance(raw, dict) else [])
            if isinstance(activity, dict) and activity.get("simulation_engine_id")
        }
        if not declared:
            modules_without_engine += 1
        for engine_id in declared:
            activity_counts[engine_id] += sum(
                1
                for activity in raw.get("activities", [])
                if isinstance(activity, dict)
                and activity.get("simulation_engine_id") == engine_id
            )
            if isinstance(module_id, str) and module_id:
                module_ids_by_engine[engine_id].add(module_id)

    # lesson_runtime imports the canonical engine registrations, including
    # compatibility aliases, rather than inferring availability from a label.
    try:
        from app.services.lesson_runtime import SIMULATION_ENGINES

        runtime_ids = set(SIMULATION_ENGINES)
    except Exception as exc:  # pragma: no cover - defensive audit reporting
        runtime_ids = set()
        runtime_error = type(exc).__name__
    else:
        runtime_error = None

    declared_ids = set(activity_counts)
    by_engine = {
        engine_id: {
            "activity_count": activity_counts[engine_id],
            "module_count": len(module_ids_by_engine[engine_id]),
            "runtime_registered": engine_id in runtime_ids,
        }
        for engine_id in sorted(declared_ids)
    }
    return {
        "declared_engine_count": len(declared_ids),
        "declared_activity_count": sum(activity_counts.values()),
        "modules_with_engine": len(set().union(*module_ids_by_engine.values())) if module_ids_by_engine else 0,
        "modules_without_engine": modules_without_engine,
        "runtime_registered_engine_ids": sorted(declared_ids & runtime_ids),
        "missing_runtime_registration": sorted(declared_ids - runtime_ids),
        "modules_with_missing_runtime_engine": sorted(
            {
                module_id
                for engine_id, module_ids in module_ids_by_engine.items()
                if engine_id not in runtime_ids
                for module_id in module_ids
            }
        ),
        "runtime_registry_error": runtime_error,
        "by_engine": by_engine,
    }


def _recent_batch(repo_root: Path, base: str, head: str) -> dict[str, Any]:
    lines = [line for line in _git(repo_root, "diff", "--name-status", base, head).splitlines() if line]
    package_ids: set[str] = set()
    package_files: list[str] = []
    for line in lines:
        fields = line.split("\t")
        paths = fields[1:]
        for value in paths:
            normalized = value.replace("\\", "/")
            if normalized.startswith("backend/app/content/lesson_packages/") and normalized.endswith(".json"):
                package_files.append(normalized)
                package_ids.add(Path(normalized).stem)
    return {
        "base": base,
        "head": head,
        "changed_files": len(lines),
        "changed_package_files": len(package_files),
        "changed_package_ids": sorted(package_ids),
    }


def _recovery_inventory(repo_root: Path, current_ids: set[str], staged_ids: set[str]) -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    sources: list[dict[str, Any]] = []
    blockers: list[str] = []
    for source in RECOVERY_SOURCES:
        try:
            rows = _json_rows_from_blob(repo_root, source["commit"], source["path"])
        except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
            blockers.append(f"recovery_source_unavailable:{source['commit']}:{type(exc).__name__}")
            sources.append({**source, "row_count": 0, "unique_ids": 0})
            continue
        ids = [row.get("lesson_id") for row in rows if isinstance(row.get("lesson_id"), str)]
        records.extend(rows)
        sources.append({**source, "row_count": len(rows), "unique_ids": len(set(ids))})
    ids = [row.get("lesson_id") for row in records if isinstance(row.get("lesson_id"), str)]
    unique_ids = set(ids)
    statuses = Counter(
        f"{row.get('trust_status')}|{row.get('publication_status')}"
        for row in records
    )
    return {
        "sources": sources,
        "module_count": len(unique_ids),
        "duplicate_records": len(ids) - len(unique_ids),
        "overlap_with_packages": len(unique_ids & current_ids),
        "overlap_with_staged_intake": len(unique_ids & staged_ids),
        "not_counted_as_complete": len(unique_ids),
        "trust_publication_statuses": dict(sorted(statuses.items())),
        "blockers": sorted(blockers),
        "module_ids": sorted(unique_ids),
    }


def _genuine_complete(item: dict[str, Any]) -> bool:
    """Require the canonical release audit's complete acceptance decision."""
    return item.get("release_eligible") is True


def build_report(
    repo_root: str | Path,
    *,
    target: int = TARGET_REVIEWED_LESSONS,
    head: str | None = None,
    recent_base: str | None = None,
) -> dict[str, Any]:
    root = Path(repo_root).resolve()
    package_dir = root / "backend" / "app" / "content" / "lesson_packages"
    head = head or _git(root, "rev-parse", "HEAD").strip()
    recent_base = recent_base or f"{head}^"
    package_identity = _scan_package_identity(package_dir)
    package_report = audit_versioned_packages(package_dir)
    package_ids = {
        item["module_id"]
        for item in package_report.get("module_inventory", [])
        if item.get("module_id")
    }
    staged = load_kinetic_intake()
    staged_ids = set(staged)
    recovery = _recovery_inventory(root, package_ids, staged_ids)
    recent = _recent_batch(root, recent_base, head)
    engine = _engine_coverage(package_dir)

    genuine_ids = sorted(
        item["module_id"]
        for item in package_report.get("packages", [])
        if item.get("lesson_id") and _genuine_complete(item)
    )
    module_blockers = dict(package_report.get("module_blockers", {}))
    evidence_blockers = {
        key: module_blockers[key]
        for key in sorted(module_blockers)
        if key.endswith("_missing")
        or key.endswith("_invalid")
        or key in {"schema_validation_failed", "duplicate_lesson_id"}
    }
    for module_id in engine["modules_with_missing_runtime_engine"]:
        evidence_blockers["runtime_engine_not_registered"] = evidence_blockers.get(
            "runtime_engine_not_registered", 0
        ) + 1
    return {
        "schema_version": 1,
        "audit": {
            "audited_commit": head,
            "target_reviewed_lessons": target,
            "scope": "versioned lesson packages plus explicitly named draft/recovery evidence; no release promotion",
        },
        "completion": {
            "genuinely_complete_modules": len(genuine_ids),
            "genuinely_complete_module_ids": genuine_ids,
            "remaining_modules_to_target": max(0, target - len(genuine_ids)),
            "content_complete_package_modules": package_report.get("acceptance_counts", {}).get("content_complete", 0),
            "automated_checked_package_modules": package_report.get("automated_checks_clear", 0),
            "human_reviewed_package_modules": package_report.get("human_reviewed", 0),
            "release_eligible_package_modules": package_report.get("release_eligible", 0),
        },
        "versioned_packages": {
            **package_identity,
            "schema_valid": package_report.get("schema_valid", 0),
            "canonical_contract_valid": package_report.get("canonical_contract_valid", 0),
            "automated_checks_clear": package_report.get("automated_checks_clear", 0),
        },
        "staged_intake": {
            "candidate_records": len(staged_ids),
            "unique_ids": len(staged_ids),
            "trust_statuses": dict(sorted(Counter(
                f"{row.get('trust_status')}|{row.get('publication_status')}"
                for row in staged.values()
            ).items())),
            "counts_toward_completion": 0,
        },
        "recovered_existing_modules": recovery,
        "recent_batch": recent,
        "engine_coverage": engine,
        "evidence_blockers": evidence_blockers,
        "package_blocker_counts": package_report.get("module_blockers", {}),
        "package_findings": package_report.get("findings", {}),
        "non_counting_evidence": {
            "staged_intake_records": len(staged_ids),
            "recovered_existing_modules": recovery["module_count"],
            "recent_changed_files": recent["changed_files"],
            "recent_changed_package_files": recent["changed_package_files"],
            "ledger_rows_counted": 0,
            "metadata_rows_counted": 0,
        },
    }


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--target", type=int, default=TARGET_REVIEWED_LESSONS)
    parser.add_argument("--head", help="Git commit to audit; defaults to current HEAD")
    parser.add_argument("--recent-base", help="Base commit for the recent batch; defaults to HEAD^")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(list(argv) if argv is not None else None)
    report = build_report(
        args.root,
        target=args.target,
        head=args.head,
        recent_base=args.recent_base,
    )
    payload = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8", newline="\n")
    print(json.dumps({
        "audited_commit": report["audit"]["audited_commit"],
        "target_reviewed_lessons": report["audit"]["target_reviewed_lessons"],
        "genuinely_complete_modules": report["completion"]["genuinely_complete_modules"],
        "remaining_modules_to_target": report["completion"]["remaining_modules_to_target"],
        "package_files": report["versioned_packages"]["package_files"],
        "recovered_existing_modules": report["recovered_existing_modules"]["module_count"],
        "recent_changed_files": report["recent_batch"]["changed_files"],
        "recent_changed_package_files": report["recent_batch"]["changed_package_files"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
