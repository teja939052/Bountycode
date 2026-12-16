"""Validate candidate identity and non-public boundaries; not independent review."""
import json
from pathlib import Path
from app.services.question_release import digest, normalize_question, resolve_release
from app.services.skill_taxonomy import is_canonical
from app.services.cognitive_evidence import mapping_snapshot

ROOT = Path(__file__).resolve().parents[1]

def test_golden_candidates_are_distinct_unreviewed_reserved_items():
    items = json.loads((ROOT/"app/data/releases/golden20_review_candidates.json").read_text())["questions"]
    assert len(items) == 38
    assert len({q["id"] for q in items}) == len(items)
    assert len({q["question"] for q in items}) == len(items)
    assert len({q["family"] for q in items}) == len(items)
    assert len({q["skill_id"] for q in items}) == 18
    for q in items:
        assert is_canonical(q["skill_id"])
        assert q["assessment_only"] is True
        assert q["review_state"] == "unverified"
        assert "cognitive_mapping" not in q and mapping_snapshot(q) is None
        assert "cognitive_check" not in q and "cognitive_protocol" not in q
        assert normalize_question(q)["format"] == "single"
        assert resolve_release(q, {"question_id":q["id"],"trust_status":"UNVERIFIED",
          "serving_status":"UNPUBLISHED","is_active":True,"content_hash":digest(q)}) is None


def test_candidate_option_integrity_and_proposed_bindings():
    """Structural validation only; answer correctness still needs independent review."""
    items = json.loads((ROOT/"app/data/releases/golden20_review_candidates.json").read_text())["questions"]
    intake = ROOT/"app/data/intake/cresnel_v1"
    lessons = {
        row["base_lesson_id"]
        for filename in ("batch_001_java.json", "batch_002_golden_cross_domain.json")
        for row in json.loads((intake/filename).read_text())["lessons"]
    }
    assert len({" ".join(q["question"].split()).casefold() for q in items}) == len(items)
    for q in items:
        options = q["options"]
        assert isinstance(options, list) and 2 <= len(options) <= 6
        assert all(isinstance(o, str) and o.strip() for o in options)
        assert len({" ".join(o.split()).casefold() for o in options}) == len(options)
        assert type(q["correct_index"]) is int and 0 <= q["correct_index"] < len(options)
        assert isinstance(q["explanation"], str) and q["explanation"].strip()
        assert q["proposed_lesson_id"] in lessons
        assert q["candidate_binding"]["skill_id"] == q["skill_id"]
        assert q["proposed_mapping"]["family"] == q["family"]
        assert q["proposed_mapping"]["review_status"] == "UNREVIEWED"
