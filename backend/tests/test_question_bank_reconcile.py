"""Behavioral evidence for the read-only question-bank reconciliation manifest."""

from __future__ import annotations

import json
import hashlib
from pathlib import Path

import pytest

from app.scripts.question_bank_reconcile import main
from app.services.question_bank_reconcile import (
    INVENTORY_MODE,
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


def test_opt_in_inventory_discovers_only_unregistered_question_shapes(tmp_path):
    data = tmp_path / "app" / "data"
    content = tmp_path / "app" / "content"
    data.mkdir(parents=True)
    (data / "lessons").mkdir()
    (content / "curriculum").mkdir(parents=True)

    discovered = data / "recovered_questions.json"
    discovered.write_text(json.dumps([_mcq("recovered-1")]), encoding="utf-8")
    content_discovered = content / "questions" / "raw" / "recovered_bank.json"
    content_discovered.parent.mkdir(parents=True)
    content_discovered.write_text(
        json.dumps({"questions": [_mcq("recovered-2", type="coding", options=None, correct_answer=None)]}),
        encoding="utf-8",
    )
    lesson_json = data / "lessons" / "lesson_questions.json"
    lesson_json.write_text(json.dumps([_mcq("lesson-1")]), encoding="utf-8")
    curriculum_json = content / "curriculum" / "question_bank.json"
    curriculum_json.write_text(json.dumps([_mcq("curriculum-1")]), encoding="utf-8")
    unrelated_json = data / "unrelated.json"
    unrelated_json.write_text(json.dumps([_mcq("unrelated-1")]), encoding="utf-8")
    report_json = data / "questions_misc.json"
    report_json.write_text(json.dumps({"summary": {"questions": 1}}), encoding="utf-8")

    before = {
        path: path.read_bytes()
        for path in (discovered, content_discovered, lesson_json, curriculum_json, unrelated_json, report_json)
    }
    manifest = build_reconciliation_manifest(backend_root=tmp_path, inventory_mode=True)

    assert manifest["mode"] == INVENTORY_MODE
    assert manifest["scope"]["source"] == "filesystem_inventory_opt_in"
    assert manifest["scope"]["canonical_registry_preserved"] is True
    assert manifest["summary"]["discovered_sources"] == 2
    assert manifest["summary"]["quarantined_sources"] == 2
    assert manifest["summary"]["discovered_question_shaped_records"] == 2
    assert manifest["summary"]["non_question_shape_candidates"] == 1
    assert {row["path"] for row in manifest["sources"]} == {
        "app/content/questions/raw/recovered_bank.json",
        "app/data/recovered_questions.json",
    }
    assert all(row["decision"] == "QUARANTINE" for row in manifest["sources"])
    assert all(row["quarantine_reason"] == "discovered_outside_canonical_registry" for row in manifest["sources"])
    assert manifest["file_hashes"]["app/data/recovered_questions.json"] == hashlib.sha256(
        before[discovered]
    ).hexdigest()
    assert manifest["sources"][0]["records"] == 1
    assert all("options" not in row for row in manifest["sources"])

    serialized = json.dumps(manifest, sort_keys=True)
    assert "What is 20% of 50?" not in serialized
    assert '"correct_answer"' not in serialized
    assert "lesson-1" not in serialized
    assert all(path.read_bytes() == payload for path, payload in before.items())


def test_default_reconciliation_stays_registry_driven(tmp_path):
    data = tmp_path / "app" / "data"
    data.mkdir(parents=True)
    candidate = data / "recovered_questions.json"
    candidate.write_text(json.dumps([_mcq("recovered-1")]), encoding="utf-8")

    manifest = build_reconciliation_manifest(backend_root=tmp_path)

    assert manifest["scope"]["source"] == "question_governance.BANK_OWNERSHIP"
    assert "app/data/recovered_questions.json" not in {row["path"] for row in manifest["source_files"]}
    assert "records" in manifest


def test_cli_inventory_mode_emits_quarantine_only_source_summary(tmp_path, capsys):
    data = tmp_path / "app" / "data"
    data.mkdir(parents=True)
    path = data / "recovered_questions.json"
    path.write_text(json.dumps([_mcq("cli-recovered")]), encoding="utf-8")

    assert main(["--backend-root", str(tmp_path), "--inventory", "--pretty"]) == 0
    manifest = json.loads(capsys.readouterr().out)

    assert manifest["mode"] == "INVENTORY_ONLY"
    assert manifest["summary"]["discovered_sources"] == 1
    assert manifest["sources"][0]["decision"] == "QUARANTINE"
    assert "What is 20% of 50?" not in json.dumps(manifest)
