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


def test_reviewed_frame_only_visuals_keep_answer_material_private():
    q = item()
    q["practice_visuals"]["solution"] = None
    before = practice_visuals(q, hints_used=0, answered=False)
    assert before == {"neutral": q["practice_visuals"]["neutral"], "hints": []}
    after = practice_visuals(q, hints_used=1, answered=True)
    assert len(after["hints"]) == 1
    assert "solution" not in after
    after["neutral"]["cells"][0]["value"] = "mutated"
    assert q["practice_visuals"]["neutral"]["cells"][0]["value"] == "1"


def test_non_null_invalid_lab_still_fails_closed():
    q = item()
    q["practice_visuals"]["solution"]["scenarios"].clear()
    assert practice_visuals(q, hints_used=0, answered=False) is None
    q["practice_visuals"]["solution"] = {}
    assert practice_visuals(q, hints_used=2, answered=True) is None


def test_duplicate_hint_frames_are_not_revealed_out_of_order():
    from app.services.formative_hints import formative_hint_indices
    q = item()
    q["hints"] = ["Notice x", "notice x", "Compare"]
    frame = q["practice_visuals"]["neutral"]
    q["practice_visuals"]["hints"] = [frame, {**frame, "caption": "Repeated"}, None]
    assert practice_visuals(q, hints_used=2, answered=False,
        hint_indices=formative_hint_indices(q))["hints"] == [frame, None]


def test_one_case_is_post_answer_practice_only_not_a_repair_lab():
    from app.services.cognitive_lab import validate_lab, validate_question_lab
    q = item()
    lab = q["practice_visuals"]["solution"]
    lab["scenarios"].pop()
    assert validate_lab(lab) is None
    assert validate_question_lab(lab) == lab
    assert "solution" not in practice_visuals(q, hints_used=1, answered=False)
    assert practice_visuals(q, hints_used=1, answered=True)["solution"] == lab
    lab["scenarios"][0]["steps"][0]["options"] = ["same", "same"]
    assert validate_question_lab(lab) is None
    assert practice_visuals(q, hints_used=1, answered=True) is None


def test_v2_sequences_survive_review_and_are_unlocked_by_original_hint_index():
    q=item()
    f=q["practice_visuals"]["neutral"]
    a={**f,"caption":"Second given view"}
    h={**f,"caption":"Second hint page"}
    secret={**f,"caption":"Post-answer reasoning"}
    q["hints"]=["Notice x","notice x","Compare"]
    q["practice_visuals"]={"version":"practice-visual-v2","review_status":"HUMAN_REVIEWED",
       "neutral":[f,a],"hints":[[f,h],[secret],None],"solution":None,"solution_sequence":[secret]}
    from app.services.formative_hints import formative_hint_indices
    indices=formative_hint_indices(q)
    before=practice_visuals(q,hints_used=0,answered=False,hint_indices=indices)
    assert before["neutral_sequence"]==[f,a] and before["hint_sequences"]==[]
    assert "solution_sequence" not in before and "Post-answer reasoning" not in str(before)
    after_hint=practice_visuals(q,hints_used=2,answered=False,hint_indices=indices)
    assert after_hint["hint_sequences"]==[[f,h],None]
    assert "Post-answer reasoning" not in str(after_hint)
    after=practice_visuals(q,hints_used=2,answered=True,hint_indices=indices)
    assert after["solution_sequence"]==[secret]
    assert "practice_visuals" not in public_question(q)
    q["practice_visuals"]["solution_sequence"][0]["hidden_keys"]=["secret"]
    assert practice_visuals(q,hints_used=0,answered=False) is None
