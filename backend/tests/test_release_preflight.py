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


def test_visual_inventory_is_structural_not_release_evidence():
    frame = {"layout":"array", "caption":"Initial state", "cells":[{"label":"x", "value":"3"}]}
    q = mcq(assessment_only=False, hints=["Add one"],
            practice_visuals={"version":"practice-visual-v1","review_status":"HUMAN_REVIEWED",
                              "neutral":frame,"hints":[None],"solution":None},
            practice_walkthrough={"version":"practice-walkthrough-v1","review_status":"HUMAN_REVIEWED",
                                  "title":"Example","answer":"4","frames":[frame,frame],"complexity":None})
    row = scan_bank("fixture",[q])["items"][0]
    assert row["explicit_formative_single"] is True
    assert row["nonempty_hints"] is True and row["public_option_count_supported"] is True
    assert row["valid_neutral_visual_metadata"] is True
    assert row["valid_guided_solution_metadata"] is False
    assert row["valid_walkthrough_metadata"] is True
    assert row["publication_authorized"] is False
    q["practice_walkthrough"]["answer"] = "3"
    assert scan_bank("fixture",[q])["items"][0]["valid_walkthrough_metadata"] is False
    q["assessment_only"] = True
    assert scan_bank("fixture",[q])["items"][0]["explicit_formative_single"] is False


def test_archive_worklist_keeps_exact_pending_bindings_even_for_invalid_records():
    from app.services.question_release import digest
    good = mcq(assessment_only=False)
    invalid = mcq(id="bad", correct_index=99, question="private statement")
    packet = scan_bank("archive",[good,invalid],archive_review=True)
    for raw,row in zip([good,invalid],packet["items"]):
        assert row["review_source_sha256"] == digest(raw)
        assert row["review_decision"] == "PENDING"
        assert row["reviewer"] is None and row["review_evidence"] is None
        assert row["publication_authorized"] is False
        assert "correct_index" not in row and "question" not in row
    assert packet["items"][0]["assessment_scope"] == "formative"
    assert packet["items"][1]["assessment_scope"] == "UNDECIDED"
    assert "error" in packet["items"][1] and "hash" not in packet["items"][1]
