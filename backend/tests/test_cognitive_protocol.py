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
    assert next_stage(history)==("diagnostic",None)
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


def test_history_validation_rejects_skipped_intervention_and_replay():
    from app.services.cognitive_protocol import validate_history
    from datetime import datetime,timezone,timedelta
    rows=diagnosed()+[event("intervention","i1",correct=True),
        event("retest","r1",correct=True,attempt_id="a"),event("retest","r2",correct=True,attempt_id="b")]
    for i,row in enumerate(rows):
        row.update(item=str(i),encounter=str(i),operation_id=str(i),version="1",
                   at=(datetime(2026,12,10,tzinfo=timezone.utc)+timedelta(seconds=i)).isoformat())
    assert validate_history(rows)
    assert not validate_history(rows[:2]+rows[3:])
    assert not validate_history(rows[:-1]+[dict(rows[-1],family="r1")])
    assert not validate_history(rows[:-1]+[dict(rows[-1],operation_id="3")])
    assert not validate_history(rows[:-1]+[dict(rows[-1],discriminator="other")])

def test_protocol_events_count_saved_steps_before_mission_completion():
    from types import SimpleNamespace
    from app.services.cognitive_evidence import repair_events
    row=SimpleNamespace(state="cognitive_repair_protocol",lesson_id="cognitive-repair:m",
        simulation_states={"skill_id":SKILL},completed=False,
        step_results={"history":[{"role":"diagnostic","item":"a","family":"f","version":"1","encounter":"e",
            "at":"2026-12-10T00:00:00+00:00","correct":False,"estimated_minutes":4,
            "discriminator":"stall","operation_id":"op","attempt_id":None}]})
    rows=repair_events(row)
    assert len(rows)==1 and rows[0]["estimated_minutes"]==4
    row.step_results["history"].append(dict(row.step_results["history"][0]))
    assert len(repair_events(row))==0

def test_inventory_counts_only_live_reviewed_routes():
    from app.services.cognitive_inventory import audit
    items=[dict(x,trust_status="TRUSTED",serving_status="PUBLISHED") for x in pool()]
    assert audit(items)["skills_with_minimum_repair_inventory"]==1
    items[-1]["serving_status"]="UNPUBLISHED"
    assert audit(items)["skills_with_minimum_repair_inventory"]==0


def test_screen_other_hypotheses_after_non_supporting_response():
    items=pool()+[q("b1","diagnostic","other"),q("b2","diagnostic","other"),
        q("bi","intervention","other"),q("br1","retest","other"),q("br2","retest","other")]
    first=event("diagnostic","d1",correct=True)
    assert select_item(items,[first],set(),set())["id"]=="b1"
    h=[first,event("diagnostic","b1",signal="other",target="other")]
    assert next_stage(h)==("diagnostic","other")
    assert select_item(items,h,set(),set())["id"]=="b2"
    h.append(event("diagnostic","b2",signal="other",target="other"))
    assert next_stage(h)==("intervention","other")
    assert select_item(items,h,set(),set())["id"]=="bi"

def test_preferred_discriminator_requires_entire_route():
    items=pool()+[q("b1","diagnostic","other"),q("b2","diagnostic","other")]
    assert select_item(items,[],set(),set(),preferred="other")["id"]=="d1"
    items += [q("bi","intervention","other"),q("br1","retest","other"),q("br2","retest","other")]
    assert select_item(items,[],set(),set(),preferred="other")["id"]=="b1"

def test_reviewed_distractor_is_only_a_routing_hint():
    from app.services.cognitive_protocol import reviewed_distractor
    item=q("ordinary","diagnostic")
    del item["cognitive_protocol"]
    item.update(trust_status="TRUSTED",serving_status="PUBLISHED",
        cognitive_distractors={"review_status":"HUMAN_REVIEWED","version":"1","signals":{"1":"stall"}})
    assert reviewed_distractor(item,"1")=="stall"
    assert reviewed_distractor(item,"0") is None
    item["cognitive_distractors"]["signals"]["0"]="stall"
    assert reviewed_distractor(item,"1") is None

def test_instruction_is_intervention_only():
    item=q("intervention","intervention")
    item["cognitive_protocol"]["instruction"]="Compare a singleton and an empty interval."
    assert protocol_item(item)["instruction"]
    item=q("diagnostic","diagnostic")
    item["cognitive_protocol"]["instruction"]="Not allowed."
    assert protocol_item(item) is None


