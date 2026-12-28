"""Build a read-only, fail-closed curriculum coverage ledger.

The ledger joins the canonical lesson-package audit with the existing
curriculum reconciliation inputs.  It is an evidence index, not a promotion
tool: staged Kinetic and historical recovery rows remain drafts, and no field
in this module can create human approval or publication state.

Run from the repository root::

    python backend/scripts/build_curriculum_coverage_ledger.py \
      --output docs/content/production-rollout/CURRICULUM_COVERAGE_LEDGER.json

The output is deterministic for a fixed checkout.  It contains no current
clock time and never writes to the database.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from typing import Any, Iterable


REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = REPO_ROOT / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.content.curriculum.kinetic_intake import DRAFT_FILES, load_kinetic_intake
from app.content.lesson_package import LessonPackage, notebook_beat_coverage
from app.scripts.audit_learning_release import audit_versioned_packages
from scripts.audit_curriculum_reconciliation import (
    RECOVERY_SOURCES,
    _json_rows_from_blob,
)


SCHEMA_VERSION = 1
LEDGER_ID = "bountycode.curriculum_coverage"
CURSOR_VERSION = 1
PACKAGE_DIR = BACKEND_ROOT / "app" / "content" / "lesson_packages"
BEAT_IDS = ("feel", "discover", "predict", "build", "break", "transfer", "return")
PRODUCTION_PHASES = ("authoring", "visualization", "assessment", "intelligence", "revision", "verification")
VISUAL_WIDGETS = {
    "execution_stepper",
    "array_manipulation",
    "table_manipulation",
    "code_sandbox",
    "memory_pointer",
    "sorting_lab",
    "execution_lab",
    "memory_lab",
    "array_lab",
    "data_structure_lab",
    "math_lab",
    "constraint_lab",
    "relational_lab",
    "system_lab",
    "network_lab",
    "git_lab",
    "language_lab",
    "interview_lab",
}


def _git(repo_root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo_root), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def _digest(raw: Any) -> str:
    return hashlib.sha256(
        json.dumps(raw, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _state(state: str, evidence: Iterable[str] = (), *, note: str | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {
        "state": state,
        "evidence": sorted(set(str(item) for item in evidence)),
    }
    if note:
        result["note"] = note
    return result


def _empty_beats(reason: str) -> dict[str, dict[str, Any]]:
    return {beat: _state("missing", note=reason) for beat in BEAT_IDS}


def _package_beats(raw: dict[str, Any]) -> dict[str, dict[str, Any]]:
    try:
        package = LessonPackage.model_validate(raw)
    except Exception as exc:
        return _empty_beats(f"canonical_package_invalid:{type(exc).__name__}")

    result = {}
    for beat in notebook_beat_coverage(package.activities):
        result[beat["id"]] = _state(
            "covered" if beat["covered"] else "missing",
            [f"activity:{activity_id}" for activity_id in beat["activity_ids"]],
            note=(
                "canonical instructional intent; not completion or human review"
                if beat["covered"]
                else "no activity with the canonical instructional intent"
            ),
        )
    return result


def _draft_beats(raw: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Map only explicit draft structures; never treat them as package beats."""
    result = _empty_beats("draft_has_no_canonical_notebook_activity_contract")
    explanation = raw.get("concept_explanation")
    if isinstance(explanation, dict) and explanation.get("text"):
        result["discover"] = _state(
            "draft_declared",
            ["concept_explanation.text"],
            note="draft structure only; not canonical package evidence",
        )
    transfer = raw.get("transfer_task")
    if isinstance(transfer, dict) and transfer.get("problem"):
        result["transfer"] = _state(
            "draft_declared",
            ["transfer_task.problem"],
            note="draft structure only; transfer is not independently demonstrated",
        )
    return result


def _acceptance_state(item: dict[str, Any], field: str) -> dict[str, Any]:
    raw = item.get("acceptance", {}).get(field)
    if isinstance(raw, dict):
        return {
            "state": raw.get("state", "blocked"),
            "evidence": sorted(str(value) for value in raw.get("evidence", [])),
            "blocker_ids": sorted(str(value) for value in raw.get("blocker_ids", [])),
        }
    return _state("missing", note=f"canonical_audit_field_missing:{field}")


