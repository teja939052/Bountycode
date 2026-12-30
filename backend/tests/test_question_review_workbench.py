from __future__ import annotations

import json

import pytest

from app.services import question_review_workbench as workbench


def _candidate() -> dict:
    return {
        "candidate_id": "question-candidate:review-001",
        "domain": "coding",
        "trust_status": "UNVERIFIED",
        "serving_status": "QUARANTINED",
        "source_candidate_identity": {
            "canonical_skill_id": "dsa.arrays",
            "company_ids": ["tcs"],
            "concept_id": "arrays",
            "lesson_slug": "arrays-intro",
        },
        "payload": {
            "id": "review-001",
            "type": "coding",
            "question": "Return the maximum value in the list.",
            "options": ["Scan once", "Sort first", "Use a database", "Return zero"],
            "hints": ["Track the best value seen so far.", "Update it when a larger value appears."],
            "explanation": "A single pass maintains the largest value encountered so far.",
            "correct_answer": "Scan once",
            "correct_index": 0,
            "solution": {"python": "PRIVATE_SOLUTION_CODE"},
            "test_cases": [{"input": "[3, 1]", "expected_output": "VISIBLE_EXPECTED_4"}],
            "hidden_testcases": [{"input": "[9, 2]", "expected_output": "PRIVATE_EXPECTED_11"}],
            "visual": {
                "engine": "array_scan",
                "status": "available",
                "step_count": 3,
                "request": {"input_data": {"expected_output": "DO_NOT_LEAK"}},
            },
            "skill": "dsa.arrays",
            "concept_id": "arrays",
            "pattern": "linear_scan",
            "lesson_slug": "arrays-intro",
        },
    }


def _install_bank(monkeypatch: pytest.MonkeyPatch) -> dict:
    candidate = _candidate()
    monkeypatch.setattr(
        workbench,
        "load_materialized_candidates",
        lambda root=None: ({"bank_version": "question-correction-bank.test"}, [candidate]),
    )
    return candidate


def test_preview_redacts_sensitive_fields_and_keeps_counts(monkeypatch: pytest.MonkeyPatch) -> None:
    candidate = _install_bank(monkeypatch)

    preview = workbench.get_review_preview(candidate["candidate_id"], root=".")
    serialized = json.dumps(preview, sort_keys=True)

    assert preview["statement"] == candidate["payload"]["question"]
    assert preview["options"] == candidate["payload"]["options"]
    assert preview["hints"] == candidate["payload"]["hints"]
    assert preview["test_case_counts"] == {"visible": 1, "hidden": 1, "total": 2}
    assert preview["visual_summary"]["engine"] == "array_scan"
    assert preview["mappings"]["canonical_skill_id"] == "dsa.arrays"
    assert preview["policy"]["private_tests_included"] is False

    for secret in (
        "correct_answer",
        "correct_index",
        "PRIVATE_SOLUTION_CODE",
        "VISIBLE_EXPECTED_4",
        "PRIVATE_EXPECTED_11",
        "DO_NOT_LEAK",
    ):
        assert secret not in serialized


@pytest.mark.parametrize("decision", ["approve", "reject"])
def test_hash_mismatch_rejected_for_approve_and_reject(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
    decision: str,
) -> None:
    candidate = _install_bank(monkeypatch)

    with pytest.raises(workbench.PayloadHashMismatchError):
        workbench.record_review_decision(
            candidate["candidate_id"],
            payload_sha256="0" * 64,
            decision=decision,
            reviewer_id="reviewer-1",
            notes="Not acceptable." if decision == "reject" else None,
            root=tmp_path,
        )


def test_approve_reject_and_duplicate_are_append_only(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    candidate = _install_bank(monkeypatch)
    payload_hash = workbench.compute_payload_sha256(candidate["payload"])
    artifact = tmp_path / "docs/research/question_content_production_v1/review_decisions.json"

    approved = workbench.record_review_decision(
        candidate["candidate_id"],
        payload_sha256=payload_hash,
        decision="approve",
        reviewer_id="reviewer-approve",
        notes=None,
        root=tmp_path,
    )
    duplicate = workbench.record_review_decision(
        candidate["candidate_id"],
        payload_sha256=payload_hash,
        decision="approve",
        reviewer_id="reviewer-approve",
        notes=None,
        root=tmp_path,
    )
    rejected = workbench.record_review_decision(
        candidate["candidate_id"],
        payload_sha256=payload_hash,
        decision="reject",
        reviewer_id="reviewer-reject",
        notes="Explanation needs an independent correctness review.",
        root=tmp_path,
    )

    stored = json.loads(artifact.read_text(encoding="utf-8"))
    assert approved["appended"] is True
    assert approved["promotion_performed"] is False
    assert duplicate["duplicate"] is True
    assert duplicate["appended"] is False
    assert rejected["decision"]["decision"] == "reject"
    assert rejected["decision"]["notes"]
    assert len(stored["decisions"]) == 2
    assert all(row["trust_state_mutated"] is False for row in stored["decisions"])
    assert all(row["promotion_performed"] is False for row in stored["decisions"])


def test_reject_requires_notes_and_system_reviewer_is_blocked(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    candidate = _install_bank(monkeypatch)
    payload_hash = workbench.compute_payload_sha256(candidate["payload"])

    with pytest.raises(workbench.ReviewWorkbenchError, match="notes"):
        workbench.record_review_decision(
            candidate["candidate_id"],
            payload_sha256=payload_hash,
            decision="reject",
            reviewer_id="reviewer-1",
            notes=None,
            root=tmp_path,
        )
    with pytest.raises(workbench.ReviewWorkbenchError, match="real non-system"):
        workbench.validate_review_decision(
            candidate["candidate_id"],
            payload_sha256=payload_hash,
            decision="approve",
            reviewer_id="system",
            root=tmp_path,
        )


def test_stable_workbench_and_candidate_api_are_bounded_and_safe(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    candidate = _install_bank(monkeypatch)

    page = workbench.load_workbench(root=tmp_path, limit=1, offset=0, domain="coding")
    single = workbench.get_review_candidate(candidate["candidate_id"], root=tmp_path)

    assert page["pagination"] == {
        "total": 1,
        "offset": 0,
        "limit": 1,
        "returned": 1,
        "has_more": False,
    }
    assert page["records"][0] == single
    assert page["policy"]["payloads_included"] is False
