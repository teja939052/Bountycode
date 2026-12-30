"""Behavioral tests for the review-only release-readiness evaluator."""

from __future__ import annotations

import hashlib
import json

import app.services.question_release_readiness as readiness


def _payload_digest(payload: dict) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _candidate() -> dict:
    payload = {
        "id": "release-fixture-001",
        "type": "aptitude",
        "question": "A train travels 120 kilometres in two hours. What is its average speed?",
        "topic": "speed_distance",
        "difficulty": "easy",
        "options": ["40 km/h", "60 km/h", "80 km/h", "120 km/h"],
        "correct_index": 1,
        "correct_answer": "60 km/h",
        "explanation": "Average speed is total distance divided by total time, so divide 120 by 2.",
        "hints": [
            "Identify the total distance and total time in the statement.",
            "Use the relationship average speed equals distance divided by time.",
        ],
        "companies": ["tcs"],
        "estimated_minutes": 4,
    }
    return {
        "candidate_id": "question-candidate:release-fixture-001",
        "fingerprint": "release-fixture-fingerprint",
        "domain": "aptitude",
        "canonical_skill_id": "aptitude.quantitative",
        "mapping": {
            "canonical_skill_id": "aptitude.quantitative",
            "domain": "aptitude",
            "concept_id": "speed_distance",
            "pattern": "speed_distance",
            "lesson_slug": "number_systems",
            "assessment_family": "aptitude-speed-distance-independent",
            "assessment_id": "sde_intern_mock_oa",
        },
        "lesson_slug": "number_systems",
        "record_sha256": "fixture-record-sha256",
        "source_payload_sha256": "fixture-source-payload-sha256",
        "source_evidence": {
            "record": {
                "path": "app/data/fixture.json",
                "record_index": 0,
                "source_file_sha256": "fixture-source-file-sha256",
            },
            "provenance": {"status": "UNVERIFIED", "promotion_allowed": False},
        },
        "payload": payload,
        "execution_validation": {
            "status": "passed",
            "independent_correctness_verified": True,
            "content_sha256": _payload_digest(payload),
            "cases_checked": 1,
            "cases_passed": 1,
            "case_results": [{"index": 1, "status": "passed", "visibility": "visible"}],
        },
    }


def test_content_bound_evidence_can_reach_automated_checked_without_serving(monkeypatch):
    monkeypatch.setattr(
        readiness,
        "bind_question_visualization",
        lambda candidate: {
            "available": True,
            "engine": "question_math",
            "experience_id": "aptitude.speed_distance",
            "trace_kind": "deterministic_math",
            "steps": [{"step": 1, "kind": "formula", "state": "visible"}],
            "provenance": {"execution_verified": True, "trace_kind": "deterministic_math"},
        },
    )

    record = readiness.evaluate_candidate(_candidate(), bank_path="fixture.json")

    assert record["status"] == "AUTOMATED_CHECKED"
    assert record["trust_status"] == "AUTOMATED_CHECKED"
    assert record["serving_status"] == "QUARANTINED"
    assert record["release_eligible"] is False
    assert record["promotion_allowed"] is False
    assert all(record["gates"][name]["passed"] for name in ("structural", "execution", "visual", "mapping", "compiler"))
    assert "payload" not in record


def test_digest_mismatch_is_quarantined_even_when_execution_says_passed(monkeypatch):
    monkeypatch.setattr(
        readiness,
        "bind_question_visualization",
        lambda candidate: {
            "available": True,
            "engine": "question_math",
            "steps": [{"step": 1}],
            "provenance": {"execution_verified": True},
        },
    )
    candidate = _candidate()
    candidate["execution_validation"]["content_sha256"] = "stale-content"

    record = readiness.evaluate_candidate(candidate, bank_path="fixture.json")

    assert record["status"] == "UNVERIFIED"
    assert record["serving_status"] == "QUARANTINED"
    assert "execution" in record["remediation"]["failed_gates"]
    assert "content_digest_mismatch" in record["remediation"]["reason_codes"]