def _package_evidence(raw: dict[str, Any], item: dict[str, Any], runtime_ids: set[str]) -> dict[str, Any]:
    activities = raw.get("activities", []) if isinstance(raw, dict) else []
    visual = [
        f"activity:{activity.get('id')}:widget:{activity.get('widget_id')}"
        for activity in activities
        if isinstance(activity, dict) and activity.get("widget_id") in VISUAL_WIDGETS
    ]
    engines = [
        f"activity:{activity.get('id')}:engine:{activity.get('simulation_engine_id')}"
        for activity in activities
        if isinstance(activity, dict) and activity.get("simulation_engine_id")
    ]
    engine_ids = sorted({activity.get("simulation_engine_id") for activity in activities if isinstance(activity, dict) and activity.get("simulation_engine_id")})
    engine_missing = [engine_id for engine_id in engine_ids if engine_id not in runtime_ids]
    return {
        "visual": _state(
            "declared" if visual else "missing",
            visual,
            note="widget declaration; not a browser screenshot or runtime trace",
        ),
        "engine": _state(
            "registered" if engines and not engine_missing else ("declared_unregistered" if engines else "missing"),
            engines,
            note=(
                f"missing runtime registration: {','.join(engine_missing)}"
                if engine_missing
                else "canonical simulation engine declaration; not a run result"
            ),
        ),
        "compiler": _acceptance_state(item, "compiler"),
        "assessment": _acceptance_state(item, "assessment"),
        "diagnostic": _acceptance_state(item, "diagnostic"),
        "repair": _acceptance_state(item, "repair"),
        "revision": _state(
            "missing",
            note="no explicit revision or scheduled retrieval evidence in package contract",
        ),
    }


def _package_record(raw: dict[str, Any], item: dict[str, Any], runtime_ids: set[str]) -> dict[str, Any]:
    module_id = str(item.get("lesson_id") or raw.get("lesson_id") or "")
    approval = item.get("acceptance", {}).get("human_review", {})
    human_review = "recorded" if approval.get("state") == "complete" else "not_recorded"
    return {
        "record_type": "versioned_package",
        "module_id": module_id,
        "source": {
            "path": f"backend/app/content/lesson_packages/{item.get('package_file', module_id + '.json')}",
            "sha256": item.get("source_sha256") or _digest(raw),
            "source_provenance": raw.get("source_provenance"),
            "provenance_state": "declared" if raw.get("source_provenance") else "missing",
        },
        "seven_beats": _package_beats(raw),
        "evidence": _package_evidence(raw, item, runtime_ids),
        "release": {
            "status": "RELEASE_ELIGIBLE" if item.get("release_eligible") is True else "BLOCKED",
            "human_review": human_review,
            "trust_status": raw.get("trust_status"),
            "publication_status": raw.get("publication_status"),
            "blockers": sorted(set(item.get("blocker_ids", item.get("blockers", [])))),
        },
    }


def _draft_evidence(raw: dict[str, Any]) -> dict[str, Any]:
    practice = raw.get("interactive_practice")
    assessment = raw.get("assessment")
    example = raw.get("worked_example")
    design = raw.get("activity_design")
    visual_state = "specified_only" if isinstance(design, dict) and design.get("status") == "SPEC_ONLY" else "missing"
    visual_evidence = ["activity_design:SPEC_ONLY"] if visual_state == "specified_only" else []
    compiler_evidence = []
    if isinstance(example, dict) and example.get("code") and example.get("compile_standard"):
        compiler_evidence.append("worked_example.code+compile_standard")
    assessment_evidence = [f"assessment_items:{len(assessment)}"] if isinstance(assessment, list) and assessment else []
    return {
        "visual": _state(visual_state, visual_evidence, note="draft declaration; not a rendered visual proof"),
        "engine": _state("missing", note="no canonical simulation engine declaration in draft schema"),
        "compiler": _state("draft_declared" if compiler_evidence else "missing", compiler_evidence, note="draft compile contract; execution evidence is not claimed"),
        "assessment": _state("draft_declared" if assessment_evidence else "missing", assessment_evidence, note="draft assessment; trust remains UNVERIFIED"),
        "diagnostic": _state("missing", note="no hash-bound diagnostic runtime evidence"),
        "repair": _state("missing", note="no hash-bound repair runtime evidence"),
        "revision": _state("tagged_only" if raw.get("srs_concept_tag") else "missing", ["srs_concept_tag"] if raw.get("srs_concept_tag") else (), note="tag is not a scheduled retrieval record"),
    }


