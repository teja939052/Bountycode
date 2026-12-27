"""Focused contracts for the read-only launch coverage ledger."""
from __future__ import annotations

import json

import scripts.build_launch_coverage_ledger as ledger_builder
from scripts.build_launch_coverage_ledger import build_ledger


def _write(root, relative, payload):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def _source(ledger, source_id):
    return next(item for item in ledger["sources"] if item["id"] == source_id)


def test_ledger_keeps_source_counts_and_does_not_infer_approval(tmp_path):
    _write(
        tmp_path,
        "docs/content/production-rollout/EXECUTION_TRACKER.json",
        {
            "inventory": {"production_gate_open": 0},
            "status_totals": {"approved": 0, "release_eligible": 0},
            "blockers": [{"id": "release-approval", "status": "blocking-publication"}],
        },
    )

    ledger = build_ledger(tmp_path)
    source = _source(ledger, "lesson_release_tracker")

    assert source["evidence_status"] == "BLOCKED_BY_REPORTED_EVIDENCE"
    assert source["facts"]["inventory"]["production_gate_open"] == 0
    assert source["facts"]["status_totals"]["approved"] == 0
    assert source["approval"] == {"status": "NOT_RECORDED", "value": None}
    assert ledger["coverage"][0]["approval_status"] == "NOT_RECORDED"


def test_missing_audit_is_not_reported_as_zero_or_approved(tmp_path):
    ledger = build_ledger(tmp_path)
    source = _source(ledger, "question_inventory_baseline")

    assert source["presence"] == "MISSING"
    assert source["evidence_status"] == "NOT_EVIDENCED"
    assert source["facts"] == {}
    assert source["approval"] == {"status": "NOT_RECORDED", "value": None}


def test_checked_in_ledger_is_reproducible():
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    expected = json.loads((root / "docs" / "LAUNCH_COVERAGE_LEDGER.json").read_text(encoding="utf-8"))
    actual = build_ledger(root)
    # The generated document records the source checkout HEAD. The commit that
    # stores the document necessarily has a different SHA, so compare the
    # evidence payload while allowing only that provenance field to advance.
    actual["current_commit"] = expected["current_commit"]
    actual["generated_at"] = expected["generated_at"]
    actual["current_audit"]["current_commit"] = expected["current_audit"]["current_commit"]
    actual["current_audit"]["generated_at"] = expected["current_audit"]["generated_at"]
    assert actual == expected


def test_current_audit_counts_acceptance_fields_and_lesson_blockers(monkeypatch, tmp_path):
    monkeypatch.setattr(
        ledger_builder,
        "_git_context",
        lambda root: {
            "current_commit": "632a01d3b585bea6ecf0c130934698d7cd150ece",
            "generated_at": "2026-12-26T00:00:00+00:00",
        },
    )
    monkeypatch.setattr(
        ledger_builder,
        "_build_current_lesson_audit",
        lambda root: {
            "scope": "fixture audit",
            "lessons": [
                {
                    "lesson_id": "lesson-a",
                    "production_gate_open": False,
                    "automated_checks_clear": False,
                    "release_candidate": False,
                    "blockers": ["production_gate_closed", "independent_review_not_recorded"],
                },
                {
                    "lesson_id": "lesson-b",
                    "production_gate_open": True,
                    "automated_checks_clear": True,
                    "release_candidate": False,
                    "blockers": [],
                },
            ],
            "versioned_lesson_packages": {
                "package_files": 2,
                "schema_valid": 1,
                "canonical_contract_valid": 1,
                "automated_checks_clear": 1,
                "human_reviewed": 0,
                "release_eligible": 0,
            },
            "blockers": {"production_gate_closed": 1},
            "findings": {},
        },
    )

    ledger = build_ledger(tmp_path)
    audit = ledger["current_audit"]

    assert ledger["current_commit"].startswith("632a01d3")
    assert ledger["generated_at"] == "2026-12-26T00:00:00+00:00"
    assert audit["module_counts_by_acceptance_field"] == {
        "audited_lessons": {
            "total": 2,
            "production_gate_open": 1,
            "automated_checks_clear": 1,
            "release_candidate": 0,
        },
        "versioned_lesson_packages": {
            "total": 2,
            "schema_valid": 1,
            "canonical_contract_valid": 1,
            "automated_checks_clear": 1,
            "human_reviewed": 0,
            "release_eligible": 0,
        },
    }
    assert audit["blockers_by_lesson_id"] == {
        "lesson-a": ["production_gate_closed", "independent_review_not_recorded"]
    }
    assert audit["approval"] == {"status": "NOT_RECORDED", "value": None}
