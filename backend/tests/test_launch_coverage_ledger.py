"""Focused contracts for the read-only launch coverage ledger."""
from __future__ import annotations

import json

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
    assert build_ledger(root) == expected
