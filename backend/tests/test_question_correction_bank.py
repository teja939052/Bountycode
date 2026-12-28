from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from app.services import question_correction_bank as bank
from app.services.question_content_repair import QUARANTINED, UNVERIFIED, repair_candidate


def _candidate(candidate_id: str, domain: str) -> dict:
    return {
        "candidate_id": candidate_id,
        "fingerprint": f"fp-{candidate_id}",
        "domain": domain,
        "canonical_skill_id": f"{domain}.skill",
        "concept_id": f"{domain}.concept",
        "lesson_slug": f"{domain}.lesson",
        "company_ids": ["tcs"],
        "source_evidence": {
            "record": {"path": f"source/{candidate_id}.json", "record_index": 3},
            "occurrences": [{"path": f"source/{candidate_id}.json"}],
            "provenance": {"status": UNVERIFIED, "promotion_allowed": False},
        },
        "payload": {
            "id": candidate_id,
            "question": "What is 50% of 20?",
            "type": "aptitude",
            "topic": "Percentages",
            "difficulty": "easy",
            "options": ["10", "5", "15", "20"],
            "correct_index": 0,
            "explanation": "Half of 20 is 10.",
            "trust_status": UNVERIFIED,
            "serving_status": QUARANTINED,
            "candidate_status": QUARANTINED,
            "is_active": False,
        },
    }


def _fake_pipeline(candidates, *, bank_paths):
    records = []
    for candidate in candidates:
        correction = repair_candidate(candidate)
        records.append(
            {
                "candidate_id": candidate["candidate_id"],
                "correction": {
                    "repaired_digest": correction["repaired_digest"],
                },
                "review_reasons": ["source_and_answer_require_human_review"],
                "repair_actions": ["human_review_before_trust_transition"],
                "quality": {"score": 50},
                "execution": {"status": "pending"},
                "visual": {"available": False},
            }
        )
    return {
        "summary": {"processed": len(records), "review_ready": 0},
        "records": records,
    }


def test_record_preserves_identity_evidence_and_forces_quarantine():
    candidate = _candidate("candidate-1", "aptitude")
    original_evidence = copy.deepcopy(candidate["source_evidence"])
    repair = repair_candidate(candidate)
    review = _fake_pipeline([candidate], bank_paths={"aptitude": "aptitude.json"})["records"][0]

    record = bank._record(candidate, repair, review, bank_path="aptitude.json")

    assert record["candidate_id"] == candidate["candidate_id"]
    assert record["fingerprint"] == candidate["fingerprint"]
    assert record["source_candidate_identity"]["candidate_id"] == candidate["candidate_id"]
    assert record["source_evidence"] == original_evidence
    assert record["payload"]["trust_status"] == UNVERIFIED
    assert record["payload"]["serving_status"] == QUARANTINED
    assert record["payload"]["candidate_status"] == QUARANTINED
    assert record["promotion_allowed"] is False
    assert record["release_eligible"] is False
    assert len(record["record_sha256"]) == 64


def test_materializes_all_candidates_with_hashes_and_does_not_touch_source(tmp_path, monkeypatch):
    candidates = [_candidate("candidate-1", "aptitude"), _candidate("candidate-2", "dsa")]
    source_before = copy.deepcopy(candidates)
    source_manifest = {
        "path": "app/data/candidates/question_recovery_v1/manifest.json",
        "manifest_sha256": "source-manifest-sha",
        "summary": {
            "domain_bank_files": {
                "aptitude": {"path": "aptitude.json"},
                "dsa": {"path": "dsa.json"},
            }
        },
    }
    monkeypatch.setattr(bank, "load_selected_candidates", lambda root: (source_manifest, candidates))
    monkeypatch.setattr(bank, "process_candidates", _fake_pipeline)

    first = bank.materialize_question_corrections(tmp_path)
    second = bank.materialize_question_corrections(tmp_path)
    output = tmp_path / "app/data/candidates/question_corrections_v1"

    assert first["summary"]["processed"] == 2
    assert first["summary"]["correction_counts"]["quarantined"] == 2
    assert first["summary"]["promotion_allowed"] == 0
    assert first["summary"]["release_eligible"] == 0
    assert first["summary"]["pipeline_repair_digest_matches"] == 2
    assert first["manifest_sha256"] == second["manifest_sha256"]
    assert first["aggregate_content_sha256"] == second["aggregate_content_sha256"]
    assert candidates == source_before

    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    sidecar = json.loads((output / "manifest.integrity.json").read_text(encoding="utf-8"))
    assert manifest["summary"]["processed"] == 2
    assert manifest["policy"]["promotion_allowed"] is False
    assert manifest["source_bank"]["manifest_sha256"] == "source-manifest-sha"
    assert manifest["integrity"]["aggregate_content_sha256"] == first["aggregate_content_sha256"]
    assert sidecar["manifest_sha256"] == first["manifest_sha256"]
    assert sidecar["manifest_file_sha256"] == hashlib.sha256(
        (output / "manifest.json").read_bytes()
    ).hexdigest()

    for domain in ("aptitude", "dsa"):
        packet = json.loads((output / f"{domain}.json").read_text(encoding="utf-8"))
        assert packet["count"] == 1
        assert packet["policy"]["serving_status"] == QUARANTINED
        question = packet["questions"][0]
        assert question["candidate_id"] == f"candidate-{1 if domain == 'aptitude' else 2}"
        assert question["source_evidence"] == candidates[int(domain == "dsa")]["source_evidence"]
        assert question["payload"]["trust_status"] == UNVERIFIED
        assert question["payload"]["serving_status"] == QUARANTINED
        assert question["promotion_allowed"] is False
        assert len(question["record_sha256"]) == 64


def test_output_cannot_be_the_source_bank_or_inside_it(tmp_path):
    with pytest.raises(ValueError, match="source bank"):
        bank._safe_output_dir(tmp_path, bank.DEFAULT_BANK_DIR)
    with pytest.raises(ValueError, match="source bank"):
        bank._safe_output_dir(tmp_path, Path(bank.DEFAULT_BANK_DIR) / "nested")
