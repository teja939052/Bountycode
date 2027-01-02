from dataclasses import replace
from datetime import datetime, date, timedelta, timezone
from types import SimpleNamespace
import json
from pathlib import Path
import pytest
from app.services.cognitive_models import (Observation, Parameters, replay, metrics,
    evaluate_holdout, recall_probability, review_interval, chronological)
from app.services.cognitive_diagnosis import Component, Probe, validate_graph, diagnose, select_probe, information_gain
from app.services.cognitive_tutoring import TutorState, next_intervention, RetestProof, evaluate_repair
from app.services.cognitive_evidence import mapping_snapshot, from_sessions, evidence_coverage
from app.services.cognitive_planning import compare
from app.services.preparation_schedule import Candidate, PlanningContext, ExistingMission, SkillEvidence

NOW=datetime(2026,12,10,tzinfo=timezone.utc)
SKILL="dsa.binary_search"


def obs(event="1", **kwargs):
    data=dict(learner="a",skill=SKILL,item=event,version="1",event=event,at=NOW,
              correct=True,family=event,assistance=0)
    data.update(kwargs)
    return Observation(**data)


def test_replay_does_not_use_current_answer_or_same_timestamp_answers():
    rows=replay([obs("1"),obs("2",correct=False),obs("3",at=NOW+timedelta(days=8))])
    assert rows[0]["predictions"]==rows[1]["predictions"]
    assert rows[2]["delayed"]
    assert rows[2]["prior_observations"]==2


def test_assistance_unknown_is_not_independent_but_exposure_counts():
    rows=replay([obs("1",assistance=None),obs("2",family="1",at=NOW+timedelta(days=1))])
    assert len(rows)==1 and rows[0]["prior_observations"]==0
    assert rows[0]["novel_observed_family"] is False


def test_replay_rejects_conflicts_and_deduplicates():
    a=obs()
    assert chronological([a,a])==[a]
    with pytest.raises(ValueError):
        chronological([a,replace(a,correct=False)])


def test_calibration_and_memory():
    assert metrics([])["brier"] is None
    assert metrics([(1.,True),(0.,False)])["brier"]==0
    assert recall_probability(10,10)==.5
    assert recall_probability(review_interval(7,.85),7)==pytest.approx(.85)


def test_holdout_rejects_learner_and_time_leakage():
    cutoff=NOW+timedelta(days=1)
    with pytest.raises(ValueError,match="learner leakage"):
        evaluate_holdout([obs()],[obs("2",at=cutoff)],cutoff,[Parameters()])
    with pytest.raises(ValueError,match="crosses cutoff"):
        evaluate_holdout([obs(at=cutoff)],[obs(learner="b")],cutoff,[Parameters()])
    good=evaluate_holdout([obs()],[obs("2",learner="b",at=cutoff)],cutoff,[Parameters()])
    assert good["results"]["bkt"]["all"]["n"]==1


def probe(pid,family):
    return Probe(pid,family,1,{"boundary":{"stall":.95,"other":.05},
        "unknown":{"stall":.05,"other":.95}})


def test_diagnosis_requires_two_distinct_probe_families():
    prior={"boundary":.5,"unknown":.5}
    a,b=probe("a","f1"),probe("b","f2")
    assert information_gain(prior,a)>0
    assert select_probe(prior,[a,b],seen_families=["f1"])["probe_id"]=="b"
    assert diagnose(prior,[(a,"stall"),(a,"stall")])["candidate"] is None
    assert diagnose(prior,[(a,"stall"),(b,"stall")])["candidate"]=="boundary"
    assert diagnose(prior,[(a,"stall"),(b,"other")])["candidate"] is None


def test_component_graph_rejects_cycles():
    assert validate_graph([Component("a"),Component("b",("a",))])==("a","b")
    with pytest.raises(ValueError,match="cycle"):
        validate_graph([Component("a",("b",)),Component("b",("a",))])


def test_tutor_uses_diagnostic_probe_before_unvalidated_targeted_repair():
    state=TutorState(3,0,2,False,False,False,"boundary",False)
    assert next_intervention(state,["targeted_repair","diagnostic_probe"])["action"]=="diagnostic_probe"
    assert next_intervention(state,["targeted_repair"])["action"] is None


