from datetime import date, datetime, timezone
from types import SimpleNamespace
from app.services.learner_briefing import target_context, evidence_state, briefing
from app.services.company_lens import directory
from app.services.study_horizon import scope_skills


def test_all_twenty_lenses_share_planner_and_horizon_language_scope():
    for company in directory():
        for role in company["roles"] or [""]:
            for language in ("c", "cpp", "python", "java"):
                target={"company_id":company["id"],"role_id":role,"deadline":"2027-03-01"}
                rows=target_context([target,target],language)
                assert len(rows)==1 and rows[0]["weights"]
                assert rows[0]["blueprint_status"]==company["status"]
                assert set(rows[0]["weights"]) <= scope_skills({"targets":[target],"language":language})
                assert all(s.split(".")[0] not in {"c","cpp","python","java"}-{language} for s in rows[0]["weights"])


def test_invalid_targets_are_not_guessed():
    assert target_context([{"company_id":"unknown"},{"company_id":"tcs_nqt","role_id":"fake"}],"python")==[]
    assert target_context([{"company_id":"cognizant","role_id":"","deadline":"bad"}],"python")==[]
    assert target_context(1,"python")==[]
    assert target_context([],[])==[]


def test_evidence_advice_does_not_equate_exposure_with_mastery():
    assert evidence_state(None)==("not_measured",0)
    assert evidence_state({"distinct_questions":2,"mastery_probability":.99})==("not_measured",2)
    assert evidence_state({"distinct_questions":8,"mastery_probability":.9,"status":"insufficient_evidence"})==("not_measured",8)
    for p, expected in [(.2,"build_foundation"),(.5,"develop_application"),(.9,"challenge_with_transfer")]:
        assert evidence_state({"distinct_questions":6,"mastery_probability":p})==(expected,6)
    for p in (True,float("nan"),-1,2):
        assert evidence_state({"distinct_questions":6,"mastery_probability":p})==("not_measured",6)


def snapshot(**overrides):
    params=dict(next_action=None,skills=[],history={"taught_skills":set(),"practiced_skills":set()},
        records=[],due_by_skill={},repair_skills=set(),day=date(2026,12,17),
        language="python",budget=30,accounted=0,excluded={})
    return briefing(**{**params,**overrides})


def test_due_review_gap_and_actual_next_binding():
    due={"coding.variables":datetime(2026,12,16,tzinfo=timezone.utc)}
    assert snapshot(due_by_skill=due)["status"]=="review_inventory_gap"
    item=SimpleNamespace(id="assessment_coding.variables",type="assessment",skill_id="coding.variables")
    check=SimpleNamespace(kind="assessment",skill_id=item.skill_id,available=True,trust="TRUSTED",
        publication="PUBLISHED",language=None)
    result=snapshot(next_action=item,records=[check],due_by_skill=due)
    assert result["next"]["mission_id"]==item.id
    assert result["next"]["review_due"] and result["due_without_check"]==0
    assert result["next"]["evidence_state"]=="not_measured"
    assert result["scope"]=="advisory_current_plan"


def test_rest_and_completed_budget_are_not_overridden_by_advice():
    due={"x":datetime(2026,12,16,tzinfo=timezone.utc)}
    assert snapshot(budget=0,due_by_skill=due)["status"]=="rest"
    assert snapshot(accounted=30,due_by_skill=due)["status"]=="budget_used"
    assert snapshot(excluded={"a":"prerequisites_not_met"})["status"]=="prerequisites_blocked"
