"""Bulk staging remains a draft-only operation, even with valid answer keys."""
import hashlib
import json
import pytest

from scripts.stage_parametric_review import build_bank, stage_item, write_initial_bank, load_walkthroughs
from app.services.question_release import digest, resolve_release


def question(qid="bc-param-1", prompt="What is 2 + 3?"):
    return {
        "id": qid, "type": "mcq", "topic": "coding", "difficulty": "easy",
        "question": prompt, "options": ["5", "6", "4"], "correct_index": 0,
        "correct_answer": "5", "explanation": "Add the operands.",
        "hints": ["Start at two."], "assessment_only": False,
        "trust_status": "UNVERIFIED", "serving_status": "UNPUBLISHED",
        "skill_id": "coding.variables", "estimated_minutes": 3,
        "companies": [], "family": "parametric:test",
        "candidate_binding": {"skill_id": "coding.variables", "version": "v1", "estimated_minutes": 3},
    }


def test_stage_preserves_source_and_requires_live_release():
    raw = question()
    candidate = stage_item(raw, raw["family"], "batch_01.json")
    assert candidate["origin"]["source_sha256"] == digest(raw)
    assert candidate["review_state"] == "unverified"
    assert raw["trust_status"] == "UNVERIFIED"
    assert "trust_status" not in candidate
    metadata = {"question_id": raw["id"], "content_hash": digest(candidate),
                "canonical_skill_id": raw["skill_id"], "content_version": "v1",
                "estimated_minutes": 3, "is_active": True,
                "trust_status": "UNVERIFIED", "serving_status": "UNPUBLISHED"}
    assert resolve_release(candidate, metadata) is None
    assert resolve_release(candidate, dict(metadata, trust_status="TRUSTED")) is None
    assert resolve_release(candidate, dict(metadata, trust_status="TRUSTED",
                                            serving_status="PUBLISHED")) is not None


@pytest.mark.parametrize("changes", [
    {"assessment_only": True}, {"companies": ["TCS"]},
    {"skill_id": "invalid"}, {"correct_index": 1}, {"hints": []},
    {"trust_status": "TRUSTED"}, {"cognitive_check": {}},
])
def test_invalid_items_are_rejected(changes):
    raw = {**question(), **changes}
    with pytest.raises(ValueError):
        stage_item(raw, raw["family"], "batch_01.json")


def test_duplicate_intake_detected_and_existing_bank_immutable(tmp_path):
    batch = {"schema_version": 1, "batch": 1, "family": "parametric:test",
             "release_status": "UNVERIFIED_UNPUBLISHED",
             "questions": [question(), question("different-id")]}
    (tmp_path / "batch_01.json").write_text(json.dumps(batch), encoding="utf-8")
    bank, report = build_bank(tmp_path)
    assert report["candidates"] == 1 and report["published"] == 0
    assert len(report["rejected"]) == 1
    path = tmp_path / "review.json"
    path.write_text(json.dumps({"schema_version": 1, "release_status": "UNVERIFIED_UNPUBLISHED", "questions": []}))
    assert write_initial_bank(path, bank)
    assert not write_initial_bank(path, bank)
    with pytest.raises(ValueError):
        write_initial_bank(path, {**bank, "questions": [question("new")]})


def test_walkthrough_requires_matching_source_and_answer(tmp_path):
    raw = question()
    batch = {"batch": 1, "family": raw["family"]}
    source = json.dumps(raw).encode()
    blob = hashlib.sha1(b"blob " + str(len(source)).encode() + b"\x00" + source).hexdigest()
    document = {"schema": 1, "source_blob": blob, "source_batch": 1,
                "family": raw["family"], "release_status": "UNVERIFIED_UNPUBLISHED",
                "items": [{"id": raw["id"], "proposed_practice_walkthrough": {
                    "version": "practice-walkthrough-v1", "review_status": "UNVERIFIED",
                    "answer": "5", "frames": [{"caption": "Add the operands."}]}}]}
    path = tmp_path / "batch_01.json"
    path.write_text(json.dumps(document))
    assert load_walkthroughs(path, source, batch, [raw])[raw["id"]]["answer"] == "5"
    with pytest.raises(ValueError, match="source binding"):
        load_walkthroughs(path, source + b" ", batch, [raw])
    document["items"][0]["proposed_practice_walkthrough"]["answer"] = "6"
    path.write_text(json.dumps(document))
    with pytest.raises(ValueError, match="Invalid walkthrough"):
        load_walkthroughs(path, source, batch, [raw])
