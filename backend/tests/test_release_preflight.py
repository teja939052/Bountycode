from scripts.release_preflight import scan_bank


def mcq(**overrides):
    return {"id": "q1", "type": "mcq", "question": "Which number equals 2 + 2?",
            "topic": "arithmetic", "difficulty": "easy", "options": ["3", "4"],
            "correct_index": 1, "skill_id": "coding.variables", "estimated_minutes": 2, **overrides}


def test_legacy_verified_label_does_not_authorize_release():
    r = scan_bank("fixture", [mcq(trust_status="verified")])["items"][0]
    assert len(r["hash"]) == 64
    assert r["publication_authorized"] is False
    assert r["canonical_skill"] == "coding.variables"
    assert "independent review and explicit release authorization required" in r["blockers"]


def test_preflight_flags_missing_identity_and_minutes():
    r = scan_bank("fixture", [mcq(skill_id="unknown.variables", estimated_minutes=None)])["items"][0]
    assert r["canonical_skill"] is None
    assert r["estimated_minutes"] is None
    assert len(r["blockers"]) == 4


def test_duplicate_and_bad_answer_are_not_hash_bound_candidates():
    r = scan_bank("fixture", [mcq(), mcq(), mcq(id="q2", correct_index=9)])["items"]
    assert all("error" in row and "hash" not in row for row in r)


def test_reserved_source_family_metadata_never_grants_review_or_publication():
    missing = scan_bank("fixture", [mcq(assessment_only=True)])["items"][0]
    assert "reviewed family mapping required for independent publication" in missing["blockers"]
    assert missing["family_metadata_status"] == "absent"
    declared = scan_bank("fixture", [mcq(assessment_only=True, cognitive_mapping={
        "review_status": "HUMAN_REVIEWED", "version": "fixture-v1", "family": "test-family",
        "components": ["coding.variables.assignment"]})])["items"][0]
    assert declared["family_metadata_status"] == "source_review_label_and_shape_valid"
    assert declared["declared_family"] == "test-family"
    assert not declared["publication_authorized"]
