"""Focused contracts for the deterministic source-bank repair queue."""
from __future__ import annotations

import importlib.util
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build_content_repair_queue.py"
SPEC = importlib.util.spec_from_file_location("content_repair_queue", SCRIPT)
QUEUE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(QUEUE)


def _fixture_rows():
    return [
        {
            "id": "q-duplicate",
            "type": "mcq",
            "question": "Which value is correct?",
            "topic": "arrays",
            "difficulty": "easy",
            "company": ["tcs"],
            "section": "reasoning",
            "source_url": "https://example.test/q",
            "options": ["one", "two"],
            "correct_index": 0,
            "trust_status": "VERIFIED",
        },
        {
            "id": "q-duplicate",
            "type": "mcq",
            "question": " Which   value is correct? ",
            "topic": "arrays",
            "difficulty": "easy",
            "company": ["tcs"],
            "section": "reasoning",
            "source_url": "https://example.test/q2",
            "options": ["one", "two"],
            "correct_index": 0,
            "trust_status": "VERIFIED",
        },
        {
            "id": "q-missing",
            "type": "mcq",
            "question": "Needs metadata",
            "topic": "reasoning",
            "trust_status": "UNVERIFIED",
        },
    ]


def test_queue_has_stable_duplicate_groups_and_explicit_repairs(tmp_path):
    bank = tmp_path / "fixture.json"
    bank.write_text(__import__("json").dumps(_fixture_rows()), encoding="utf-8")

    report = QUEUE.build_queue(
        tmp_path,
        registry=[{"bank": "fixture.json", "owner": "fixture", "trust": "UNVERIFIED"}],
    )

    assert report["summary"]["records_seen"] == 3
    assert report["summary"]["duplicate_identity_groups"] == 1
    assert report["summary"]["duplicate_prompt_groups"] == 1
    assert report["summary"]["issue_counts"] == {
        "DUPLICATE_ID": 2,
        "DUPLICATE_PROMPT": 2,
        "MISSING_METADATA": 1,
        "SCHEMA_REJECTED": 1,
    }
    duplicate_rows = [row for row in report["queue"] if row["id"] == "q-duplicate"]
    assert {row["identity_group"]["member_count"] for row in duplicate_rows} == {2}
    assert {row["prompt_group"]["member_count"] for row in duplicate_rows} == {2}
    assert all(row["proposed_review_action"] == "QUARANTINE_FOR_REPAIR" for row in duplicate_rows)
    missing = next(row for row in report["queue"] if row["id"] == "q-missing")
    assert missing["missing_metadata"] == ["source_url", "company", "section", "difficulty"]
    assert missing["proposed_review_action"] == "QUARANTINE_FOR_REPAIR"


def test_queue_is_deterministic_and_does_not_copy_prompt_content(tmp_path):
    bank = tmp_path / "fixture.json"
    bank.write_text(__import__("json").dumps(_fixture_rows()), encoding="utf-8")
    registry = [{"bank": "fixture.json", "owner": "fixture", "trust": "UNVERIFIED"}]

    first = QUEUE.build_queue(tmp_path, registry=registry)
    second = QUEUE.build_queue(tmp_path, registry=registry)

    assert first == second
    serialized = __import__("json").dumps(first, sort_keys=True)
    assert "Which value is correct?" not in serialized
    assert "Needs metadata" not in serialized
    assert first["trust_pipeline"]["source_labels_authorize_release"] is False
    assert first["trust_pipeline"]["database_writes"] is False
    assert all(row["trust_gate_decision"] == "BLOCKED_PENDING_POSTGRES_RELEASE_GATE" for row in first["queue"])


def test_clean_reviewed_source_still_requires_release_gate(tmp_path):
    bank = tmp_path / "fixture.json"
    bank.write_text(__import__("json").dumps([{
        "id": "q-clean",
        "type": "mcq",
        "question": "A clean question",
        "topic": "reasoning",
        "difficulty": "easy",
        "company": ["tcs"],
        "section": "reasoning",
        "source_url": "https://example.test/clean",
        "options": ["one", "two"],
        "correct_index": 0,
        "trust_status": "VERIFIED",
    }]), encoding="utf-8")

    report = QUEUE.build_queue(
        tmp_path,
        registry=[{"bank": "fixture.json", "owner": "fixture", "trust": "TRUSTED"}],
    )
    row = report["queue"][0]
    assert row["issue_codes"] == []
    assert row["proposed_review_action"] == "VERIFY_POSTGRES_RELEASE_GATE"
    assert row["proposed_review_actions"] == ["verify_postgres_release_metadata_and_exact_hash"]
