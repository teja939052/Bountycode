from __future__ import annotations

import json
from pathlib import Path

import app.services.question_candidate_recovery as recovery


def _install_inventory(monkeypatch, tmp_path: Path, records: list[dict]) -> None:
    path = tmp_path / "app" / "data" / "candidates" / "questions.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(records), encoding="utf-8")
    monkeypatch.setattr(
        recovery,
        "discover_question_sources",
        lambda *, backend_root: {
            "summary": {"discovered_question_shaped_records": len(records)},
            "sources": [{
                "path": path.relative_to(tmp_path).as_posix(),
                "sha256": "a" * 64,
                "file_sha256": "a" * 64,
                "records": len(records),
                "question_shaped_records": len(records),
                "decision": "QUARANTINE",
                "quarantine_reason": "test_source",
            }],
        },
    )


def _mcq(**overrides: object) -> dict:
    record = {
        "id": "safe-repair-1",
        "type": "mcq",
        "question": "Which structure follows FIFO order?",
        "topic": "arrays_hashing",
        "pattern": "queues",
        "difficulty": "easy",
        "section": "technical",
        "source_url": "https://example.test/safe-repair-1",
        "companies": ["TCS"],
        "options": ["Queue", "Stack"],
        "correct_index": 0,
        "explanation": "A queue removes items in the same order they were added.",
    }
    record.update(overrides)
    return record


def test_equivalent_case_aliases_keep_only_the_canonical_field():
    cases = [{"input": "1", "expected": "1"}]
    repaired, corrections, conflicts = recovery._repair_schema_aliases(
        _mcq(hidden_test_cases=cases, hidden_testcases=cases, hidden_tests=cases)
    )

    assert conflicts == []
    assert repaired["hidden_test_cases"] == cases
    assert "hidden_testcases" not in repaired
    assert "hidden_tests" not in repaired
    assert {item["reason"] for item in corrections} >= {"equivalent_case_alias_collapsed"}


def test_empty_case_alias_copies_populated_sibling_but_conflicts_are_preserved():
    cases = [{"input": "1", "expected": "1"}]
    repaired, corrections, conflicts = recovery._repair_schema_aliases(
        _mcq(hidden_test_cases=[], hidden_testcases=cases)
    )

    assert conflicts == []
    assert repaired["hidden_test_cases"] == cases
    assert "hidden_testcases" not in repaired
    assert {item["reason"] for item in corrections} >= {
        "equivalent_case_alias_copied",
        "equivalent_case_alias_collapsed",
    }

    _, _, conflicts = recovery._repair_schema_aliases(
        _mcq(hidden_test_cases=cases, hidden_testcases=[{"input": "2", "expected": "2"}])
    )
    assert conflicts == ["hidden_test_cases"]


def test_missing_estimated_minutes_uses_only_an_explicit_numeric_time():
    repaired, corrections, conflicts = recovery._repair_schema_aliases(
        _mcq(estimated_time=12)
    )
    assert repaired["estimated_minutes"] == 12
    assert conflicts == []
    assert {item["field"] for item in corrections} >= {"estimated_minutes"}

    repaired, corrections, conflicts = recovery._repair_schema_aliases(
        _mcq(estimated_time="10-15 minutes")
    )
    assert "estimated_minutes" not in repaired
    assert corrections == []
    assert conflicts == []


def test_missing_estimated_minutes_stays_blocked_when_no_numeric_time_exists(monkeypatch, tmp_path):
    _install_inventory(monkeypatch, tmp_path, [_mcq()])

    result = recovery.recover_candidate_bank(backend_root=tmp_path, limit=1, batch_size=500)
    candidate = result["candidates"][0]

    assert "estimated_minutes" not in candidate["payload"]
    assert candidate["status"] == recovery.HUMAN_REVIEW_PENDING
    assert candidate["automated_validation"]["passed"] is False
    assert candidate["release_eligible"] is False


def test_conflicting_numeric_time_aliases_are_not_resolved():
    repaired, corrections, conflicts = recovery._repair_schema_aliases(
        _mcq(estimated_time=10, time_minutes=15)
    )

    assert "estimated_minutes" not in repaired
    assert corrections == []
    assert conflicts == ["estimated_minutes"]


def test_progressive_hints_normalize_only_existing_distinct_non_answer_steps():
    repaired, corrections, conflicts = recovery._repair_schema_aliases(
        _mcq(
            hints=[{"text": "Read the question carefully."}, "Read the question carefully.", "Track insertion order."],
            progressive_hints=["Read the question carefully.", "Track insertion order."],
        )
    )

    assert conflicts == []
    assert repaired["hints"] == ["Read the question carefully.", "Track insertion order."]
    assert "progressive_hints" not in repaired
    assert {item["reason"] for item in corrections} >= {
        "existing_progressive_non_answer_steps",
        "equivalent_hint_alias_collapsed",
    }

    unchanged, corrections, conflicts = recovery._repair_schema_aliases(
        _mcq(hints=["The answer is Queue"])
    )
    assert unchanged["hints"] == ["The answer is Queue"]
    assert corrections == []
    assert conflicts == []


def test_mechanical_repairs_update_hash_provenance_without_promotion(monkeypatch, tmp_path):
    _install_inventory(
        monkeypatch,
        tmp_path,
        [_mcq(estimated_time=12, hints=["Inspect the order.", "Choose FIFO."])],
    )

    result = recovery.recover_candidate_bank(backend_root=tmp_path, limit=1, batch_size=500)
    candidate = result["candidates"][0]

    assert candidate["normalization"]["mechanical_correction"] is True
    assert candidate["normalization"]["source_content_fingerprint"]
    assert candidate["normalization"]["normalized_content_fingerprint"]
    assert candidate["normalization"]["fingerprint_changed"] is False
    assert candidate["normalization"]["source_payload_hash"]
    assert candidate["normalization"]["normalized_payload_hash"]
    assert candidate["normalization"]["payload_hash_changed"] is True
    assert candidate["source_evidence"]["source_content_fingerprint"] == candidate["normalization"]["source_content_fingerprint"]
    assert candidate["source_evidence"]["normalized_content_fingerprint"] == candidate["fingerprint"]
    assert candidate["trust_status"] == recovery.UNVERIFIED
    assert candidate["serving_status"] == recovery.QUARANTINED
    assert candidate["release_eligible"] is False
    assert candidate["payload"]["trust_status"] == recovery.UNVERIFIED
    assert candidate["payload"]["serving_status"] == recovery.QUARANTINED
