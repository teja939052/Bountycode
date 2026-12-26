from copy import deepcopy
from app.services.practice_visuals import practice_visuals
from app.services.question_release import public_question

def item():
    frame={"layout":"array","caption":"Example","cells":[{"label":"x","value":"1"}]}
    step={"state":[{"label":"x","value":"1"}],"next_state":[{"label":"x","value":"2"}],
          "prompt":"After increment?","options":["1","2"],"correct_index":1,"explanation":"Add one"}
    lab={"version":"guided-trace-v1","title":"Trace","goal":"Understand increment",
         "scenarios":[{"label":"A","setup":"Start","steps":[step]},
                      {"label":"B","setup":"Start","steps":[deepcopy(step)]}]}
    return {"id":"fixture","format":"single","question":"Prompt","options":["1","2"],"correct_index":1,
            "assessment_only":False,"trust_status":"TRUSTED","serving_status":"PUBLISHED","hints":["Notice x","Compare"],
            "practice_visuals":{"version":"practice-visual-v1","review_status":"HUMAN_REVIEWED",
                                "neutral":frame,"hints":[frame,None],"solution":lab}}

def test_progressive_projection_and_post_attempt_solution():
    q=item()
    before=practice_visuals(q,hints_used=0,answered=False)
    assert before["hints"]==[] and "solution" not in before
    assert "correct_index" not in str(before)
    after_hint=practice_visuals(q,hints_used=1,answered=False)
    assert len(after_hint["hints"])==1 and "solution" not in after_hint
    after=practice_visuals(q,hints_used=2,answered=True)
    assert after["solution"]["scenarios"][0]["steps"][0]["correct_index"]==1
    assert "practice_visuals" not in public_question(q)

def test_reserved_and_unreviewed_content_fail_closed():
    q=item()
    for patch in ({"assessment_only":True},{"assessment_only":None},{"trust_status":"UNVERIFIED"},
                  {"serving_status":"UNPUBLISHED"},{"cognitive_check":{}},{"cognitive_protocol":{}}):
        assert practice_visuals({**q,**patch},hints_used=2,answered=True) is None
    q["practice_visuals"]["review_status"]="UNVERIFIED"
    assert practice_visuals(q,hints_used=2,answered=True) is None

def test_rejects_arbitrary_frame_keys_and_misaligned_hints():
    q=item()
    q["practice_visuals"]["neutral"]["correct_index"]=1
    assert practice_visuals(q,hints_used=0,answered=False) is None
    q=item()
    q["practice_visuals"]["hints"]=[]
    assert practice_visuals(q,hints_used=0,answered=False) is None

def test_labels_authored_visuals_and_rejects_static_sequences():
    q = item()
    result = practice_visuals(q, hints_used=0, answered=False)
    assert result["provenance"] == "authored_model"
    assert result["execution_verified"] is False
    for scenario in q["practice_visuals"]["solution"]["scenarios"]:
        scenario["steps"][0]["next_state"] = scenario["steps"][0]["state"]
    assert practice_visuals(q, hints_used=0, answered=False) is None