def _production_state(state: str, evidence: Iterable[str] = (), *, note: str | None = None) -> dict[str, Any]:
    """Return a phase state without upgrading weaker evidence.

    The production ledger is intentionally stricter than the source audit. A
    declared widget, a tagged SRS concept, or a draft assessment is useful
    routing information, but none of those claims is silently converted into
    a completed production phase.
    """
    return _state(state, evidence, note=note)


def _production_phases(record: dict[str, Any]) -> dict[str, dict[str, Any]]:
    beats = record.get("seven_beats", {})
    evidence = record.get("evidence", {})
    release = record.get("release", {})

    authoring_complete = bool(beats) and all(
        beats.get(beat, {}).get("state") == "covered" for beat in BEAT_IDS
    )
    engine_state = evidence.get("engine", {}).get("state", "missing")
    visual_state = evidence.get("visual", {}).get("state", "missing")
    assessment_state = evidence.get("assessment", {}).get("state", "missing")
    diagnostic_state = evidence.get("diagnostic", {}).get("state", "missing")
    repair_state = evidence.get("repair", {}).get("state", "missing")
    revision_state = evidence.get("revision", {}).get("state", "missing")
    release_eligible = release.get("status") == "RELEASE_ELIGIBLE"

    return {
        "authoring": _production_state(
            "complete" if authoring_complete else "incomplete",
            [f"beat:{beat}" for beat in BEAT_IDS if beats.get(beat, {}).get("state") == "covered"],
            note="all seven canonical beats are covered" if authoring_complete else "one or more canonical beats are missing or draft-only",
        ),
        "visualization": _production_state(
            "complete" if engine_state == "complete" and visual_state == "complete" else "incomplete",
            [*evidence.get("visual", {}).get("evidence", []), *evidence.get("engine", {}).get("evidence", [])],
            note="explicit visual and engine completion evidence is present"
            if engine_state == "complete" and visual_state == "complete"
            else "widget and engine declarations are not runtime/browser completion evidence",
        ),
        "assessment": _production_state(
            "complete" if assessment_state == "complete" else assessment_state,
            evidence.get("assessment", {}).get("evidence", []),
            note=evidence.get("assessment", {}).get("note"),
        ),
        "intelligence": _production_state(
            "complete" if diagnostic_state == "complete" and repair_state == "complete" else "incomplete",
            [*evidence.get("diagnostic", {}).get("evidence", []), *evidence.get("repair", {}).get("evidence", [])],
            note="diagnostic and repair evidence are both complete"
            if diagnostic_state == "complete" and repair_state == "complete"
            else "diagnostic and repair evidence are not both complete",
        ),
        "revision": _production_state(
            "complete" if revision_state == "complete" else revision_state,
            evidence.get("revision", {}).get("evidence", []),
            note=evidence.get("revision", {}).get("note"),
        ),
        "verification": _production_state(
            "complete" if release_eligible else "blocked",
            release.get("blockers", []),
            note="release audit marked this package eligible"
            if release_eligible
            else "release eligibility and human review are not established",
        ),
    }


def _attach_production_record(record: dict[str, Any]) -> dict[str, Any]:
    phases = _production_phases(record)
    next_phase = next((phase for phase in PRODUCTION_PHASES if phases[phase]["state"] != "complete"), None)
    record["production"] = {
        "phases": phases,
        "complete": next_phase is None,
        "status": "complete" if next_phase is None else "incomplete",
        "next_phase": next_phase,
        "evidence_rule": "Only explicit audit evidence can advance a phase; draft declarations remain non-complete.",
    }
    return record


def _record_sort_key(record: dict[str, Any]) -> tuple[str, str, str, int]:
    source = record.get("source", {})
    source_index = source.get("source_index", -1)
    return (
        str(record.get("record_type", "")),
        str(record.get("module_id", "")),
        str(source.get("path", "")),
        int(source_index) if source_index is not None else -1,
    )


