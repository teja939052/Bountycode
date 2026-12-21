from copy import deepcopy
from types import SimpleNamespace
import pytest
from scripts.register_review_candidates import build_plan, build_eligible_plan, classify_existing, apply_plan, read_bank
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

def test_explicit_partial_plan_pins_excluded_sources_and_rejects_all_duplicate_aliases():
    good=raw()
    alias={**raw(),"id":"repeated"}
    invalid={**raw(),"id":"invalid","options":["1","1"]}
    records=[good,alias,{**alias,"question":"Different wording?"},invalid]
    with pytest.raises(ValueError):build_plan(BANK,records)
    plan=build_eligible_plan(BANK,records)
    assert plan["source_count"]==4 and plan["source_sha256"]==digest(records)
    assert [row["id"] for row in plan["items"]]==["fixture"]
    assert [(row["id"],row["reason"]) for row in plan["excluded"]]==[
        ("repeated","Duplicate candidate ID"),("repeated","Duplicate candidate ID"),("invalid","duplicate option text")]
    assert plan["excluded"][2]["hash"]==digest(invalid)
    assert plan["publication_authorized"] is False
    assert plan!=build_eligible_plan(BANK,[*records[:-1],{**invalid,"question":"Changed malformed item"}])
    with pytest.raises(ValueError,match="No structurally registrable"):
        build_eligible_plan(BANK,[alias,alias,invalid])

def test_real_assessment_bank_has_one_explicit_exclusion_without_publishing():
    bank="app/data/releases/concept_interview_candidates.json"
    records=read_bank(bank)
    with pytest.raises(ValueError,match="duplicate option text"):build_plan(bank,records)
    plan=build_eligible_plan(bank,records)
    assert plan["source_count"]==856 and len(plan["items"])==855
    assert [(r["id"],r["reason"]) for r in plan["excluded"]]==[
        ("concept.interview.expand.sql.020.v1","duplicate option text")]
    assert not plan["publication_authorized"]
    assert len({r["id"] for r in plan["items"]})==855

@pytest.mark.asyncio
async def test_partial_plan_rejects_changed_excluded_row_before_database_access():
    records=[raw(),{**raw(),"id":"bad","options":["a","a"]}]
    plan=build_eligible_plan(BANK,records)
    changed=[records[0],{**records[1],"question":"Changed"}]
    with pytest.raises(ValueError,match="exact candidate"):
        await apply_plan(BANK,changed,plan,"review-operator","fixture registration evidence only")

@pytest.mark.asyncio
async def test_partial_apply_writes_only_unverified_metadata_and_audit(monkeypatch):
    from unittest.mock import AsyncMock,MagicMock
    from app import database
    from app.models.content import QuestionMetadata,TrustRecord
    records=[raw(),{**raw(),"id":"bad","options":["a","a"]},{**raw(),"id":["not-a-string"]}]
    plan=build_eligible_plan(BANK,records)
    assert len(plan["excluded"]) == 2
    def result(rows):
        return SimpleNamespace(scalars=lambda:SimpleNamespace(all=lambda:rows))
    session=SimpleNamespace(execute=AsyncMock(side_effect=[result(["aptitude.quantitative"]),result([])]),
                            add=MagicMock(),flush=AsyncMock(),commit=AsyncMock())
    cm=AsyncMock()
    cm.__aenter__.return_value=session
    monkeypatch.setattr(database,"get_session_factory",lambda:lambda:cm)
    outcome=await apply_plan(BANK,records,plan,"review-operator","fixture registration evidence only")
    assert outcome["registered"]==1 and outcome["publication_authorized"] is False
    metadata,audit=[call.args[0] for call in session.add.call_args_list]
    assert isinstance(metadata,QuestionMetadata) and metadata.question_id=="fixture"
    assert metadata.trust_status=="UNVERIFIED" and metadata.serving_status=="UNPUBLISHED"
    assert isinstance(audit,TrustRecord) and audit.question_id=="fixture"
    assert audit.from_status==audit.to_status=="UNVERIFIED"
    session.commit.assert_awaited_once()
