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


def visual_fixture():
    sources = fixture()
    q, _, name = sources["fixture-1"]
    q["hints"] = ["Start with the first value."]
    neutral = {"layout":"array","caption":"Given value","cells":[{"label":"x","value":"1"}]}
    final = {"layout":"array","caption":"After addition","cells":[{"label":"x","value":"2"}]}
    q["proposed_practice_visuals"] = {"version":"practice-visual-v1","review_status":"UNVERIFIED",
        "neutral":neutral,"hints":[neutral],"solution":None}
    walk = {"version":"practice-walkthrough-v1","review_status":"UNVERIFIED","title":"Addition",
        "answer":"2","frames":[neutral,final],"complexity":None}
    sources["fixture-1"] = (q,walk,name)
    return sources


def test_visual_review_requires_separate_source_bound_decision_and_evidence():
    from app.services.practice_visuals import practice_visuals
    from app.services.practice_walkthrough import practice_review
    from types import SimpleNamespace
    sources = visual_fixture()
    q = sources["fixture-1"][0]
    review = approved(sources)
    assert "practice_visuals" not in stage(sources,review)["questions"][0]
    row = review["items"][0]
    row.update(visual_decision="APPROVED_FRAMES",walkthrough_decision="APPROVED")
    with pytest.raises(ValueError,match="visual"):
        stage(sources,review)
    row.update(visual_evidence="fixture visual evidence",walkthrough_evidence="fixture walkthrough evidence")
    staged = stage(sources,review)["questions"][0]
    assert staged["origin"]["visual_sha256"] == digest(q["proposed_practice_visuals"])
    assert staged["practice_visuals"]["solution"] is None
    assert staged["review_state"] == "unverified"
    metadata = {"question_id":staged["id"],"content_hash":digest(staged),"canonical_skill_id":q["skill_id"],
        "content_version":"v1","estimated_minutes":3,"is_active":True,"trust_status":"UNVERIFIED","serving_status":"UNPUBLISHED"}
    assert resolve_release(staged,metadata) is None
    released = resolve_release(staged,{**metadata,"trust_status":"TRUSTED","serving_status":"PUBLISHED"})
    assert practice_visuals(released,hints_used=0,answered=False) == {"neutral":q["proposed_practice_visuals"]["neutral"],"hints":[]}
    assert len(practice_visuals(released,hints_used=1,answered=False)["hints"]) == 1
    session = SimpleNamespace(completed=False,content_version="v1",step_results={})
    assert practice_review(released,session) is None
    session.completed = True
    session.step_results = {"submission":{"operation_id":"fixture","option_id":"0"},
        "verdict":{"status":"accepted","correct":False}}
    assert practice_review(released,session)["walkthrough"]["execution_verified"] is False
    assert q["proposed_practice_visuals"]["review_status"] == "UNVERIFIED"


def test_invalid_guided_lab_can_only_be_excluded_with_explicit_frame_review():
    sources = visual_fixture()
    sources["fixture-1"][0]["proposed_practice_visuals"]["solution"] = {"invalid":True}
    review = approved(sources)
    row = review["items"][0]
    assert row["visual_frames_valid"] and not row["guided_lab_valid"]
    row.update(visual_decision="APPROVED_FULL",visual_evidence="fixture")
    with pytest.raises(ValueError,match="visual contract"):
        stage(sources,review)
    row["visual_decision"] = "APPROVED_FRAMES"
    assert stage(sources,review)["questions"][0]["practice_visuals"]["solution"] is None
    row["visual_sha256"] = "stale"
    with pytest.raises(ValueError,match="Stale"):
        stage(sources,review)


def test_actual_intake_review_packet_is_complete_without_promotion():
    from scripts.parametric_review_handoff import read_sources
    rejected = []
    sources = read_sources(rejected=rejected)
    report = packet(sources,rejected)
    assert len(report["items"]) == 4969
    assert len(report["quarantined"]) == 1
    assert report["quarantined"][0]["id"] == "bc-g20-param-java-builder-delete-insert-012"
    assert sum(r["visual_frames_valid"] for r in report["items"]) == 4969
    assert sum(r["walkthrough_valid"] for r in report["items"]) == 4969
    assert sum(r["guided_lab_valid"] for r in report["items"]) == 4849
    assert sum(r["guided_lab_mode"] == "single_worked_case" for r in report["items"]) == 1129
    assert all(r["visual_decision"] == r["decision"] == r["walkthrough_decision"] == "PENDING" for r in report["items"])
    assert stage(sources,report)["questions"] == []