def proof(item,family,**kwargs):
    data=dict(learner="a",mission="m",skill=SKILL,discriminator="boundary",
        item=item,family=family,version="1",event=item,at=NOW+timedelta(days=1),
        correct=True,assistance=0,server_graded=True,released_at_encounter=True)
    data.update(kwargs)
    return RetestProof(**data)


def repair(proofs):
    return evaluate_repair(learner="a",mission="m",skill=SKILL,discriminator="boundary",
        reviewed_at=NOW,exposed_items={"old"},exposed_families={"old-family"},proofs=proofs)


def test_repair_does_not_count_assisted_foreign_or_repeated_family():
    a=proof("1","f")
    assert repair([a,proof("2","f"),proof("3","g",assistance=1),
        proof("4","h",learner="other"),proof("5","old-family")])["status"]=="more_evidence_required"
    assert repair([a,proof("2","g")])["status"]=="candidate_resolution"
    assert repair([a,proof("2","g",correct=False),proof("3","f")])["distinct_correct_families"]==0


def test_mapping_requires_reviewed_versioned_metadata():
    q={"skill_id":SKILL,"cognitive_mapping":{"review_status":"UNVERIFIED","family":"f",
        "version":"1","components":[SKILL+".termination"]}}
    assert mapping_snapshot(q) is None
    q["cognitive_mapping"]["review_status"]="HUMAN_REVIEWED"
    assert mapping_snapshot(q)["family"]=="f"
    q["cognitive_mapping"]["components"]=["wrong.skill"]
    assert mapping_snapshot(q) is None


def test_evidence_projection_filters_owner_and_does_not_guess_family():
    row=SimpleNamespace(user_id="a",id="e",state="independent_assessment",completed=True,
        completed_at=NOW,lesson_id="released-assessment:q",content_version="1",
        simulation_states={"skill_id":SKILL},step_results={"result":{"status":"accepted",
        "correct":True,"attempt_id":"x"}},hints_used={})
    rows=from_sessions([row,SimpleNamespace(**{**vars(row),"user_id":"b"})],"a")
    assert len(rows)==1 and rows[0].family is None
    assert rows[0].event == "x"  # The canonical attempt, not the lesson-session ID.
    assert evidence_coverage(rows)["unmapped_checks"]==1


def candidate(id,**kwargs):
    data=dict(action_id=id,skill_id=SKILL,domain="dsa",kind="lesson",content_id=id,
        content_version="1",estimated_minutes=10,trust_status="TRUSTED",serving_status="PUBLISHED",
        prerequisites_met=True,available=True,quality=1.,difficulty_fit=1.)
    data.update(kwargs)
    return Candidate(**data)


def test_shadow_never_selects_unreleased_or_blocked_and_respects_budget():
    ctx=PlanningContext(date(2026,12,10),20,"python",{SKILL:SkillEvidence(.5,3)})
    result=compare(ctx,[candidate("good"),candidate("other"),candidate("draft",trust_status="UNVERIFIED"),
        candidate("blocked",prerequisites_met=False),candidate("oversize",estimated_minutes=40)],
        score_action=lambda *a,**k:{"score":1.})
    assert set(result["alternative"])=={"good","other"}
    assert result["alternative_minutes"]==20 and result["authoritative"] is False


def test_binary_search_draft_contract():
    draft=json.loads((Path(__file__).resolve().parents[1]/"app/data/research/binary_search_cognitive_draft.json").read_text())
    assert draft["release_status"]=="UNPUBLISHED"
    ids=set(validate_graph([Component(c["id"],tuple(c["prerequisites"])) for c in draft["components"]]))
    assert len({q["family"] for q in draft["items"]})==len(draft["items"])
    for q in draft["items"]:
        assert set(q["components"])<=ids
        assert 0<=q["correct_index"]<len(q["options"])
        assert q["review_status"]=="UNVERIFIED"


def test_family_exposure_survives_reversion_and_missing_mapping():
    from app.services.cognitive_evidence import record_exposure, observed_families, family_available
    q={"skill_id":SKILL,"cognitive_mapping":{"review_status":"HUMAN_REVIEWED","family":"f","version":"1","components":[SKILL+".termination"]}}
    state=record_exposure({},q)
    assert not family_available(q,observed_families([state]))
    state=record_exposure(state,{"skill_id":SKILL})
    assert "cognitive_mapping" not in state
    assert observed_families([state])=={"f"}
