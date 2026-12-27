import json

from scripts.build_curriculum_coverage_ledger import BEAT_IDS, build_ledger


def test_ledger_reports_packages_staged_rows_and_recovery_without_promoting_drafts():
    ledger = build_ledger()
    counts = ledger["summary"]["record_counts"]

    assert counts["versioned_package"] == 548
    assert counts["staged_kinetic"] == 2204
    assert counts["historical_recovery"] > 0
    assert ledger["summary"]["staged_rows_counted_toward_target"] == 0
    assert ledger["summary"]["recovery_rows_counted_toward_target"] == 0
    assert all(
        row["release"]["status"] == "DRAFT_UNPUBLISHED"
        for row in ledger["records"]
        if row["record_type"] in {"staged_kinetic", "historical_recovery"}
    )


def test_every_record_has_the_seven_beats_and_required_evidence_fields():
    required_evidence = {"visual", "engine", "compiler", "assessment", "diagnostic", "repair", "revision"}
    for row in build_ledger()["records"]:
        assert tuple(row["seven_beats"]) == BEAT_IDS
        assert required_evidence <= set(row["evidence"])
        assert row["source"]["sha256"]
        assert row["release"]["human_review"] in {"recorded", "not_recorded"}


def test_ledger_is_deterministic_for_the_same_checkout():
    first = json.dumps(build_ledger(), sort_keys=True, separators=(",", ":"))
    second = json.dumps(build_ledger(), sort_keys=True, separators=(",", ":"))
    assert first == second
