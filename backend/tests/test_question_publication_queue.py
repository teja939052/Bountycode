from app.services.question_publication_queue import build_publication_queue


def _candidate(candidate_id="candidate-1", domain="coding"):
    if domain == "aptitude":
        mapping = {
            "canonical_skill_id": "aptitude.quantitative",
            "concept_id": "aptitude.quantitative",
            "pattern": "quantitative",
            "lesson_slug": "number_systems",
            "assessment_id": "sde_intern_mock_oa",
        }
    else:
        mapping = {
            "canonical_skill_id": "coding.variables",
            "concept_id": "coding.variables",
            "pattern": "variables",
            "lesson_slug": "variables_state",
            "assessment_id": "sde_intern_mock_oa",
        }
    return {
        "candidate_id": candidate_id,
        "domain": domain,
        "record_sha256": "record-sha",
        "source_payload_sha256": "source-sha",
        "source_bank_path": "coding.json",
        "trust_status": "UNVERIFIED",
        "serving_status": "QUARANTINED",
        "mapping": mapping,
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


def test_queue_is_sorted_by_release_distance_then_domain_without_promoting():
    near = _candidate("candidate-near", domain="coding")
    near["payload"] = {"id": "q-near", "type": "coding", "question": "visible"}
    repair = _candidate("candidate-repair", domain="aptitude")
    repair["payload"] = {"id": "q-repair", "type": "mcq", "question": "visible"}
    artifact = build_publication_queue(
        [repair, near],
        content_artifact={
            "records": [
                {"candidate_id": "candidate-near", "record_state": "REVIEW_REQUIRED", "human_review_required": True},
                {"candidate_id": "candidate-repair", "record_state": "BLOCKED", "human_review_required": True},
            ]
        },
        visual_artifact={
            "records": [
                {"candidate_id": "candidate-near", "status": "QUESTION_BOUND_VERIFIED"},
                {"candidate_id": "candidate-repair", "status": "unavailable"},
            ]
        },
        compiler_artifact={"records": [{"candidate_id": "candidate-near", "status": "passed"}]},
        expected_count=2,
    )
    assert [row["candidate_id"] for row in artifact["records"]] == ["candidate-near", "candidate-repair"]
    assert artifact["summary"]["ordered_for_review"] is True
    assert artifact["summary"]["release_eligible"] == 0
    assert all(row["publication_status"] != "PUBLISHED" for row in artifact["records"])
