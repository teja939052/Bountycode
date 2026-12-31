import json
from copy import deepcopy
import pytest
from app.services.company_lens import directory,company_id,role_weights,BLUEPRINTS,relevance
from app.services.question_release import digest,resolve_release
from app.services.question_store import BACKEND_ROOT
from scripts.company_bank_inventory import normalized_choice,BANKS
from scripts.stage_company_bank import stage

def test_directory_and_role_lenses():
    rows=directory()
    assert len(rows)==20 and len({r["id"] for r in rows})==20
    assert sum(r["status"]=="blueprint_pending" for r in rows)==14
    assert company_id("TCS")=="tcs_nqt" and company_id("Wipro")=="wipro_nlth"
    ninja=role_weights(BLUEPRINTS["tcs_nqt"],"ninja","tcs_nqt")
    prime=role_weights(BLUEPRINTS["tcs_nqt"],"prime","tcs_nqt")
    assert ninja["aptitude.quantitative"]>prime["aptitude.quantitative"]
    assert prime["coding.variables"]>ninja["coding.variables"]
    q={"skill_id":"aptitude.quantitative","companies":["TCS"]}
    assert relevance(q,"tcs_nqt",ninja,"python")=="source_company_tag"
    assert relevance(q,"infosys",ninja,"python")=="shared_pattern"
    assert relevance({**q,"language":"java"},"tcs_nqt",ninja,"python") is None

def test_letter_text_conflicts_fail():
    raw={"id":"x","topic":"Percentages","difficulty":"easy","question":"Which?",
         "options":{"A":"1","B":"2"},"correct_option_id":"A","correct_answer":"2"}
    with pytest.raises(ValueError,match="conflicting"):
        normalized_choice(raw)

def test_real_merged_sources_are_staged_without_publication():
    assert len(BANKS)==26
    bindings=json.loads((BACKEND_ROOT/"app/data/releases/company_bank_bindings.json").read_text(encoding="utf-8"))
    payload=stage(bindings)
    stored=json.loads((BACKEND_ROOT/"app/data/releases/company_bank_candidates.json").read_text(encoding="utf-8"))
    assert payload==stored
    assert [q["options"][q["correct_index"]] for q in payload["questions"]]==["1200","9360","communicating"]
    for q in payload["questions"]:
        meta={"question_id":q["id"],"content_hash":digest(q),"trust_status":"UNVERIFIED",
              "serving_status":"UNPUBLISHED","is_active":True,"canonical_skill_id":q["skill_id"],
              "content_version":q["candidate_binding"]["version"],"estimated_minutes":q["estimated_minutes"]}
        assert resolve_release(q,meta) is None
        assert q["origin"]["attribution"]=="source_tags_not_verified_exam_claim"
        assert q["review_state"]=="unverified"


def test_pattern_coverage_keeps_unassessed_and_missing_supply_in_denominator():
    from types import SimpleNamespace
    from app.services.company_lens import preparation_coverage
    weights = {"coding.variables": 1, "coding.loops": 1, "dsa.arrays": 1}
    records = [SimpleNamespace(skill_id="coding.variables"), SimpleNamespace(skill_id="coding.variables")]
    skills = [{"skill_id": "coding.variables", "distinct_questions": 6},
              {"skill_id": "coding.loops", "distinct_questions": 0},
              {"skill_id": "dsa.arrays", "distinct_questions": 1}]
    coverage = preparation_coverage(weights, records, skills, {"coding.variables": 3, "coding.loops": 5})
    assert coverage["required_skills"] == 3
    assert coverage["skills_with_released_supply"] == 1
    assert coverage["skills_without_released_supply"] == 2
    assert coverage["independently_observed_skills"] == 2
    assert coverage["unassessed_skills"] == 1
    assert coverage["demonstrated_skills"] == 1
    assert coverage["mastered_skills"] == 0
    assert coverage["demonstrated_coverage"] == .3333
    assert preparation_coverage({}, [], [], {})["demonstrated_coverage"] is None
