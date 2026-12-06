"""Exact initial candidate answers; this is an automated check, not release authorization."""
import json
from pathlib import Path
import pytest
from app.services.question_release import normalize_question

ROOT=Path(__file__).resolve().parents[1]/"app"/"data"/"releases"
EXPECTED={
    "bc-launch-vars-practice-reassign": "9",
    "bc-launch-vars-practice-copy": "6",
    "bc-launch-vars-check-literal": "14",
    "bc-launch-vars-check-target": "2 2",
    "bc-launch-vars-check-update": "9",
    "bc-launch-vars-check-dependent": "14 7",
    "bc-launch-vars-check-swap": "9 4",
    "bc-launch-vars-check-independent": "7 8 7",
    "bc-launch-vars-check-lost-value": "5 5",
    "bc-launch-vars-check-accumulator": "7",
    "bc-launch-vars-check-retest": "-9",
    "bc-launch-vars-check-delayed": "11 2",
    "QA-451": "1200",
    "LR-351": "9360",
    "VA-201": "communicating"
}
def test_initial_review_candidate_keys():
    questions=[]
    for name in ("foundation_review_candidates.json","company_bank_candidates.json"):
        questions.extend(json.loads((ROOT/name).read_text(encoding="utf8"))["questions"])
    assert len({q["id"] for q in questions})==len(questions)==len(EXPECTED)
    for raw in questions:
        q=normalize_question(raw)
        assert q["options"][q["correct_index"]]==EXPECTED[q["id"]]
        assert raw["review_state"]=="unverified"
        assert len(raw["hints"])>=2
