from copy import deepcopy
from types import SimpleNamespace
from app.services.practice_walkthrough import practice_review, validate_walkthrough


def fixture():
    frame={"layout":"array","caption":"Initial state","cells":[{"label":"x","value":"1"}]}
    walkthrough={"version":"practice-walkthrough-v1","review_status":"HUMAN_REVIEWED",
                 "title":"Increment","answer":"2","frames":[frame,{**frame,"caption":"Add one","cells":[{"label":"x","value":"2"}]}],
                 "complexity":{"time":"O(1)","space":"O(1)","assumptions":"One integer increment"}}
    q={"format":"single","assessment_only":False,"trust_status":"TRUSTED","serving_status":"PUBLISHED",
       "version":"v1","options":["1","2"],"correct_index":1,"practice_walkthrough":walkthrough,
       "practice_option_feedback":{"review_status":"HUMAN_REVIEWED","by_option":{"0":"The value must be incremented."}}}
    row=SimpleNamespace(completed=True,content_version="v1",step_results={
        "submission":{"operation_id":"operation","option_id":"0"},"verdict":{"status":"accepted","correct":False}})
    return q,row


def test_review_is_version_bound_and_requires_persisted_answer():
    q,row=fixture()
    review=practice_review(q,row)
    assert review["selected"]["text"]=="1" and review["correct"]["text"]=="2"
    assert review["option_feedback"]=="The value must be incremented."
    assert review["walkthrough"]["execution_verified"] is False
    assert review["walkthrough"]["provenance"]=="authored_model"
    for patch in ({"completed":False},{"content_version":"old"},{"step_results":{}},
                  {"step_results":{"verdict":{"status":"accepted","correct":False}}}):
        assert practice_review(q,SimpleNamespace(**{**vars(row),**patch})) is None


def test_review_does_not_open_for_reserved_or_unreleased_items():
    q,row=fixture()
    for patch in ({"assessment_only":True},{"cognitive_protocol":{}},{"cognitive_check":{}},
                  {"trust_status":"UNVERIFIED"},{"serving_status":"UNPUBLISHED"}):
        assert practice_review({**q,**patch},row) is None
    row.step_results["verdict"]["correct"]=True
    assert practice_review(q,row) is None


def test_draft_or_invalid_walkthrough_is_not_served():
    q,row=fixture()
    for patch in ({"review_status":"UNVERIFIED"},{"answer":"1"},{"frames":[]},
                  {"complexity":{"time":"O(1)","space":"O(1)","assumptions":"ok","hidden_tests":[]}}):
        bad={**q["practice_walkthrough"],**patch}
        assert validate_walkthrough(bad,"2") is None
        assert "walkthrough" not in practice_review({**q,"practice_walkthrough":bad},row)
    bad=deepcopy(q["practice_walkthrough"])
    bad["frames"][0]["cells"][0]["correct_index"]=0
    assert validate_walkthrough(bad,"2") is None


def test_projection_copies_authored_state_and_does_not_infer_misconceptions():
    q,row=fixture()
    review=practice_review(q,row)
    review["walkthrough"]["frames"][0]["cells"][0]["value"]="mutated"
    assert q["practice_walkthrough"]["frames"][0]["cells"][0]["value"]=="1"
    q["practice_option_feedback"]["review_status"]="UNVERIFIED"
    assert "option_feedback" not in practice_review(q,row)
    q["assessment_only"]=None
    assert "walkthrough" not in practice_review(q,row)


def test_alternative_requires_two_distinct_reviewed_models_for_same_answer():
    q, row = fixture()
    alt = deepcopy(q["practice_walkthrough"])
    alt["title"] = "Direct calculation"
    alt["frames"][0]["caption"] = "Read the initial value directly"
    q["practice_optimized_walkthrough"] = alt
    assert practice_review(q, row)["optimized_walkthrough"]["title"] == alt["title"]
    assert practice_review(q, SimpleNamespace(**{**vars(row), "completed":False})) is None
    assert practice_review({**q, "assessment_only": True}, row) is None
    for bad in ({"answer":"1"}, {"review_status":"DRAFT"}, {"complexity":None},
                {"frames":q["practice_walkthrough"]["frames"]}, {"private_tests":["hidden"]}):
        q["practice_optimized_walkthrough"] = {**alt, **bad}
        assert "optimized_walkthrough" not in practice_review(q, row)


def test_reviewed_code_walkthrough_is_line_bound_and_only_post_answer():
    q,row=fixture()
    w=q["practice_walkthrough"]
    w["source"]={"language":"python","code":"x = 1\nx += 1"}
    for i,f in enumerate(w["frames"],1):f["source_line"]=i
    projection=practice_review(q,row)["walkthrough"]
    assert projection["source"]==w["source"]
    assert projection["frames"][1]["source_line"]==2
    assert projection["execution_verified"] is False
    assert practice_review(q,SimpleNamespace(**{**vars(row),"completed":False})) is None
    for patch in ({"source":{"language":"python","code":"x=1","hidden_tests":[]}},
                  {"source":{"language":"python","code":"x=1"}},
                  {"source":None},{"review_status":"UNVERIFIED"}):
        assert validate_walkthrough({**w,**patch},"2") is None
    w["frames"][0]["source_line"]=True
    assert validate_walkthrough(w,"2") is None
