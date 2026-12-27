from copy import deepcopy
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from app.services.cognitive_checks import check_mapping, reservation, revalidate, history_records, priority

SKILL="dsa.arrays"
COMPONENT=SKILL+".accumulator_invariant"
NOW=datetime(2026,12,10,tzinfo=timezone.utc)


def item(id,kind="acquisition",context="source",delay=None):
    raw={"review_status":"HUMAN_REVIEWED","version":"cognitive-check-v1",
         "kind":kind,"component":COMPONENT,"context":context}
    if kind!="acquisition":
        raw["source_context"]="source"
    if delay is not None:
        raw["delay_days"]=delay
    return {"id":id,"skill_id":SKILL,"format":"single","assessment_only":True,
        "trust_status":"TRUSTED","serving_status":"PUBLISHED","estimated_minutes":5,
        "cognitive_mapping":{"review_status":"HUMAN_REVIEWED","version":"mapping-1",
            "family":id,"components":[COMPONENT]},"cognitive_check":raw}


def event(id,age,correct=True,kind="acquisition",context="source",delay=None,anchors=None):
    m=check_mapping(item(id,kind,context,delay))
    if anchors is not None:
        m["anchors"]=anchors
    return {"attempt":id,"question":id,"at":NOW-timedelta(days=age),
            "correct":correct,"mapping":m}


def basis():
    return [event("a",50),event("b",45)]


def test_only_reviewed_reserved_bound_context_items():
    q=item("a")
    assert check_mapping(q)["kind"]=="acquisition"
    for key,value in (("trust_status","UNVERIFIED"),("assessment_only",False),("estimated_minutes",3)):
        bad={**q,key:value}
        assert check_mapping(bad) is None
    bad=deepcopy(q)
    bad["cognitive_check"]["review_status"]="UNVERIFIED"
    assert check_mapping(bad) is None
    assert check_mapping({**q,"cognitive_protocol":{}}) is None
    assert check_mapping(item("t","transfer","source")) is None
    assert check_mapping(item("r","retention","source",6)) is None


def test_two_distinct_correct_acquisition_families_required():
    t=item("t","transfer","other")
    assert reservation(t,[],set(),NOW) is None
    assert reservation(t,[event("a",50),event("a",45)],set(),NOW) is None
    assert reservation(t,basis(),set(),NOW)["anchors"]==["a","b"]
    assert reservation(t,basis()+[event("c",1,False)],set(),NOW) is None


def test_retention_exact_threshold_and_later_intervals():
    h=basis()
    acquired=h[-1]["at"]
    for d in (7,21,45):
        q=item("r"+str(d),"retention","source",d)
        due=acquired+timedelta(days=d)
        assert reservation(q,h,set(),due-timedelta(seconds=1)) is None
        assert reservation(q,h,set(),due)["anchor_at"]==acquired.isoformat()
        h.append(event("r"+str(d),45-d,True,"retention","source",d,["a","b"]))


def test_seen_family_and_repeated_context_blocked():
    t=item("t","transfer","other")
    h=basis()
    assert reservation(t,h,{"t"},NOW) is None
    h.append(event("t-old",1,False,"transfer","other",anchors=["a","b"]))
    assert reservation(t,h,set(),NOW) is None
    h.append(event("new-acquisition",0))
    assert reservation(t,h,set(),NOW) is None
    another=event("new-acquisition-2",0)
    another["at"]+=timedelta(seconds=1)
    h.append(another)
    assert reservation(t,h,set(),NOW+timedelta(seconds=1))["anchors"]==["new-acquisition","new-acquisition-2"]


def test_basis_revalidated_and_revoked_or_changed_mapping_rejected():
    q=item("t","transfer","other")
    h=basis()
    saved=reservation(q,h,set(),NOW)
    assert revalidate(q,saved,h,set())["kind"]=="transfer"
    assert revalidate(q,saved,h,{"t"}) is None
    tampered=deepcopy(saved)
    tampered["anchors"]=["a","foreign"]
    assert revalidate(q,tampered,h,set()) is None
    assert revalidate({**q,"serving_status":"REVOKED"},saved,h,set()) is None
    altered=deepcopy(q)
    altered["cognitive_mapping"]["version"]="2"
    assert revalidate(altered,saved,h,set()) is None


