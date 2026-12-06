from copy import deepcopy
import pytest
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_public import public_lesson_content

def source():
    return {"lesson_id":"example","title":"Percentages","version":"1",
            "concept_explanation":{"title":"Percent means per hundred","text":"A percentage is a fraction of 100."},
            "worked_example":{"title":"Worked example","steps":["25/100 = 0.25"]},
            "interactive_practice":[{"id":"p1","question":"Choose zero","options":[0,1],"correct_index":0,"explanation":"Zero."}],
            "assessment":[{"id":"a1","question":"Choose two","options":[1,2],"correct_index":1}],
            "deterministic_answer_key":{"p1":0,"a1":1}}

def test_legacy_adapter_keeps_stable_step_and_assessment_ids():
    raw=source()
    original=deepcopy(raw)
    lesson=adapt_for_lesson_player(raw,"alias")
    assert lesson["slug"]=="alias"
    assert lesson["steps"][0]["step_type"]=="explain"
    assert lesson["steps"][-1]["step_id"]=="p1"
    assert lesson["steps"][-1]["correct_index"]==0
    assert lesson["steps"][-1]["options"]==["0","1"]
    assert lesson["assessment"]["questions"][0]["step_id"]=="a1"
    assert lesson["xp_reward"]==0
    assert raw==original
    public=public_lesson_content(lesson)
    assert "correct_index" not in public["steps"][-1]
    assert "correct_index" not in public["assessment"]["questions"][0]
    assert "explanation" not in public["assessment"]["questions"][0]
    assert lesson["assessment"]["questions"][0]["correct_index"]==1

def test_missing_key_fails_without_inference():
    raw=source()
    del raw["assessment"][0]["correct_index"]
    with pytest.raises(ValueError):
        adapt_for_lesson_player(raw,"alias")

def test_native_steps_are_copied():
    raw={"steps":[{"step_id":"x","title":"Intro"}],"title":"Native"}
    out=adapt_for_lesson_player(raw,"native")
    out["steps"][0]["title"]="Changed"
    assert raw["steps"][0]["title"]=="Intro"

def test_legacy_answer_key_is_not_in_public_projection():
    assert "deterministic_answer_key" not in public_lesson_content(source())
