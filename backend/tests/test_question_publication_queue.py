from app.services.question_publication_queue import build_publication_queue


def _candidate(candidate_id="candidate-1", domain="coding"):
    return {
        "candidate_id": candidate_id,
        "domain": domain,
        "record_sha256": "record-sha",
        "source_payload_sha256": "source-sha",
        "source_bank_path": "coding.json",
        "trust_status": "UNVERIFIED",
        "serving_status": "QUARANTINED",
        "payload": {"id": "q-1", "type": "coding", "question": "secret prompt", "correct_answer": "secret"},
    }


def test_queue_is_identity_only_and_never_publishes():
    artifact = build_publication_queue(
        [_candidate()],
        content_artifact={"records": [{"candidate_id": "candidate-1", "record_state": "BLOCKED", "human_review_required": True}]},
        visual_artifact={"records": [{"candidate_id": "candidate-1", "status": "QUESTION_BOUND_VERIFIED"}]},
        compiler_artifact={"records": [{"candidate_id": "candidate-1", "status": "passed"}]},
        expected_count=1,
    )
    row = artifact["records"][0]
    assert artifact["summary"]["release_eligible"] == 0
    assert row["publication_status"] == "BLOCKED"
    assert "secret" not in str(artifact)
    assert artifact["policy"]["private_tests_emitted"] is False


def test_non_coding_question_still_requires_human_review():
    candidate = _candidate(domain="aptitude")
    candidate["payload"] = {"id": "q-2", "type": "mcq", "question": "visible"}
    artifact = build_publication_queue(
        [candidate],
        content_artifact={"records": [{"candidate_id": "candidate-1", "record_state": "REVIEW_REQUIRED", "human_review_required": True}]},
        visual_artifact={"records": [{"candidate_id": "candidate-1", "status": "QUESTION_BOUND_VERIFIED"}]},
        compiler_artifact=None,
        expected_count=1,
    )
    assert artifact["records"][0]["publication_status"] == "HUMAN_REVIEW_REQUIRED"
    assert artifact["records"][0]["evidence"]["compiler"] == "not_applicable"