def _record_cursor(record: dict[str, Any]) -> str:
    """Encode the complete deterministic record key, not just a module ID."""
    record_type, module_id, source_path, source_index = _record_sort_key(record)
    return json.dumps(
        {
            "cursor_version": CURSOR_VERSION,
            "record_type": record_type,
            "module_id": module_id,
            "source_path": source_path,
            "source_index": source_index,
        },
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _resume_filter(records: list[dict[str, Any]], resume_after: str | None) -> list[dict[str, Any]]:
    if not resume_after:
        return records

    try:
        cursor = json.loads(resume_after)
    except json.JSONDecodeError:
        # Accept a module ID from an older invocation, but emit only full
        # cursors going forward.  The compatibility path is deliberately
        # documented as weaker because module IDs are not record identities.
        return [record for record in records if str(record.get("module_id", "")) > resume_after]

    if not isinstance(cursor, dict) or cursor.get("cursor_version") != CURSOR_VERSION:
        raise ValueError("resume_after must be a cursor emitted by this ledger schema")
    required = {"record_type", "module_id", "source_path", "source_index"}
    if not required <= set(cursor):
        raise ValueError("resume_after cursor is missing its deterministic record key")

    cursor_key = (
        str(cursor["record_type"]),
        str(cursor["module_id"]),
        str(cursor["source_path"]),
        int(cursor["source_index"]),
    )
    return [record for record in records if _record_sort_key(record) > cursor_key]


def _draft_record(raw: dict[str, Any], source_path: str, *, record_type: str, source_commit: str | None = None, source_index: int | None = None) -> dict[str, Any]:
    module_id = str(raw.get("lesson_id") or raw.get("slug") or "")
    source: dict[str, Any] = {
        "path": source_path,
        "sha256": _digest(raw),
        "source_provenance": raw.get("source_provenance"),
        "provenance_state": "declared" if raw.get("source_provenance") else "missing",
    }
    if source_commit:
        source["commit"] = source_commit
    if source_index is not None:
        source["source_index"] = source_index
    return {
        "record_type": record_type,
        "module_id": module_id,
        "source": source,
        "seven_beats": _draft_beats(raw),
        "evidence": _draft_evidence(raw),
        "release": {
            "status": "DRAFT_UNPUBLISHED",
            "human_review": "not_recorded",
            "trust_status": raw.get("trust_status"),
            "publication_status": raw.get("publication_status"),
            "blockers": ["draft_source_not_counted", "human_review_evidence_missing"],
        },
    }


def _draft_rows_by_file() -> list[tuple[str, dict[str, Any]]]:
    rows: list[tuple[str, dict[str, Any]]] = []
    for path in DRAFT_FILES:
        batch = json.loads(path.read_text(encoding="utf-8"))
        for row in batch:
            rows.append((path.relative_to(REPO_ROOT).as_posix(), row))
    return rows


def build_ledger(
    repo_root: str | Path = REPO_ROOT,
    *,
    resume_after: str | None = None,
    limit: int | None = None,
) -> dict[str, Any]:
    root = Path(repo_root).resolve()
    package_dir = root / "backend" / "app" / "content" / "lesson_packages"
    # load_kinetic_intake is intentionally called even though the file mapping
    # below reads the same rows: it reuses the canonical identity/trust gate.
    staged = load_kinetic_intake()
    staged_ids = set(staged)
    package_audit = audit_versioned_packages(package_dir)
    package_raw = {
        path.stem: json.loads(path.read_text(encoding="utf-8"))
        for path in sorted(package_dir.glob("*.json"))
    }
    try:
        from app.services.lesson_runtime import SIMULATION_ENGINES

        runtime_ids = set(SIMULATION_ENGINES)
    except Exception:
        runtime_ids = set()

    records = [
        _package_record(package_raw.get(item.get("lesson_id"), {}), item, runtime_ids)
        for item in package_audit.get("packages", [])
    ]

    for path, raw in _draft_rows_by_file():
        # The canonical loader guarantees this identity is a registered,
        # unique, UNVERIFIED/UNPUBLISHED row before it enters the ledger.
        if raw.get("lesson_id") in staged_ids:
            records.append(_draft_record(raw, path, record_type="staged_kinetic"))

    for recovery_source in RECOVERY_SOURCES:
        try:
            rows = _json_rows_from_blob(root, recovery_source["commit"], recovery_source["path"])
        except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
            records.append({
                "record_type": "recovery_source_error",
                "module_id": "",
                "source": {**recovery_source, "path": recovery_source["path"]},
                "seven_beats": _empty_beats("recovery_source_unavailable"),
                "evidence": {},
                "release": {"status": "DRAFT_UNPUBLISHED", "human_review": "not_recorded", "blockers": [f"recovery_source_unavailable:{type(exc).__name__}"]},
            })
            continue
        for index, raw in enumerate(rows):
            records.append(_draft_record(
                raw,
                recovery_source["path"],
                record_type="historical_recovery",
                source_commit=recovery_source["commit"],
                source_index=index,
            ))

    records.sort(key=_record_sort_key)
    records = [_attach_production_record(record) for record in records]
    full_record_count = len(records)
    records = _resume_filter(records, resume_after)
    available_record_count = len(records)
    if limit is not None:
        if limit < 1:
            raise ValueError("limit must be positive when provided")
        records = records[:limit]
    next_after_cursor = _record_cursor(records[-1]) if records else resume_after
    beat_counts = {
        record_type: {
            beat: dict(Counter(row["seven_beats"][beat]["state"] for row in records if row["record_type"] == record_type))
            for beat in BEAT_IDS
        }
        for record_type in ("versioned_package", "staged_kinetic", "historical_recovery")
    }
    evidence_counts = {
        field: dict(Counter(
            row.get("evidence", {}).get(field, {}).get("state", "missing")
            for row in records
            if row.get("record_type") in {"versioned_package", "staged_kinetic", "historical_recovery"}
        ))
        for field in ("visual", "engine", "compiler", "assessment", "diagnostic", "repair", "revision")
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "ledger_id": LEDGER_ID,
        "purpose": "Read-only evidence ledger for lesson packages, staged Kinetic drafts and historical recovery sources.",
        "current_commit": _git(root, "rev-parse", "HEAD"),
        "production_cursor": {
            "resume_after": resume_after,
            "limit": limit,
            "full_record_count": full_record_count,
            "available_record_count": available_record_count,
            "returned_record_count": len(records),
            "next_resume_after": next_after_cursor,
            "next_resume_module_id": records[-1]["module_id"] if records else None,
            "has_more": available_record_count > len(records),
            "cursor_version": CURSOR_VERSION,
            "cursor_format": "JSON object containing the complete record sort key",
            "ordering": "record_type,module_id,source.path,source.source_index",
        },
        "rules": {
            "seven_beats": "Versioned packages use lesson_package.notebook_beat_coverage and canonical intents. Draft rows use only explicitly named source structures and are not treated as canonical package coverage.",
            "evidence": "Acceptance states come from audit_learning_release. Draft declarations are labeled draft_declared/specified_only/tagged_only and never become runtime evidence.",
            "release": "Only the canonical package audit can report RELEASE_ELIGIBLE. Staged and historical recovery records are always DRAFT_UNPUBLISHED in this ledger.",
            "human_review": "No metadata field is treated as human review; only hash-bound approval evidence in the canonical audit can be recorded.",
            "counting": "Staged and recovery rows are reported for reconciliation but never counted toward the reviewed target.",
        },
        "summary": {
            "record_counts": dict(Counter(row["record_type"] for row in records)),
            "release_status_counts": dict(Counter(row["release"]["status"] for row in records)),
            "human_review_counts": dict(Counter(row["release"]["human_review"] for row in records)),
            "target_reviewed_lessons": 2_000,
            "release_eligible_packages": sum(row["release"]["status"] == "RELEASE_ELIGIBLE" for row in records),
            "staged_rows_counted_toward_target": 0,
            "recovery_rows_counted_toward_target": 0,
            "seven_beat_states_by_source": beat_counts,
            "evidence_states": evidence_counts,
            "canonical_package_audit": {
                key: package_audit.get(key)
                for key in ("package_files", "unique_lesson_ids", "schema_valid", "canonical_contract_valid", "automated_checks_clear", "human_reviewed", "release_eligible", "acceptance_counts", "module_blockers")
            },
        },
        "records": records,
    }


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "docs" / "content" / "production-rollout" / "CURRICULUM_COVERAGE_LEDGER.json",
    )
    parser.add_argument(
        "--resume-after",
        help="Return records after an emitted deterministic cursor (legacy module IDs are accepted for compatibility).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="Return at most this many records after --resume-after.",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)
    ledger = build_ledger(args.root, resume_after=args.resume_after, limit=args.limit)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(ledger, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "ledger_id": ledger["ledger_id"],
        "current_commit": ledger["current_commit"],
        "record_counts": ledger["summary"]["record_counts"],
        "release_status_counts": ledger["summary"]["release_status_counts"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
