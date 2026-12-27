"""Focused reconciliation tests: counts are source-bound and fail closed."""
from pathlib import Path

from scripts.audit_curriculum_reconciliation import (
    _scan_package_identity,
    build_report,
)


ROOT = Path(__file__).resolve().parents[2]
CHECKPOINT = "c7646b9298b3dee47daffade1f12d205addcdf65"


def test_checkpoint_reconciliation_keeps_draft_and_batch_counts_out_of_completion():
    report = build_report(ROOT, head=CHECKPOINT, recent_base=f"{CHECKPOINT}^")

    assert report["audit"]["target_reviewed_lessons"] == 2_000
    assert report["versioned_packages"]["package_files"] == 548
    assert report["versioned_packages"]["unique_lesson_ids"] == 548
    assert report["versioned_packages"]["duplicate_ids"] == []
    assert report["versioned_packages"]["missing_ids"] == []
    assert report["completion"]["content_complete_package_modules"] == 502
    assert report["completion"]["genuinely_complete_modules"] == 0
    assert report["completion"]["remaining_modules_to_target"] == 2_000
    assert report["staged_intake"]["candidate_records"] == 2_204
    assert report["staged_intake"]["counts_toward_completion"] == 0
    assert report["recovered_existing_modules"]["module_count"] == 44
    assert report["recovered_existing_modules"]["not_counted_as_complete"] == 44
    assert report["recent_batch"]["changed_files"] == 200
    assert report["recent_batch"]["changed_package_files"] == 179
    assert report["non_counting_evidence"]["ledger_rows_counted"] == 0
    assert report["non_counting_evidence"]["metadata_rows_counted"] == 0


def test_package_identity_audit_flags_missing_and_duplicate_ids(tmp_path):
    (tmp_path / "one.json").write_text('{"lesson_id":"same"}', encoding="utf-8")
    (tmp_path / "two.json").write_text('{"lesson_id":"same"}', encoding="utf-8")
    (tmp_path / "three.json").write_text('{"title":"no id"}', encoding="utf-8")

    result = _scan_package_identity(tmp_path)

    assert result["package_files"] == 3
    assert result["unique_lesson_ids"] == 1
    assert result["duplicate_ids"] == ["same"]
    assert result["duplicate_records"] == 1
    assert result["missing_ids"] == ["three.json"]
    assert {row["file"] for row in result["filename_id_mismatches"]} == {
        "one.json", "two.json", "three.json"
    }
