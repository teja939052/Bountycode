from copy import deepcopy
from types import SimpleNamespace
import pytest
from scripts.register_review_candidates import build_plan, classify_existing, apply_plan
from app.services.question_release import digest

BANK = "app/data/releases/parametric_review_candidates.json"


def raw():
    return {"id": "fixture", "type": "mcq", "topic": "aptitude", "difficulty": "easy",
            "question": "One plus one?", "options": ["1", "2"], "correct_index": 1,
            "candidate_binding": {"skill_id": "aptitude.quantitative", "version": "v1", "estimated_minutes": 3}}


def test_plan_is_exact_and_deterministic():
    first = raw()
    second = {**raw(), "id": "another"}
    p = build_plan(BANK, [first, second])
    assert p == build_plan(BANK, [second, first])
    assert p["publication_authorized"] is False
    assert p["items"][1]["hash"] == digest(first)
    assert p != build_plan(BANK, [{**first, "question": "Two minus zero?"}, second])


@pytest.mark.parametrize("records", [[], [raw(), raw()], [{**raw(), "serving_status": "PUBLISHED"}],
                                    [{**raw(), "candidate_binding": {}}]])
def test_bad_candidates_rejected(records):
    with pytest.raises(ValueError):
        build_plan(BANK, records)


def test_existing_binding_is_never_replaced():
    item = build_plan(BANK, [raw()])["items"][0]
    row = SimpleNamespace(content_bank=BANK, content_hash=item["hash"], content_version="v1",
                          canonical_skill_id="aptitude.quantitative", estimated_minutes=3,
                          is_active=True, serving_status="UNPUBLISHED", trust_status="UNVERIFIED")
    assert classify_existing(None, BANK, item) == "new"
    assert classify_existing(row, BANK, item) == "existing"
    row.serving_status = "REVOKED"
    with pytest.raises(ValueError):
        classify_existing(row, BANK, item)
    row.serving_status = "UNPUBLISHED"
    row.content_hash = "wrong"
    with pytest.raises(ValueError):
        classify_existing(row, BANK, item)


@pytest.mark.asyncio
async def test_changed_plan_rejected_before_database_import():
    records = [raw()]
    plan = build_plan(BANK, records)
    stale = deepcopy(plan)
    stale["items"][0]["hash"] = "wrong"
    with pytest.raises(ValueError, match="exact candidate"):
        await apply_plan(BANK, records, stale, "review-operator", "fixture registration evidence only")