def test_expanded_draft_inventory_matches_canonical_skills_and_does_not_serve():
    from app.services.skill_taxonomy import is_canonical
    root=Path(__file__).resolve().parents[1]/"app/data/research"
    seen=set()
    for name,count in (("dsa_misconception_curriculum_v1.json",64),("cross_domain_misconception_curriculum_v1.json",32)):
        data=json.loads((root/name).read_text())
        assert len(data["questions"])==count
        for p in data["pathways"]:
            assert is_canonical(p["skill"])
            qs=[q for q in data["questions"] if q["cognitive_protocol"]["discriminator"]==p["id"]]
            assert [sum(q["cognitive_protocol"]["role"]==role for q in qs) for role in ("diagnostic","intervention","retest")]==[2,2,4]
            for raw in qs:
                assert raw["id"] not in seen
                seen.add(raw["id"])
                assert raw["candidate_binding"]["skill_id"]==p["skill"]
                assert raw["trust_status"]=="UNVERIFIED" and raw["serving_status"]=="UNPUBLISHED"
                assert raw["cognitive_mapping"]["review_status"]=="UNVERIFIED"
                assert raw["cognitive_protocol"]["review_status"]=="UNVERIFIED"
                assert 0<=raw["correct_index"]<len(raw["options"])
                assert len(raw["options"])==len(set(raw["options"]))
                assert str(raw["correct_index"]) not in raw["cognitive_protocol"].get("signals",{})
                # Simulate shape validation only; never promote the stored draft.
                from copy import deepcopy
                candidate=deepcopy(raw)
                candidate.update(skill_id=p["skill"],format="single")
                candidate["cognitive_mapping"]["review_status"]="HUMAN_REVIEWED"
                candidate["cognitive_protocol"]["review_status"]="HUMAN_REVIEWED"
                assert protocol_item(candidate) is not None
                assert protocol_item(raw) is None


def test_overlap_is_allowed_only_when_a_distinct_route_remains():
    items = [
        q("a-unsafe", "diagnostic", family="shared"),
        q("b-safe", "diagnostic", family="d2"),
        q("c-safe", "diagnostic", family="d3"),
        q("i", "intervention", family="shared"),
        q("r1", "retest"), q("r2", "retest"),
    ]
    assert select_item(items, [], set(), set())["id"] == "b-safe"
    h = [event("diagnostic","d2",signal="stall")]
    assert select_item(items,h,set(),set())["id"] == "c-safe"


def test_intervention_does_not_consume_required_retest_family():
    items = [q("a","intervention",family="r1"), q("b","intervention"),
             q("r1","retest"),q("r2","retest")]
    assert select_item(items,diagnosed(),set(),set())["id"]=="b"
    assert select_item(items[:-1],diagnosed(),set(),set()) is None


def test_retest_requires_remaining_completion_route():
    h=diagnosed()+[event("intervention","i",correct=True)]
    assert select_item([q("r1","retest")],h,set(),set()) is None
    h.append(event("retest","r1",correct=True,attempt_id="a"))
    assert select_item([q("r2","retest")],h,set(),set())["id"]=="r2"


def test_replayed_attempt_identity_and_malformed_history_fail_closed():
    from app.services.cognitive_protocol import validate_history
    rows=diagnosed()+[event("intervention","i",correct=True),
        event("retest","r1",correct=True,attempt_id="same"),
        event("retest","r2",correct=True,attempt_id="same")]
    for n,h in enumerate(rows):
        h.update(item=str(n),encounter=str(n),operation_id=str(n),version="1",at="2026-12-10T00:00:00+00:00")
    assert not validate_history(rows)
    rows[-1]["attempt_id"]="different"
    assert validate_history(rows)
    assert not validate_history([None])
    assert not validate_history({"history":[]})


def test_corrupt_protocol_history_cannot_project_independent_evidence():
    from types import SimpleNamespace
    from app.services.cognitive_evidence import repair_events
    row=SimpleNamespace(state="cognitive_repair_protocol",lesson_id="cognitive-repair:m",
        simulation_states={"skill_id":SKILL},step_results={"history":[
            {"role":"retest","item":"r","version":"1","family":"f","encounter":"e",
             "operation_id":"op","discriminator":"stall","attempt_id":"a",
             "correct":True,"at":"2026-12-10T00:00:00+00:00"}]})
    assert repair_events(row)==[]
