"""Review handoff must not turn a generated draft into a released question."""
from copy import deepcopy
import pytest

from scripts.parametric_review_handoff import packet, stage
from app.services.question_release import digest, resolve_release


def fixture():
    q = {"id": "fixture-1", "type": "mcq", "topic": "aptitude",
         "difficulty": "easy", "question": "One plus one?",
         "options": ["1", "2"], "correct_index": 1, "correct_answer": "2",
         "assessment_only": False, "companies": [], "family": "parametric:fixture",
         "trust_status": "UNVERIFIED", "serving_status": "UNPUBLISHED",
         "skill_id": "aptitude.quantitative", "estimated_minutes": 3,
         "candidate_binding": {"skill_id": "aptitude.quantitative",
                               "version": "v1", "estimated_minutes": 3}}
    return {q["id"]: (q, None, "batch_01.json")}


def approved(sources):
    review = packet(sources)
    review["items"][0].update(decision="APPROVED", reviewer="fixture-reviewer",
                              reviewed_at="fixture-date", review_evidence="fixture-evidence")
    return review


def test_pending_never_stages():
    sources = fixture()
    assert stage(sources, packet(sources))["questions"] == []


def test_review_handoff_requires_evidence_and_exact_hash():
    sources = fixture()
    for patch in ({"source_sha256": "wrong"}, {"reviewer": None},
                  {"walkthrough_decision": "APPROVED"}, {"family": "other"}):
        review = approved(sources)
        review["items"][0].update(patch)
        with pytest.raises(ValueError):
            stage(sources, review)


def test_staged_record_still_requires_db_release_and_raw_stays_quarantined():
    sources = fixture()
    original = deepcopy(sources["fixture-1"][0])
    staged = stage(sources, approved(sources))["questions"][0]
    assert sources["fixture-1"][0] == original
    assert staged["origin"]["source_sha256"] == digest(original)
    assert staged["origin"]["source_trust_status"] == "UNVERIFIED"
    assert staged["review_state"] == "unverified"
    metadata = {"question_id": staged["id"], "trust_status": "UNVERIFIED",
                "serving_status": "UNPUBLISHED", "is_active": True,
                "content_hash": digest(staged), "content_version": "v1",
                "canonical_skill_id": "aptitude.quantitative", "estimated_minutes": 3}
    assert resolve_release(staged, metadata) is None
    # Synthetic metadata tests the existing boundary, not a live release.
    final = {**metadata, "trust_status": "TRUSTED", "serving_status": "PUBLISHED"}
    assert resolve_release(staged, final) is not None
    assert resolve_release(original, {**final, "content_hash": digest(original)}) is None


def test_duplicate_decision_fails_closed():
    sources = fixture()
    review = approved(sources)
    review["items"].append(deepcopy(review["items"][0]))
    with pytest.raises(ValueError):
        stage(sources, review)
