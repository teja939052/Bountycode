"""Tests for the resumable, fail-closed curriculum production cursor."""

from __future__ import annotations

import json

from scripts.build_curriculum_coverage_ledger import PRODUCTION_PHASES, build_ledger


def test_every_record_has_explicit_production_phases_without_promotion():
    ledger = build_ledger()

    assert tuple(ledger["records"][0]["production"]["phases"]) == PRODUCTION_PHASES
    assert all(
        set(record["production"]["phases"]) == set(PRODUCTION_PHASES)
        for record in ledger["records"]
    )
    assert all(
        record["production"]["complete"] is False
        for record in ledger["records"]
        if record["record_type"] != "versioned_package"
    )
    assert all(
        record["release"]["status"] == "DRAFT_UNPUBLISHED"
        for record in ledger["records"]
        if record["record_type"] in {"staged_kinetic", "historical_recovery"}
    )
    assert all(
        record["production"]["status"] == "incomplete"
        and record["release"]["human_review"] == "not_recorded"
        and not record["production"]["complete"]
        for record in ledger["records"]
        if record["record_type"] in {"staged_kinetic", "historical_recovery"}
    )


def test_cursor_can_resume_after_a_module_and_bound_a_batch():
    first = build_ledger(limit=4)
    cursor = first["production_cursor"]["next_resume_after"]
    resumed = build_ledger(resume_after=cursor, limit=4)
    cursor_key = json.loads(cursor)

    assert first["production_cursor"]["returned_record_count"] == 4
    assert resumed["production_cursor"]["returned_record_count"] == 4
    assert cursor_key["module_id"] == first["records"][-1]["module_id"]
    assert cursor_key["record_type"] == first["records"][-1]["record_type"]
    assert resumed["records"][0]["module_id"] != first["records"][0]["module_id"]
    assert resumed["production_cursor"]["resume_after"] == cursor
    assert resumed["production_cursor"]["full_record_count"] == first["production_cursor"]["full_record_count"]
    assert resumed["production_cursor"]["available_record_count"] == first["production_cursor"]["full_record_count"] - 4
    assert resumed["production_cursor"]["has_more"] is True


def test_cursor_is_deterministic_and_draft_phases_remain_blocked():
    first = build_ledger(limit=3)
    second = build_ledger(limit=3)

    assert first["production_cursor"] == second["production_cursor"]
    assert [row["module_id"] for row in first["records"]] == [row["module_id"] for row in second["records"]]
    assert first["production_cursor"]["next_resume_after"]
    assert all(
        row["production"]["phases"]["verification"]["state"] == "blocked"
        for row in first["records"]
        if row["record_type"] != "versioned_package"
    )
