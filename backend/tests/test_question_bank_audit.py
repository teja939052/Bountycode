"""Behavioral tests for the deterministic, read-only question-bank audit."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.scripts.question_bank_audit import main
from app.services.question_bank_audit import audit_question_banks, iter_batches


def _metadata(**overrides):
    value = {
        "source_url": "https://example.test/source",
        "company": "TCS",
        "section": "numerical",
        "topic": "percentages",
        "difficulty": "easy",
    }
    value.update(overrides)
    return value


def _mcq(question_id: str, *, answer: str = "10", trust: str = "TRUSTED", **overrides):
    value = {
        "id": question_id,
        "type": "aptitude",
        "question": "What is 20% of 50?",
        "options": ["10", "20", "30", "40"],
        "correct_answer": answer,
        "explanation": "Multiply 50 by 0.20.",
        "trust_status": trust,
        "serving_status": "PUBLISHED",
        "is_active": True,
        **_metadata(),
    }
    value.update(overrides)
    return value


def _write_bank(root: Path, name: str, records, *, envelope: bool = False) -> Path:
    path = root / name
    payload = {"questions": records} if envelope else records
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_audit_reports_real_fixture_counts_duplicates_and_contract_failures(tmp_path):
    first = _write_bank(
        tmp_path,
        "first.json",
        [
            _mcq("same-id"),
            _mcq("same-id", trust="UNVERIFIED"),
            {
                "id": "code-1",
                "type": "coding",
                "question": "Return the maximum.",
                "topic": "arrays",
                "difficulty": "easy",
                "company": "TCS",
                "section": "coding",
                "source_url": "https://example.test/code",
                "hidden_test_cases": [{"input": [1, 2]}],
                "trust_status": "AUTOMATED_CHECKED",
                "serving_status": "DRAFT",
            },
            _mcq("invalid-options", options=["Option 1", "Option 2"], correct_answer="Option 1"),
        ],
        envelope=True,
    )
    second = _write_bank(tmp_path, "second.json", [_mcq("other-id")])

    report = audit_question_banks(
        [first.name, second.name],
        backend_root=tmp_path,
        batch_size=500,
        max_examples=50,
    )

    summary = report["summary"]
    assert report["database_accessed"] is False
    assert report["content_mutated"] is False
    assert summary["total_records"] == 5
    assert summary["schema_valid_records"] == 3
    assert summary["invalid_schema_records"] == 2
    assert summary["records_missing_required_metadata"] == 1
    assert summary["missing_required_metadata_fields"] == {"expected_output": 1}
    assert summary["hidden_test_contract_violations"] == 1
    assert summary["trust_status_counts"] == {
        "AUTOMATED_CHECKED": 1,
        "TRUSTED": 3,
        "UNVERIFIED": 1,
    }
    assert summary["serving_status_counts"] == {"DRAFT": 1, "PUBLISHED": 4}
    assert summary["duplicate_ids"] == {"groups": 1, "records": 2, "extra_records": 1}
    assert summary["duplicate_content_fingerprints"] == {"groups": 1, "records": 3, "extra_records": 2}
    assert report["issue_counts"]["invalid_schema"] == 2
    assert report["issue_counts"]["hidden_test_expected_output_missing"] == 1
    assert report["schema_error_counts"]["ValueError: placeholder options"] == 1
    assert any(
        issue["code"] == "invalid_schema" and "placeholder options" in issue["message"]
        for issue in report["issue_examples"]
    )
    assert any(group["key"] for group in report["duplicate_content_fingerprint_groups"])
    assert report["reconciliation_plan"]["mode"] == "AUDIT_ONLY"
    assert any("Never auto-promote" in guard for guard in report["reconciliation_plan"]["guardrails"])
    assert first.read_text(encoding="utf-8").startswith('{"questions"')


def test_audit_batches_501_records_without_changing_payload(tmp_path):
    records = [_mcq(f"q-{index}") for index in range(501)]
    path = _write_bank(tmp_path, "large.json", records)
    before = path.read_bytes()

    report = audit_question_banks([path.name], backend_root=tmp_path, batch_size=500, max_examples=0)

    assert report["summary"]["total_records"] == 501
    assert report["summary"]["batches_processed"] == 2
    assert report["banks"][0]["batches_processed"] == 2
    assert path.read_bytes() == before
    assert report["issue_examples"] == []


def test_cli_emits_json_output_from_real_fixture(tmp_path, capsys):
    path = _write_bank(tmp_path, "cli.json", [_mcq("cli-1")])

    assert main(["--backend-root", str(tmp_path), "--bank", path.name, "--max-examples", "3"]) == 0
    output = capsys.readouterr().out
    report = json.loads(output)

    assert report["report_version"] == "question-bank-audit.v1"
    assert report["summary"]["total_records"] == 1
    assert report["banks"][0]["path"] == "cli.json"
    assert report["scope"]["batch_size"] == 500


def test_batch_size_is_constrained_to_required_operating_range():
    assert len(list(iter_batches(list(range(1001)), 500))) == 3
    with pytest.raises(ValueError, match="between 500 and 1000"):
        list(iter_batches([], 499))
    with pytest.raises(ValueError, match="between 500 and 1000"):
        audit_question_banks([], backend_root=Path.cwd(), batch_size=1001)


def test_missing_bank_is_reported_and_not_fatal(tmp_path):
    report = audit_question_banks(["missing.json"], backend_root=tmp_path, max_examples=10)

    assert report["summary"]["files_missing"] == 1
    assert report["summary"]["total_records"] == 0
    assert report["issue_counts"] == {"bank_missing": 1}
    assert report["banks"][0]["exists"] is False