def test_independent_verifier_envelope_is_accepted_when_content_bound(monkeypatch):
    monkeypatch.setattr(
        readiness,
        "bind_question_visualization",
        lambda candidate: {
            "available": True,
            "engine": "question_math",
            "steps": [{"step": 1}],
            "provenance": {"execution_verified": True},
        },
    )
    candidate = _candidate()
    candidate.pop("execution_validation")
    candidate["payload"]["question"] = "What is 50% of 600?"
    candidate["payload"]["options"] = ["250", "300", "350", "400"]
    candidate["payload"]["correct_index"] = 1
    candidate["payload"]["correct_answer"] = "300"
    external = {
        "candidate_id": candidate["candidate_id"],
        "payload_sha256": _payload_digest(candidate["payload"]),
        "status": "passed",
        "independent_correctness_verified": True,
        "cases_checked": 1,
        "cases_passed": 1,
        "case_results": [{"status": "passed"}],
    }

    record = readiness.evaluate_candidate(candidate, bank_path="fixture.json", external_evidence=external)

    assert record["gates"]["execution"]["passed"] is True
    assert record["evidence"]["selected_execution"] is True


def test_full_materialized_bank_is_processed_without_promotion():
    artifact = readiness.process_materialized_bank()
    summary = artifact["summary"]

    assert artifact["artifact_version"] == "question-release-readiness-artifact.v1"
    assert summary["processed"] == 10_000
    assert summary["automated_checked"] == 0
    assert summary["unverified"] == 10_000
    assert summary["quarantined"] == 10_000
    assert summary["provenance_preserved"] == 10_000
    assert summary["release_eligible"] == 0
    assert summary["promotion_allowed"] == 0
    assert artifact["policy"]["payloads_emitted"] is False
    assert artifact["policy"]["answers_emitted"] is False
    assert artifact["policy"]["private_tests_emitted"] is False
    assert len(artifact["records"]) == 10_000
    assert all(record["serving_status"] == "QUARANTINED" for record in artifact["records"])
    assert all(record["trust_status"] == "UNVERIFIED" for record in artifact["records"])
    assert set(artifact["remediation_queues"]["by_gate"]) == {
        "compiler",
        "execution",
        "mapping",
        "structural",
    }
    assert artifact["summary"]["gate_counts"]["visual"] == {"pass": 10_000}


def test_external_legacy_certification_without_digest_is_not_accepted():
    evidence = readiness.load_compiler_evidence("docs/research/question_execution_certification_v1.json")
    assert evidence
    candidate = _candidate()
    candidate.pop("execution_validation")
    candidate["candidate_id"] = next(iter(evidence))
    candidate["payload"]["id"] = evidence[candidate["candidate_id"]].get("question_id") or candidate["payload"]["id"]
    candidate["domain"] = "coding"
    candidate["payload"]["type"] = "coding"
    result = readiness.evaluate_candidate(
        candidate,
        bank_path="fixture.json",
        external_evidence=evidence[candidate["candidate_id"]],
    )
    assert result["status"] == "UNVERIFIED"
    assert result["serving_status"] == "QUARANTINED"
    assert "evidence_not_bound_to_current_content" in result["remediation"]["reason_codes"]


def test_outdated_and_forged_v2_oracles_cannot_pass_execution_gate():
    from app.services.question_independent_verifier import verify_independent_answer
    candidate = _candidate()
    candidate["payload"]["question"] = "What is 50% of 600?"
    candidate["payload"]["options"] = ["250", "300", "350", "400"]
    candidate["payload"]["correct_index"] = 1
    candidate["payload"]["correct_answer"] = "300"
    genuine = verify_independent_answer(candidate)
    digest = _payload_digest(candidate["payload"])
    accepted, _ = readiness._select_passing_evidence(candidate, [genuine], digest)
    assert accepted == genuine
    outdated = {**genuine, "verifier_version": "question-independent-verifier.v1"}
    accepted, reasons = readiness._select_passing_evidence(candidate, [outdated], digest)
    assert accepted is None and "outdated_independent_verifier" in reasons
    forged = {**genuine, "case_results": [{"kind": "fake", "status": "passed"}]}
    accepted, reasons = readiness._select_passing_evidence(candidate, [forged], digest)
    assert accepted is None and "independent_evidence_replay_mismatch" in reasons


def test_bank_curriculum_overlap_blocks_mapping_even_with_other_mapping_metadata(monkeypatch):
    monkeypatch.setattr(readiness, "bind_question_visualization", lambda candidate: {
        "available": True, "engine": "fixture", "steps": [{"step": 1}],
    })
    record = readiness.evaluate_candidate(
        _candidate(), bank_path="fixture.json",
        curriculum_alignment={"blocked": True, "group": "aptitude", "purpose": "private_independent",
                              "depth": "D2", "issues": ["formative_private_independent_overlap"]},
    )
    assert record["gates"]["mapping"]["passed"] is False
    assert "formative_private_independent_overlap" in record["gates"]["mapping"]["missing"]
    assert record["trust_status"] == "UNVERIFIED"
