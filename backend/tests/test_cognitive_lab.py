from copy import deepcopy
from pathlib import Path
import json
import pytest
from app.services.cognitive_lab import validate_lab
from app.services.cognitive_protocol import protocol_item
from app.services.question_release import normalize_question, public_question


def fixture():
    step={"state":[{"label":"x","value":"0"}],"next_state":[{"label":"x","value":"1"}],
          "prompt":"Increment x?","options":["0","1"],"correct_index":1,"explanation":"Add one"}
    next_step={**step,"state":step["next_state"],"next_state":[{"label":"x","value":"2"}]}
    return {"version":"guided-trace-v1","title":"Trace","goal":"Observe state",
            "scenarios":[{"label":"A","setup":"Start","steps":[step,next_step]},
                         {"label":"B","setup":"Start","steps":[deepcopy(step)]}]}


def test_valid_trace():
    lab=fixture()
    assert validate_lab(lab)==lab


@pytest.mark.parametrize("key,value",[
    ("correct_index",True),("correct_index",2),("options",["one"," ONE "]),
    ("options",[]),("state",[]),("state",[{"label":"x","value":"1"},{"label":"x","value":"2"}]),
    ("next_state",[{"label":"x","value":"9"}]),("prompt",""),("explanation","x"*601),
    ("untrusted_html","<b>")])
def test_invalid_step(key,value):
    lab=fixture()
    lab["scenarios"][0]["steps"][0][key]=value
    assert validate_lab(lab) is None


def test_labs_are_only_exposed_by_intervention_contract():
    q={"id":"example","question":"Test","topic":"arrays","difficulty":"medium","type":"mcq",
       "options":["A","B"],"correct_index":0,"explanation":"Reason","skill_id":"dsa.arrays",
       "assessment_only":False,"cognitive_mapping":{"review_status":"HUMAN_REVIEWED",
       "family":"f","version":"1","components":["dsa.arrays.accumulator_invariant"]},
       "cognitive_protocol":{"review_status":"HUMAN_REVIEWED","version":"cognitive-repair-v1",
       "role":"intervention","discriminator":"seed","lab":fixture()}}
    q=normalize_question(q)
    assert protocol_item(q)["lab"]==fixture()
    assert "lab" not in public_question(q)
    assert "cognitive_protocol" not in public_question(q)
    q["assessment_only"]=True
    q["cognitive_protocol"]["role"]="retest"
    assert protocol_item(q) is None


def test_committed_experiments_remain_drafts():
    root=Path(__file__).resolve().parents[1]/"app/data/research"
    count=0
    for name in ("dsa_misconception_curriculum_v1.json","cognitive_core_subject_repairs_v1.json",
                 "cross_domain_misconception_curriculum_v1.json","cognitive_linked_structures_repairs_v1.json"):
        for q in json.loads((root/name).read_text())["questions"]:
            protocol=q.get("cognitive_protocol",{})
            if "lab" not in protocol:
                continue
            count+=1
            assert protocol["role"]=="intervention"
            assert validate_lab(protocol["lab"]) is not None
            assert q["trust_status"]=="UNVERIFIED" and q["serving_status"]=="UNPUBLISHED"
            assert protocol["review_status"]=="UNVERIFIED"
    assert count==8
