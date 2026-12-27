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


def test_language_scoped_preparation_for_all_employers():
    from app.services.company_lens import preparation_weights, coverage_summary, LANGUAGES
    for row in directory()+[{"id":"unified","roles":[]}]:
        for role in row["roles"] or [""]:
            for language in LANGUAGES:
                weights=preparation_weights(row["id"],role,language)
                assert weights
                assert all(s.split(".",1)[0] not in LANGUAGES-{language} for s in weights)
                report=coverage_summary(weights,set(),{})
                assert report["required_skills"]==len(weights)
                assert report["measurement_coverage"]==0 and report["score"] is None
    with pytest.raises(ValueError):
        preparation_weights("unknown")
    with pytest.raises(ValueError):
        preparation_weights("cognizant","invented-role")


def test_coverage_excludes_unmeasured_and_outside_language():
    from app.services.company_lens import coverage_summary
    report=coverage_summary({"x":1,"y":1},{"x","other"},{"x":5,"y":5,"other":5})
    assert report["measured_skills"]==1 and report["mastered_skills"]==1
    assert report["measurement_coverage"]==.5


def test_default_track_consistent_across_company_prep_and_arena():
    from app.services.company_lens import selected_role, preparation_weights, PLANNED, LANGUAGES
    for company, blueprint in BLUEPRINTS.items():
        tracks = blueprint.get("hiring_tracks", [])
        if not tracks:
            continue
        expected = tracks[0]
        assert selected_role(company) == expected
        for language in LANGUAGES:
            assert preparation_weights(company, "", language) == preparation_weights(company, expected, language)
        for explicit in tracks:
            assert selected_role(company, explicit) == explicit
        with pytest.raises(ValueError):
            preparation_weights(company, "invented-track")
    for company in [*PLANNED, "unified"]:
        assert selected_role(company) == ""
        assert preparation_weights(company)
    assert selected_role("TCS") == selected_role("tcs_nqt")
