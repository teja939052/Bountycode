"""Build the machine-readable launch evidence ledger from checked-in audits.

This is an evidence index, not a release decision.  Audit files have different
scopes and dates, so their counts remain under their source IDs and are never
added together.  Approval is copied only when an audit contains an explicit
approval field; status totals such as ``approved: 0`` do not become an approval
record.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[2]
LEDGER_SCHEMA_VERSION = 2


SOURCE_SPECS = (
    {
        "id": "lesson_release_tracker",
        "area": "journey_and_lesson_release",
        "path": "docs/content/production-rollout/EXECUTION_TRACKER.json",
        "fields": ("program", "tracker_version", "started_at", "starting_commit",
                    "current_commit", "current_branch", "batch", "inventory",
                    "status_totals", "audit", "blockers"),
        "scope": "The checked-in Batch 000 lesson production audit and execution tracker.",
    },
    {
        "id": "question_inventory_baseline",
        "area": "practice_question_inventory",
        "path": "backend/app/data/quality_reports/inventory_baseline.json",
        "fields": ("generated_at", "total_loaded", "unique_ids", "duplicate_id_records",
                    "trust_breakdown", "type_breakdown", "servable_count", "servable_rate",
                    "servable_by_trust", "servable_by_type", "duplicate_clusters",
                    "skill_mapped", "skill_unmapped"),
        "scope": "The checked-in question inventory baseline and its trust/servable breakdown.",
    },
    {
        "id": "question_independent_verification",
        "area": "practice_question_independent_verification",
        "path": "backend/app/data/independent_verification_report.json",
        "fields": ("total", "levels", "oracle_passed", "oracle_failed", "edge_passed",
                    "edge_failed", "duplicates"),
        "scope": "The checked-in independent-verification report; quarantined rows remain quarantined.",
    },
    {
        "id": "question_ground_truth",
        "area": "practice_question_ground_truth",
        "path": "backend/app/data/ground_truth_report.json",
        "fields": ("oracle_entries", "servable_coding_scanned", "states",
                    "mismatches_served", "rule"),
        "scope": "The checked-in ground-truth coverage report, including its explicit gap rule.",
    },
    {
        "id": "question_reconciliation",
        "area": "practice_question_reconciliation",
        "path": "backend/app/data/reconciliation_report.json",
        "fields": ("total", "total_executable", "total_servable", "by_type",
                    "sql_servable_no_tc", "trust_status_breakdown"),
        "scope": "The checked-in question reconciliation report; its totals are not merged with other audits.",
    },
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _approval_record(report: dict[str, Any]) -> dict[str, Any]:
    """Return only an approval explicitly represented by the source report."""
    for field in ("release_approval", "approval", "approval_status"):
        if field in report:
            return {
                "status": "EXPLICITLY_RECORDED",
                "source_field": field,
                "value": deepcopy(report[field]),
            }
    return {"status": "NOT_RECORDED", "value": None}


def _evidence_status(report: dict[str, Any]) -> str:
    blockers = report.get("blockers")
    if isinstance(blockers, list):
        if any(
            isinstance(blocker, dict)
            and blocker.get("status") in {"blocking-publication", "blocking-execution-validation"}
            for blocker in blockers
        ):
            return "BLOCKED_BY_REPORTED_EVIDENCE"
    return "REPORTED"


def _git_context(repo_root: Path) -> dict[str, str | None]:
    """Return stable provenance for the checkout used to build the ledger."""
    try:
        commit = subprocess.run(
            ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        generated_at = subprocess.run(
            ["git", "-C", str(repo_root), "show", "-s", "--format=%cI", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return {"current_commit": None, "generated_at": None}
    return {
        "current_commit": commit or None,
        "generated_at": generated_at or None,
    }


def _build_current_lesson_audit(repo_root: Path) -> dict[str, Any] | None:
    """Run the canonical read-only lesson audit for this checkout when present."""
    backend = repo_root / "backend"
    audit_module = backend / "app" / "scripts" / "audit_learning_release.py"
    if not audit_module.is_file():
        return None

    backend_text = str(backend)
    added_to_path = backend_text not in sys.path
    if added_to_path:
        sys.path.insert(0, backend_text)
    try:
        from app.scripts.audit_learning_release import build_report

        return build_report()
    finally:
        if added_to_path:
            sys.path.remove(backend_text)


def _count_true(rows: list[dict[str, Any]], field: str) -> int:
    return sum(bool(row.get(field)) for row in rows)


def _current_audit_entry(repo_root: Path, git_context: dict[str, str | None]) -> dict[str, Any]:
    """Build a current, fail-closed summary from the canonical lesson audit."""
    report = _build_current_lesson_audit(repo_root)
    entry: dict[str, Any] = {
        "source": "backend/app/scripts/audit_learning_release.py",
        "status": "NOT_AVAILABLE",
        "current_commit": git_context["current_commit"],
        "generated_at": git_context["generated_at"],
        "approval": {"status": "NOT_RECORDED", "value": None},
        "module_counts_by_acceptance_field": {},
        "blockers_by_lesson_id": {},
    }
    if report is None:
        return entry

    lessons = [row for row in report.get("lessons", []) if isinstance(row, dict)]
    package_report = report.get("versioned_lesson_packages") or {}
    entry["status"] = "REPORTED"
    entry["scope"] = report.get("scope")
    entry["module_counts_by_acceptance_field"] = {
        "audited_lessons": {
            "total": len(lessons),
            "production_gate_open": _count_true(lessons, "production_gate_open"),
            "automated_checks_clear": _count_true(lessons, "automated_checks_clear"),
            "release_candidate": _count_true(lessons, "release_candidate"),
        },
        "versioned_lesson_packages": {
            "total": package_report.get("package_files", 0),
            "schema_valid": package_report.get("schema_valid", 0),
            "canonical_contract_valid": package_report.get("canonical_contract_valid", 0),
            "automated_checks_clear": package_report.get("automated_checks_clear", 0),
            "human_reviewed": package_report.get("human_reviewed", 0),
            "release_eligible": package_report.get("release_eligible", 0),
        },
    }
    entry["blocker_counts"] = deepcopy(report.get("blockers", {}))
    entry["finding_counts"] = deepcopy(report.get("findings", {}))
    entry["blockers_by_lesson_id"] = {
        str(row["lesson_id"]): list(row.get("blockers", []))
        for row in lessons
        if row.get("lesson_id") and row.get("blockers")
    }
    return entry


def _source_entry(repo_root: Path, spec: dict[str, Any]) -> dict[str, Any]:
    relative_path = Path(spec["path"])
    path = repo_root / relative_path
    entry: dict[str, Any] = {
        "id": spec["id"],
        "area": spec["area"],
        "path": relative_path.as_posix(),
        "scope": spec["scope"],
        "approval": {"status": "NOT_RECORDED", "value": None},
        "evidence_status": "NOT_EVIDENCED",
        "facts": {},
    }
    if not path.is_file():
        entry["presence"] = "MISSING"
        return entry

    entry["presence"] = "PRESENT"
    entry["sha256"] = _sha256(path)
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        entry["presence"] = "UNREADABLE"
        entry["error"] = type(exc).__name__
        entry["evidence_status"] = "UNREADABLE"
        return entry
    if not isinstance(report, dict):
        entry["presence"] = "UNREADABLE"
        entry["error"] = "JSON_OBJECT_REQUIRED"
        entry["evidence_status"] = "UNREADABLE"
        return entry

    entry["evidence_status"] = _evidence_status(report)
    entry["approval"] = _approval_record(report)
    entry["facts"] = {
        field: deepcopy(report[field])
        for field in spec["fields"]
        if field in report
    }
    entry["facts_are_verbatim"] = True
    return entry


def build_ledger(repo_root: str | Path = REPO_ROOT) -> dict[str, Any]:
    """Return a deterministic ledger from checked-in reports and this HEAD."""
    root = Path(repo_root).resolve()
    git_context = _git_context(root)
    sources = [_source_entry(root, spec) for spec in SOURCE_SPECS]
    return {
        "schema_version": LEDGER_SCHEMA_VERSION,
        "ledger_id": "bountycode.launch_coverage",
        "purpose": "Index existing launch-relevant audit evidence without making a release decision.",
        "current_commit": git_context["current_commit"],
        "generated_at": git_context["generated_at"],
        "current_audit": _current_audit_entry(root, git_context),
        "source_policy": {
            "counts": "Facts are copied verbatim per source and are never summed across sources.",
            "approvals": "Only an explicit approval field is copied; missing approval remains NOT_RECORDED.",
            "release_claim": "This ledger does not authorize publication, deployment, or promotion.",
            "current_audit": "The lesson audit is regenerated from the checkout at current_commit; no historical tracker counts are used as current evidence.",
        },
        "coverage": [
            {
                "area": source["area"],
                "evidence_source_id": source["id"],
                "evidence_status": source["evidence_status"],
                "approval_status": source["approval"]["status"],
            }
            for source in sources
        ],
        "sources": sources,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "docs" / "LAUNCH_COVERAGE_LEDGER.json",
    )
    args = parser.parse_args()
    ledger = build_ledger(args.root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(ledger, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps({
        "ledger_id": ledger["ledger_id"],
        "sources": len(ledger["sources"]),
        "present_sources": sum(source["presence"] == "PRESENT" for source in ledger["sources"]),
        "approval_statuses": sorted({source["approval"]["status"] for source in ledger["sources"]}),
    }, sort_keys=True))


if __name__ == "__main__":
    main()
