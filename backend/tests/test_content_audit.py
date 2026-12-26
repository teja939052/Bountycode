"""Focused contracts for the read-only P0-D content report."""
from __future__ import annotations

import importlib.util
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit_p0d_content.py"
SPEC = importlib.util.spec_from_file_location("p0d_content_audit", SCRIPT)
AUDIT = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(AUDIT)


def test_report_reproduces_current_inventory_counts():
    report = AUDIT.build_report(Path(__file__).resolve().parents[1])
    summary = report["summary"]

    assert report["report_schema_version"] == 1
    assert summary["bank_count"] == 17
    assert summary["raw_records"] == 17462
    assert summary["schema_rejected_records"] == 8814
    assert summary["source_marked_unapproved_records"] == 15328
    assert summary["duplicates"]["cross_bank"] == {
        "id_groups": 3699,
        "prompt_groups": 3667,
    }


def test_report_preserves_trust_gate_and_is_read_only():
    report = AUDIT.build_report(Path(__file__).resolve().parents[1])
    gate = report["trust_pipeline"]

    assert gate["states"] == [
        "UNVERIFIED",
        "AUTOMATED_CHECKED",
        "HUMAN_REVIEWED",
        "TRUSTED",
    ]
    assert gate["release_requires"] == ["TRUSTED", "PUBLISHED", "exact_content_hash"]
    assert gate["source_labels_authorize_release"] is False
    assert gate["writes_question_content"] is False


def test_report_keeps_duplicate_dimensions_distinct():
    report = AUDIT.build_report(Path(__file__).resolve().parents[1])
    duplicates = report["summary"]["duplicates"]

    assert set(duplicates) == {"within_bank", "cross_bank", "counting_note"}
    assert duplicates["within_bank"]["prompt_groups"] == 214
    assert duplicates["within_bank"]["prompt_rows"] == 1158
    assert "must not be added together" in duplicates["counting_note"]
