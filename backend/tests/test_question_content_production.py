from __future__ import annotations

from copy import deepcopy
import json

import pytest

from app.services.question_content_production import (
    CANDIDATE_BANK_VERSION,
    REVIEW_QUEUE_VERSION,
    SERVICE_VERSION,
    emit_artifacts,
    process_candidates,
    process_committed_bank,
)


@pytest.fixture(scope="module")
def full_bank_result():
    return process_committed_bank()


def test_full_committed_bank_counts_and_domains(full_bank_result):
    result = full_bank_result

    assert result["processed"] == 10_000
    assert len(result["records"]) == 10_000
    assert len(result["review_queue"]) == 10_000
    assert result["summary"]["domain_counts"] == {
        "aptitude": 5013,
        "behavioral": 50,
        "coding": 500,
        "computational_thinking": 1,
        "cs_fundamentals": 85,
        "dsa": 3000,
        "interview": 150,
        "pseudocode": 25,
        "reasoning": 719,
        "sql": 337,
        "verbal": 120,
    }
    assert sum(result["summary"]["state_counts"].values()) == 10_000
    assert result["summary"]["source_evidence_preserved"] == 10_000


def test_full_committed_bank_is_fail_closed_and_has_one_exact_queue_row(full_bank_result):
    result = full_bank_result
    records = {row["candidate_id"]: row for row in result["records"]}
    queue = {row["candidate_id"]: row for row in result["review_queue"]}

    assert len(records) == 10_000
    assert len(queue) == 10_000
    assert result["summary"]["promotion_allowed"] == 0
    assert result["summary"]["release_eligible"] == 0
    assert result["summary"]["correctness_verified"] == 0
    assert result["summary"]["human_reviewed"] == 0

    for candidate_id, record in records.items():
        review = queue[candidate_id]
        assert record["state"] in {"BLOCKED", "REVIEW_REQUIRED"}
        assert record["source_evidence_state"] == "PRESERVED"
        assert record["source_evidence"]
        assert record["trust_status"] == "UNVERIFIED"
        assert record["serving_status"] == "QUARANTINED"
        assert record["candidate_status"] == "QUARANTINED"
        assert record["promotion_allowed"] is False
        assert record["release_eligible"] is False
        assert record["correctness"] == "NOT_VERIFIED"
        assert record["human_review_required"] is True
        assert record["human_reviewed"] is False
        assert record["reasons"]
        assert review["reasons"] == record["reasons"]
        assert review["trust_status"] == "UNVERIFIED"
        assert review["serving_status"] == "QUARANTINED"
        assert review["promotion_allowed"] is False
        assert review["release_eligible"] is False


def test_process_does_not_mutate_source_evidence_or_invent_alternatives():
    candidate = {
        "candidate_id": "candidate-safety-1",
        "fingerprint": "fingerprint-safety-1",
        "domain": "aptitude",
        "source_candidate_identity": {"candidate_id": "candidate-safety-1"},
        "source_evidence": {
            "record": {"path": "source.json", "record_index": 4},
            "occurrences": [{"path": "source.json", "record_index": 4}],
            "provenance": {"status": "UNVERIFIED", "promotion_allowed": False},
        },
        "payload": {
            "id": "candidate-safety-1",
            "type": "aptitude",
            "question": "What is 50% of 20?",
            "topic": "Percentages",
            "difficulty": "easy",
            "options": ["10", "5", "15", "20"],
            "correct_index": 0,
            "explanation": "Half of 20 is 10.",
            "hints": ["Convert the percentage to a fraction.", "Apply it to the total."],
            "trust_status": "TRUSTED",
            "serving_status": "PUBLISHED",
            "candidate_status": "TRUSTED",
            "is_active": True,
        },
    }
    before_evidence = deepcopy(candidate["source_evidence"])
    before_payload_answer = (candidate["payload"]["correct_index"], candidate["payload"]["options"][:])

    result = process_candidates([candidate])
    row = result["records"][0]

    assert candidate["source_evidence"] == before_evidence
    assert row["source_evidence"] == before_evidence
    assert row["alternative_recovery"]["state"] == "NONE_AVAILABLE"
    assert row["alternative_recovery"]["count"] == 0
    assert (row["payload"]["correct_index"], row["payload"]["options"]) == before_payload_answer
    assert row["payload"]["trust_status"] == "UNVERIFIED"
    assert row["payload"]["serving_status"] == "QUARANTINED"
    assert row["payload"]["is_active"] is False


def test_source_embedded_alternative_is_review_only_and_never_selected():
    candidate = {
        "candidate_id": "candidate-alternative-1",
        "fingerprint": "fingerprint-alternative-1",
        "domain": "aptitude",
        "source_evidence": {
            "provenance": {"status": "UNVERIFIED"},
            "alternatives": [{
                "source": {"path": "source.json", "record_index": 9},
                "payload": {
                    "id": "candidate-alternative-1-alt",
                    "type": "aptitude",
                    "question": "What is 25% of 20?",
                    "topic": "Percentages",
                    "difficulty": "easy",
                    "options": ["5", "10", "15", "20"],
                    "correct_index": 0,
                    "explanation": "One quarter of 20 is 5.",
                    "hints": ["25% is one quarter.", "Take one quarter of the total."],
                },
            }],
        },
        "payload": {
            "id": "candidate-alternative-1",
            "type": "aptitude",
            "question": "What is 50% of 20?",
            "topic": "Percentages",
            "difficulty": "easy",
            "options": ["10", "5", "15", "20"],
            "correct_index": 0,
            "explanation": "Half of 20 is 10.",
            "hints": ["Convert the percentage to a fraction.", "Apply it to the total."],
        },
    }

    row = process_candidates([candidate])["records"][0]

    assert row["alternative_recovery"]["state"] == "AVAILABLE_FOR_REVIEW"
    assert row["alternative_recovery"]["selected"] is False
    assert row["alternative_recovery"]["records"][0]["promotion_allowed"] is False
    assert row["payload"]["id"] == "candidate-alternative-1"


def test_artifacts_are_versioned_and_quarantined(tmp_path):
    candidate = {
        "candidate_id": "candidate-artifact-1",
        "fingerprint": "fingerprint-artifact-1",
        "domain": "aptitude",
        "source_evidence": {"record": {"path": "source.json", "record_index": 0}},
        "payload": {
            "id": "candidate-artifact-1",
            "type": "aptitude",
            "question": "What is 50% of 20?",
            "topic": "Percentages",
            "difficulty": "easy",
            "options": ["10", "5", "15", "20"],
            "correct_index": 0,
            "explanation": "Half of 20 is 10.",
            "hints": ["Convert the percentage to a fraction.", "Apply it to the total."],
        },
    }
    result = process_candidates([candidate])

    emitted = emit_artifacts(result, tmp_path)
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    bank = json.loads((tmp_path / "candidate_bank.json").read_text(encoding="utf-8"))
    queue = json.loads((tmp_path / "review_queue.json").read_text(encoding="utf-8"))

    assert result["service_version"] == SERVICE_VERSION
    assert bank["bank_version"] == CANDIDATE_BANK_VERSION
    assert queue["review_queue_version"] == REVIEW_QUEUE_VERSION
    assert bank["count"] == queue["count"] == 1
    assert manifest["policy"]["promotion_allowed"] is False
    assert manifest["policy"]["trust_status"] == "UNVERIFIED"
    assert emitted["manifest_sha256"] == manifest["integrity"]["manifest_sha256"]