def test_prior_future_or_other_context_cannot_anchor():
    q=item("t","transfer","other")
    h=[event("a",50),event("b",-1)]
    assert reservation(q,h,set(),NOW) is None
    h=[event("a",50),event("b",45,context="unrelated")]
    assert reservation(q,h,set(),NOW) is None


def test_canonical_history_rejects_assistance_and_unbound_rows():
    m=check_mapping(item("a"))
    row=SimpleNamespace(id="a",question_id="a",passed=True,created_at=NOW,
        evidence_type="independent",attempt_number=1,encounter_id="e",assessment_session_id="s",
        attempt_metadata={"server_graded":True,"trust_status":"TRUSTED","source":"released_assessment",
                          "cognitive_check":m})
    assert len(history_records([row]))==1
    for key,value in (("attempt_number",2),("encounter_id",None),("evidence_type","assisted")):
        assert not history_records([SimpleNamespace(**{**vars(row),key:value})])
    assert not history_records([SimpleNamespace(**{**vars(row),"attempt_metadata":{**row.attempt_metadata,"server_graded":False}})])


def test_priority_is_due_retrieval_then_transfer_then_acquisition():
    assert priority(item("r","retention","source",7)) < priority(item("t","transfer","other")) < priority(item("a")) < priority({})


def test_late_return_cannot_complete_all_retention_milestones_at_once():
    h=basis()
    assert reservation(item("r21","retention","source",21),h,set(),NOW) is None
    h.append(event("r7",0,True,"retention","source",7,["a","b"]))
    q=item("r21","retention","source",21)
    assert reservation(q,h,set(),NOW+timedelta(days=13)) is None
    assert reservation(q,h,set(),NOW+timedelta(days=14)) is not None
    assert reservation(item("r45","retention","source",45),h,set(),NOW+timedelta(days=60)) is None


def test_acquisition_reserve_is_not_consumed_while_basis_valid():
    q=item("reserve")
    assert reservation(q,basis(),set(),NOW) is None
    assert reservation(q,basis()+[event("wrong",1,False,"transfer","other",anchors=["a","b"])],set(),NOW) is not None


def test_newer_failed_check_invalidates_open_transfer_reservation():
    q=item("t","transfer","other")
    h=basis()
    saved=reservation(q,h,set(),NOW)
    later=NOW+timedelta(minutes=5)
    failure=event("failed",0,False,"transfer","another",anchors=["a","b"])
    failure["at"]=later
    assert revalidate(q,saved,h+[failure],set(),now=later) is None
    assert revalidate(q,saved,h,set(),now=later)["anchors"]==["a","b"]


def test_open_acquisition_cannot_consume_extra_reserve():
    q=item("new")
    h=[event("a",5)]
    saved=reservation(q,h,set(),NOW)
    later=NOW+timedelta(minutes=5)
    second=event("b",0)
    second["at"]=later
    assert revalidate(q,saved,h+[second],set(),now=later) is None


def test_open_retention_cannot_replay_completed_milestone():
    q=item("r7","retention","source",7)
    h=basis()
    saved=reservation(q,h,set(),NOW)
    later=NOW+timedelta(minutes=5)
    prior=event("another-r7",0,True,"retention","source",7,["a","b"])
    prior["at"]=later
    assert revalidate(q,saved,h+[prior],set(),now=later) is None


def test_unrelated_context_does_not_invalidate_basis_and_clock_cannot_go_back():
    q=item("t","transfer","other")
    h=basis()
    saved=reservation(q,h,set(),NOW)
    later=NOW+timedelta(minutes=5)
    other=event("unrelated",0,False,context="unrelated")
    other["at"]=later
    assert revalidate(q,saved,h+[other],set(),now=later) is not None
    assert revalidate(q,saved,h,set(),now=NOW-timedelta(seconds=1)) is None
