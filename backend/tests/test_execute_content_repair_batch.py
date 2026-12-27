"""Focused contracts for the bounded, text-free repair batch executor."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "execute_content_repair_batch.py"
SPEC = importlib.util.spec_from_file_location("execute_content_repair_batch", SCRIPT)
BATCH = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(BATCH)


def _valid_question(question: str, *, record_id: str = "q-1") -> dict:
    return {
        "id": record_id,
        "type": "mcq",
        "question": question,
        "topic": "arrays",
        "difficulty": "easy",
        "companies": ["TCS"],
        "source_url": "https://example.test/source",
        "options": ["one", "two"],
        "correct_index": 0,
        "trust_status": "UNVERIFIED",
    }


def test_batch_requires_explicit_evidence_and_keeps_records_quarantined(tmp_path):
    bank = tmp_path / "fixture.json"
    bank.write_text(json.dumps([_valid_question("  private prompt  ")]), encoding="utf-8")

    queue = BATCH.build_queue(tmp_path, registry=[{"bank": "fixture.json", "owner": "fixture", "trust": "UNVERIFIED"}])
    assert queue["summary"]["records_seen"] == 1

    # Patch the queue builder for this isolated fixture without changing the
    # production source registry contract.
    original = BATCH.build_queue
    BATCH.build_queue = lambda root: original(root, registry=[
        {"bank": "fixture.json", "owner": "fixture", "trust": "UNVERIFIED"}
    ])
    try:
        report = BATCH.execute_batch(tmp_path, limit=1)
    finally:
        BATCH.build_queue = original

    assert report["summary"]["processed"] == 1
    assert report["summary"]["mechanically_repaired"] == 0
    assert report["summary"]["validated"] == 1
    assert report["summary"]["still_quarantined"] == 1
    assert report["summary"]["reason_counts"] == {"MISSING_EXPLICIT_MECHANICAL_EVIDENCE": 1}
    serialized = json.dumps(report, sort_keys=True)
    assert "private prompt" not in serialized
    assert "question" not in report["records"][0]


def test_explicit_evidence_normalizes_and_validates_without_promotion(tmp_path):
    row = _valid_question("  explicit prompt  ")
    row[BATCH.EVIDENCE_FIELD] = {
        "mechanical_safe": True,
        "evidence_ref": "review-log-42",
        "fields": ["question", "companies", "options"],
    }
    bank = tmp_path / "fixture.json"
    bank.write_text(json.dumps([row]), encoding="utf-8")
    original = BATCH.build_queue
    BATCH.build_queue = lambda root: original(root, registry=[
        {"bank": "fixture.json", "owner": "fixture", "trust": "UNVERIFIED"}
    ])
    try:
        report = BATCH.execute_batch(tmp_path, limit=1)
    finally:
        BATCH.build_queue = original

    assert report["summary"]["mechanically_repaired"] == 1
    assert report["summary"]["validated"] == 1
    assert report["summary"]["rejected"] == 0
    assert report["summary"]["still_quarantined"] == 1
    assert report["records"][0]["outcome"] == "VALIDATED_BUT_QUARANTINED"
    assert report["records"][0]["trust_gate_decision"] == "BLOCKED_NO_PROMOTION_OR_PUBLICATION"


def test_duplicate_candidates_are_counted_once_and_never_promoted(tmp_path):
    first = _valid_question("same prompt", record_id="duplicate")
    second = _valid_question(" same prompt ", record_id="duplicate")
    bank = tmp_path / "fixture.json"
    bank.write_text(json.dumps([first, second]), encoding="utf-8")
    original = BATCH.build_queue
    BATCH.build_queue = lambda root: original(root, registry=[
        {"bank": "fixture.json", "owner": "fixture", "trust": "UNVERIFIED"}
    ])
    try:
        report = BATCH.execute_batch(tmp_path, limit=2)
    finally:
        BATCH.build_queue = original

    assert report["summary"]["processed"] == 2
    assert report["summary"]["deduplicated_candidates"] == 1
    assert report["summary"]["still_quarantined"] == 2
    assert any(row["outcome"] == "DEDUPLICATED_CANDIDATE" for row in report["records"])
    assert all(row["trust_gate_decision"] == "BLOCKED_NO_PROMOTION_OR_PUBLICATION" for row in report["records"])


def test_evidence_contract_rejects_unknown_fields(tmp_path):
    row = _valid_question("explicit but unsupported")
    row[BATCH.EVIDENCE_FIELD] = {
        "mechanical_safe": True,
        "evidence_ref": "review-log-43",
        "fields": ["answer"],
    }
    bank = tmp_path / "fixture.json"
    bank.write_text(json.dumps([row]), encoding="utf-8")
    original = BATCH.build_queue
    BATCH.build_queue = lambda root: original(root, registry=[
        {"bank": "fixture.json", "owner": "fixture", "trust": "UNVERIFIED"}
    ])
    try:
        report = BATCH.execute_batch(tmp_path, limit=1)
    finally:
        BATCH.build_queue = original

    assert report["summary"]["reason_counts"] == {"UNSUPPORTED_MECHANICAL_EVIDENCE_FIELDS": 1}
    assert report["summary"]["mechanically_repaired"] == 0
    assert report["summary"]["still_quarantined"] == 1


def test_identical_rows_and_offset_batches_share_duplicate_selection(tmp_path, monkeypatch):
    row = _valid_question("same prompt")
    (tmp_path / "fixture.json").write_text(json.dumps([row, row]), encoding="utf-8")
    original = BATCH.build_queue
    monkeypatch.setattr(BATCH, "build_queue", lambda root: original(root, registry=[
        {"bank": "fixture.json", "owner": "fixture", "trust": "UNVERIFIED"}
    ]))
    full = BATCH.execute_batch(tmp_path, limit=2)
    first = BATCH.execute_batch(tmp_path, limit=1)
    second = BATCH.execute_batch(tmp_path, limit=1, offset=1)
    assert full["records"] == first["records"] + second["records"]
    assert len({record["record_key"] for record in full["records"]}) == 2
    assert full["summary"]["deduplicated_candidates"] == 1
    assert full["summary"]["validated"] == 1
    assert sum(record["validated"] for record in full["records"]) == 1


def test_batch_rejects_changed_source_between_selection_and_execution(tmp_path, monkeypatch):
    bank = tmp_path / "fixture.json"
    row = _valid_question("Original")
    bank.write_text(json.dumps([row]), encoding="utf-8")
    queue = BATCH.build_queue(tmp_path, registry=[
        {"bank": "fixture.json", "owner": "fixture", "trust": "UNVERIFIED"}
    ])
    bank.write_text(json.dumps([{**row, "question": "Different"}]), encoding="utf-8")
    monkeypatch.setattr(BATCH, "build_queue", lambda _: queue)
    batch = BATCH.execute_batch(tmp_path, limit=1)
    assert batch["records"][0]["reason_code"] == "SOURCE_CONTENT_HASH_CHANGED"
    assert batch["summary"]["validated"] == 0
