from __future__ import annotations

import json
from pathlib import Path

import app.services.question_candidate_recovery as recovery


def _install_inventory(monkeypatch, tmp_path: Path, records: list[dict], filename: str = "questions.json") -> None:
    path = tmp_path / "app" / "data" / "candidates" / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(records), encoding="utf-8")
    monkeypatch.setattr(
        recovery,
        "discover_question_sources",
        lambda *, backend_root: {
            "summary": {"discovered_question_shaped_records": len(records)},
            "sources": [
                {
                    "path": path.relative_to(tmp_path).as_posix(),
                    "sha256": "a" * 64,
                    "file_sha256": "a" * 64,
                    "records": len(records),
                    "question_shaped_records": len(records),
                    "decision": "QUARANTINE",
                    "quarantine_reason": "discovered_outside_canonical_registry",
                }
            ],
        },
    )


def _mcq(**overrides: object) -> dict:
    record = {
        "id": "q-1",
        "type": "mcq",
        "question": "Which pattern uses two moving indices?",
        "topic": "arrays_hashing",
        "pattern": "Two Pointers",
        "difficulty": "easy",
        "section": "technical",
        "source_url": "https://example.test/q-1",
        "companies": ["TCS"],
        "options": ["Two Pointers", "Sorting"],
        "correct_index": 0,
        "explanation": "Two indices move toward a condition.",
    }
    record.update(overrides)
    return record


def test_schema_repair_normalizes_only_unambiguous_aliases(monkeypatch, tmp_path):
    _install_inventory(
        monkeypatch,
        tmp_path,
        [
            _mcq(
                id="alias-1",
                question=None,
                prompt="Which pattern uses two moving indices?",
                type=None,
                question_type="mcq",
                options=None,
                choices=["Two Pointers", "Sorting"],
                correct_index=None,
                answer_index=0,
                companies=None,
                company="TCS",
            )
        ],
    )

    result = recovery.recover_candidate_bank(backend_root=tmp_path, limit=10, batch_size=500)

    assert result["summary"]["potential"] == 1
    assert result["summary"]["recovered"] == 1
    assert result["summary"]["corrected"] == 1
    assert result["summary"]["human_review_pending"] == 1
    candidate = result["candidates"][0]
    assert candidate["normalization"]["passed"] is True
    assert {item["field"] for item in candidate["normalization"]["corrections"]} >= {
        "question",
        "type",
        "options",
        "correct_index",
        "companies",
    }
    assert candidate["payload"]["question"] == "Which pattern uses two moving indices?"
    assert candidate["payload"]["options"] == ["Two Pointers", "Sorting"]
    assert candidate["payload"]["correct_index"] == 0


def test_global_content_fingerprint_dedupe_keeps_source_occurrences(monkeypatch, tmp_path):
    first = _mcq(id="q-first")
    second = _mcq(id="q-second")
    _install_inventory(monkeypatch, tmp_path, [first, second])

    result = recovery.recover_candidate_bank(backend_root=tmp_path, limit=1, batch_size=500)

    assert result["summary"]["potential"] == 2
    assert result["summary"]["unique_candidates"] == 1
    assert result["summary"]["deduplicated"] == 1
    assert result["summary"]["emitted_candidates"] == 1
    candidate = result["candidates"][0]
    assert len(candidate["source_evidence"]["occurrences"]) == 2
    assert candidate["source_evidence"]["duplicate_count"] == 1


def test_source_trust_claims_are_stripped_or_quarantined(monkeypatch, tmp_path):
    _install_inventory(
        monkeypatch,
        tmp_path,
        [
            _mcq(
                trust_status="TRUSTED",
                serving_status="PUBLISHED",
                is_active=True,
                provenance={"reviewer": "claimed"},
                trust_report={"status": "claimed"},
            )
        ],
    )

    result = recovery.recover_candidate_bank(backend_root=tmp_path, limit=10, batch_size=500)

    candidate = result["candidates"][0]
    assert candidate["trust_status"] == "UNVERIFIED"
    assert candidate["serving_status"] == "QUARANTINED"
    assert candidate["release_eligible"] is False
    assert result["summary"]["release_eligible"] == 0
    assert candidate["payload"]["trust_status"] == "UNVERIFIED"
    assert candidate["payload"]["serving_status"] == "QUARANTINED"
    assert candidate["payload"]["provenance_status"] == "UNVERIFIED"
    assert "trust_report" not in candidate["payload"]
    assert candidate["source_evidence"]["provenance"]["status"] == "UNVERIFIED"


def test_mapping_fields_are_deterministic_and_canonical(monkeypatch, tmp_path):
    _install_inventory(
        monkeypatch,
        tmp_path,
        [_mcq(id="map-1", skill_id="two_pointers", topic="two_pointers")],
    )

    result = recovery.recover_candidate_bank(backend_root=tmp_path, limit=10, batch_size=500)

    candidate = result["candidates"][0]
    mapping = candidate["mapping"]
    assert mapping["domain"] == "dsa"
    assert mapping["canonical_skill_id"] == "dsa.two_pointers"
    assert mapping["concept_id"] == "dsa.two_pointers"
    assert mapping["pattern"] == "two_pointers"
    assert isinstance(mapping["lesson_slug"], str) and mapping["lesson_slug"]
    assert mapping["repair_family"] == "concept_accuracy"
    assert mapping["assessment_family"] == "deterministic_single_choice"
    assert mapping["retention_policy"] == "srs_default"
    assert candidate["canonical_skill_id"] == mapping["canonical_skill_id"]
