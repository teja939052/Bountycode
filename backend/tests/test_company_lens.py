import json
from copy import deepcopy
import pytest
from app.services.company_lens import (
    BLUEPRINTS,
    FOUNDER_TARGET_COMPANY_IDS,
    LEGACY_SOURCE_LABELS,
    PLANNED,
    company_id,
    directory,
    relevance,
    role_weights,
)
from app.services.question_release import digest,resolve_release
from app.services.question_store import BACKEND_ROOT
from scripts.company_bank_inventory import normalized_choice,BANKS
from scripts.stage_company_bank import stage

def test_directory_and_role_lenses():
    rows=directory()
    assert tuple(r["id"] for r in rows)==FOUNDER_TARGET_COMPANY_IDS
    assert len(rows)==20 and len({r["id"] for r in rows})==20
    assert all(row["id"] in BLUEPRINTS or row["id"] in PLANNED for row in rows)
    assert [company_id(row["id"]) for row in rows] == list(FOUNDER_TARGET_COMPANY_IDS)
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


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("TCS NQT", "tcs_nqt"),
        ("Cap Gemini", "capgemini"),
        ("HCL Tech", "hcltech"),
        ("Tech-Mahindra", "tech_mahindra"),
        ("LTI Mindtree", "ltimindtree"),
        ("NTT Data", "ntt_data"),
        ("DXC Technology", "dxc"),
        ("Persistent Systems", "persistent"),
    ],
)
def test_safe_spacing_and_hyphen_aliases(label, expected):
    assert company_id(label) == expected


def test_historical_source_labels_remain_legacy_and_unconfigured():
    assert LEGACY_SOURCE_LABELS == {"birlasoft": "Birlasoft", "ust": "UST"}
    assert company_id("Birlasoft") == "birlasoft"
    assert company_id("Birla-Soft") == "birlasoft"
    assert company_id("U S T") == "ust"
    assert company_id("UST Global") == "ust"

    rows = directory(include_legacy=True)
    legacy = {row["id"]: row for row in rows if row["id"] in LEGACY_SOURCE_LABELS}
    assert set(legacy) == set(LEGACY_SOURCE_LABELS)
    assert all(row["status"] == "blueprint_pending" and row["roles"] == []
               for row in legacy.values())
    assert not set(legacy) & set(FOUNDER_TARGET_COMPANY_IDS)
    from app.services.company_lens import preparation_weights
    with pytest.raises(ValueError, match="Unknown company lens"):
        preparation_weights("Birlasoft")
    with pytest.raises(ValueError, match="Unknown company lens"):
        preparation_weights("UST")

def test_letter_text_conflicts_fail():
    raw={"id":"x","topic":"Percentages","difficulty":"easy","question":"Which?",
         "options":{"A":"1","B":"2"},"correct_option_id":"A","correct_answer":"2"}
    with pytest.raises(ValueError,match="conflicting"):
        normalized_choice(raw)

def test_real_merged_sources_are_staged_without_publication():
    assert len(BANKS)==26
    bindings=json.loads((BACKEND_ROOT/"app/data/releases/company_bank_bindings.json").read_text())
    payload=stage(bindings)
    stored=json.loads((BACKEND_ROOT/"app/data/releases/company_bank_candidates.json").read_text())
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
