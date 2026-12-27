"""Behavioral evidence for the read-only question-bank reconciliation manifest."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.scripts.question_bank_reconcile import main
from app.services.question_bank_reconcile import (
    MANIFEST_VERSION,
    build_reconciliation_manifest,
    parse_batch_selector,
)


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


def _mcq(question_id: str, *, answer: str = "10", **overrides):
    value = {
        "id": question_id,
        "type": "aptitude",
        "question": "What is 20% of 50?",
        "options": ["10", "20", "30", "40"],
        "correct_answer": answer,
        "explanation": "Multiply 50 by 0.20.",
        "trust_status": "TRUSTED",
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


def test_manifest_has_real_duplicate_findings_decisions_and_rollback_refs(tmp_path):
    first = _write_bank(
        tmp_path,
        "first.json",
        [
            _mcq("same-id"),
            _mcq("same-id"),
            _mcq("unique-without-provenance", source_url=""),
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
            },
        ],
        envelope=True,
    )
    second = _write_bank(tmp_path, "second.json", [_mcq("other-id")])
    before = {path: path.read_bytes() for path in (first, second)}

    manifest = build_reconciliation_manifest(
        [first.name, second.name],
        backend_root=tmp_path,
        batch_size=500,
    )

    assert manifest["manifest_version"] == MANIFEST_VERSION
    assert manifest["deterministic"] is True
    assert manifest["read_only"] is True
    assert manifest["database_accessed"] is False
    assert manifest["promotion_performed"] is False
    assert manifest["question_payloads_included"] is False
    assert manifest["summary"]["manifest_total_records"] == 5
    assert manifest["summary"]["selected_records"] == 5
    assert manifest["summary"]["missing_provenance_records"] == 2
    assert manifest["summary"]["hidden_test_contract_failures"] == 1
    assert manifest["summary"]["stable_id_duplicate_groups"] == 1
    assert manifest["summary"]["content_duplicate_groups"] == 1
    assert manifest["file_hashes"]["first.json"]
    assert manifest["file_hashes"]["second.json"]

    records = {row["rollback_reference"]["record_index"]: row for row in manifest["records"] if row["reference"]["bank"] == "first.json"}
    assert records[0]["decision"] == "KEEP"
    assert records[1]["decision"] == "QUARANTINE"
    assert "duplicate_stable_id_noncanonical" in records[1]["reasons"]
    assert records[2]["decision"] == "QUARANTINE"
    assert "missing_provenance" in records[2]["finding_categories"]
    assert records[3]["decision"] == "QUARANTINE"
    assert "hidden_test_contract_failure" in records[3]["finding_categories"]
    assert records[0]["rollback_reference"]["source_file_sha256"] == manifest["file_hashes"]["first.json"]
    assert records[0]["rollback_reference"]["content_fingerprint"]

    serialized = json.dumps(manifest, sort_keys=True)
    assert "What is 20% of 50?" not in serialized
    assert '"options"' not in serialized
    assert '"hidden_test_cases"' not in serialized
    assert all(path.read_bytes() == payload for path, payload in before.items())

    # The same source bytes and selector produce byte-for-byte equivalent JSON.
    repeat = build_reconciliation_manifest([first.name, second.name], backend_root=tmp_path, batch_size=500)
    assert json.dumps(manifest, sort_keys=True) == json.dumps(repeat, sort_keys=True)


def test_manifest_processes_501_records_and_selects_one_global_batch(tmp_path):
    records = [
        _mcq(f"q-{index}", question=f"What is {index} + 1?")
        for index in range(501)
    ]
    path = _write_bank(tmp_path, "large.json", records)

    manifest = build_reconciliation_manifest(
        [path.name],
        backend_root=tmp_path,
        batch_size=500,
        batch_selector="1",
    )

    assert manifest["summary"]["manifest_total_records"] == 501
    assert manifest["summary"]["total_batches"] == 2
    assert manifest["summary"]["selected_batches"] == 1
    assert manifest["summary"]["selected_records"] == 1
    assert manifest["scope"]["selected_batch_indexes"] == [1]
    assert manifest["records"][0]["reference"]["record_index"] == 500
    assert manifest["records"][0]["decision"] == "KEEP"
    assert path.read_bytes() == json.dumps(records).encode("utf-8")


def test_conflicting_stable_id_quarantines_every_occurrence(tmp_path):
    first = _write_bank(
        tmp_path,
        "conflict.json",
        [
            _mcq("conflict-id", question="What is 20% of 50?"),
            _mcq("conflict-id", question="What is 30% of 50?", answer="15"),
            _mcq("same-content-a", question="What is 40% of 50?", answer="20"),
        ],
    )
    second = _write_bank(tmp_path, "copy.json", [_mcq("same-content-b", question="What is 40% of 50?", answer="20")])

    manifest = build_reconciliation_manifest([first.name, second.name], backend_root=tmp_path)
    by_id = {row["reference"].get("id"): row for row in manifest["records"]}

    assert by_id["conflict-id"]["decision"] == "QUARANTINE"
    conflict_rows = [row for row in manifest["records"] if row["reference"].get("id") == "conflict-id"]
    assert len(conflict_rows) == 2
    assert all("duplicate_stable_id_conflict" in row["reasons"] for row in conflict_rows)
    assert manifest["summary"]["stable_id_duplicate_groups"] == 1
    assert manifest["summary"]["content_duplicate_groups"] == 1
    content_group = manifest["content_duplicate_groups"][0]
    assert content_group["resolution"] == "KEEP_ONE_SOURCE_REFERENCE"
    assert content_group["keeper"]["bank"] == "conflict.json"


def test_cli_emits_versioned_real_fixture_manifest(tmp_path, capsys):
    path = _write_bank(tmp_path, "cli.json", [_mcq("cli-1")])

    assert main(
        [
            "--backend-root",
            str(tmp_path),
            "--bank",
            path.name,
            "--batch",
            "all",
            "--pretty",
        ]
    ) == 0
    output = capsys.readouterr().out
    manifest = json.loads(output)

    assert manifest["manifest_version"] == "question-bank-reconciliation.v1"
    assert manifest["source_files"][0]["path"] == "cli.json"
    assert manifest["summary"]["selected_records"] == 1
    assert manifest["rollback"]["safe_to_restore"] is True


def test_batch_selector_is_deterministic_and_bounded():
    assert parse_batch_selector("all", 3) == (0, 1, 2)
    assert parse_batch_selector("2", 3) == (2,)
    assert parse_batch_selector("1:3", 4) == (1, 2)
    assert parse_batch_selector("1-2", 4) == (1, 2)
    with pytest.raises(ValueError, match="outside"):
        parse_batch_selector("3", 3)
    with pytest.raises(ValueError, match="start < end"):
        parse_batch_selector("2:2", 3)

