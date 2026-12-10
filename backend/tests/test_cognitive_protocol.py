from app.services.cognitive_protocol import protocol_item, next_stage, select_item, PROTOCOL_VERSION
from app.services.cognitive_evidence import record_exposure, observed_families
import json
from pathlib import Path

SKILL="dsa.binary_search"

def q(id,role,target="stall",family=None):
    return {"id":id,"skill_id":SKILL,"version":"1","format":"single",
        "assessment_only":role!="intervention","options":["A","B"],"correct_index":0,
        "explanation":"Explain the underlying invariant.",
        "cognitive_mapping":{"review_status":"HUMAN_REVIEWED","version":"1",
            "family":family or id,"components":[SKILL+".termination"]},
        "cognitive_protocol":{"review_status":"HUMAN_REVIEWED","version":PROTOCOL_VERSION,
            "role":role,"discriminator":target,**({"signals":{"1":target}} if role=="diagnostic" else {})}}

def event(role,family,correct=False,signal=None,attempt_id=None,target="stall"):
    return {"role":role,"family":family,"discriminator":target,"correct":correct,
            "signal":signal,"attempt_id":attempt_id}

def pool():
    return [q("d1","diagnostic"),q("d2","diagnostic"),q("i1","intervention"),q("r1","retest"),q("r2","retest")]

def diagnosed():
    return [event("diagnostic","d1",signal="stall"),event("diagnostic","d2",signal="stall")]

def test_complete_route_needs_five_distinct_families_and_reviewed_content():
    items=pool()
    assert select_item(items,[],set(),set())["id"]=="d1"
    assert select_item(items[:-1],[],set(),set()) is None
    assert select_item(items,[],set(),{"r2"}) is None
    items[-1]["cognitive_mapping"]["family"]="d1"
    assert select_item(items,[],set(),set()) is None

def test_draft_and_invalid_signal_are_rejected():
    item=q("d1","diagnostic")
    item["cognitive_protocol"]["signals"]={"0":"stall"}
    assert protocol_item(item) is None
    item=q("d1","diagnostic")
    item["cognitive_protocol"]["review_status"]="UNVERIFIED"
    assert protocol_item(item) is None

def test_conflicting_diagnosis_does_not_claim_repair():
    history=[event("diagnostic","d1",signal="stall"),event("diagnostic","d2",correct=True)]
    assert next_stage(history)==("uncertain",None)
    assert select_item(pool(),history,set(),set()) is None

def test_no_retest_before_successful_intervention():
    history=diagnosed()
    assert next_stage(history)==("intervention","stall")
    assert next_stage(history+[event("intervention","i1")])[0]=="intervention"
    assert next_stage(history+[event("intervention","i1",correct=True)])[0]=="retest"

def test_two_fresh_canonical_attempts_required_and_failure_resets():
    h=diagnosed()+[event("intervention","i1",correct=True)]
    first=event("retest","r1",correct=True,attempt_id="a")
    second=event("retest","r2",correct=True,attempt_id="b")
    assert next_stage(h+[first])[0]=="retest"
    assert next_stage(h+[first,event("retest","r1",correct=True,attempt_id="c")])[0]=="retest"
    assert next_stage(h+[first,event("retest","r2",correct=True)])[0]=="retest"
    assert next_stage(h+[first,second])[0]=="complete"
    assert next_stage(h+[first,event("retest","r2",attempt_id="b")])[0]=="intervention"

def test_exposure_is_retained_across_protocol_items():
    state=record_exposure({},q("d1","diagnostic"))
    state=record_exposure(state,q("i1","intervention"))
    assert observed_families([state])=={"d1","i1"}
    assert select_item(pool(),diagnosed(),set(),{"i1"}) is None

def test_research_draft_not_servable():
    path=Path(__file__).resolve().parents[1]/"app/data/research/binary_search_repair_candidates.json"
    raw=json.loads(path.read_text())
    assert len(raw["questions"])==15
    assert all(x["trust_status"]=="UNVERIFIED" and x["serving_status"]=="UNPUBLISHED"
               and protocol_item(x) is None for x in raw["questions"])
