import gzip
import json
from collections import Counter
from copy import deepcopy
import pytest
from app.services.practice_visuals import validate_visual_bundle,practice_visuals,frame
from app.services.question_release import digest
from app.services.practice_walkthrough import validate_walkthrough
from scripts.build_question_visual_v2 import ROOT,DIR,build
from scripts.reasoning_visual_models import model,ModelMismatch
from scripts.explicit_pseudocode_models import explicit_model
from scripts.question_visual_rollout import records

def load():
    folder=ROOT/DIR/"v2"
    manifest=json.loads((folder/"manifest.json").read_text())
    batches=[]
    for i in range(1,6):
        with gzip.open(folder/f"batch_{i:02}.json.gz","rt",encoding="utf-8") as f:batches.append(json.load(f))
    return manifest,batches

def test_exact_regeneration_all_ten_thousand_source_bindings():
    manifest,batches=load()
    plan={"batches":[{"batch":b["batch"],"slots":[{**{k:x[k] for k in ("id","source","source_blob","source_index","source_sha256","domain")},
        "excluded":False,"visual_frames_valid":x["visual_binding"]=="existing_v1"} for x in b["items"]]} for b in batches]}
    restored,counts=build(plan)
    assert restored==batches and manifest["counts"]==counts
    assert manifest["publication_authorized"] is False
    assert [digest(b) for b in batches]==[x["sha256"] for x in manifest["batches"]]
    assert counts=={"computed_reasoning":1062,"draft_v2":5156,"existing_v1":4844,"explicit_pseudocode":100,
        "hint_frames":9529,"missing_authored_hints":1093,"neutral_frames":5736,"private_trace_references":367,
        "single_frame_solution":565,"solution_frames":14039,"static_ast_maps":100,"topic_hint_proposals":1093}
    assert len({x["id"] for b in batches for x in b["items"]})==10000
    for b in batches:
        for row in b["items"]:
            assert row["publication_authorized"] is False and row["execution_verified"] is False
            if row["visual_binding"]=="draft_v2":
                visual=row["proposed_practice_visuals"]
                assert validate_visual_bundle(visual,["x"]*len(visual["hints"])) is None
                assert validate_visual_bundle(visual,["x"]*len(visual["hints"]),expected_status="UNVERIFIED") is not None
            if "proposed_practice_walkthrough" in row:
                w=row["proposed_practice_walkthrough"]
                assert validate_walkthrough(w,w["answer"]) is None
                assert validate_walkthrough(w,w["answer"],expected_status="UNVERIFIED") is not None
                a=row["question_source_analysis"]
                assert a["source"]=="static_ast" and a["execution_verified"] is False
                assert all(not step["variables"] for step in a["steps"])

def test_reasoning_calculates_not_copies_key_and_omits_computed_graphic_from_neutral():
    q={"question":"Find the smaller angle between clock hands at 3:23.","answer":"36.5°"}
    kind,neutral,solution=model(q)
    assert kind=="clock_angle" and neutral[0].get("visual") is None
    assert solution[0]["visual"]=={"kind":"clock","hour":101.5,"minute":138}
    with pytest.raises(ModelMismatch):model({**q,"answer":"0°"})
    direction={"question":"Walk 37 m north, 14 m east and 32 m south. What is the straight-line distance, expressed as an unsimplified square root?","answer":"√221 m"}
    _,n,s=model(direction)
    assert n[0].get("visual") is None
    assert s[-1]["visual"]=={"kind":"coordinates","x":14,"y":5,"extent":37}
    assert model({"question":"Find the smaller angle between clock hands at 3:23.","answer":"36.5°"}) is not None

def test_strict_graphic_validation_rejects_extra_keys_invalid_range_and_nonfinite():
    f={"layout":"relation","caption":"Geometry","cells":[{"label":"x","value":"1"}]}
    assert frame({**f,"visual":{"kind":"clock","hour":0,"minute":180}})
    for g in ({"kind":"clock","hour":400,"minute":0},
        {"kind":"coordinates","x":2,"y":0,"extent":1},
        {"kind":"clock","hour":float("nan"),"minute":0},
        {"kind":"clock","hour":0,"minute":0,"answer":"hidden"}):
        assert frame({**f,"visual":g}) is None

def test_explicit_ast_model_never_runs_imports_and_checks_output():
    q={"runtime":"Python-like pseudocode; Python 3 semantics","question_code":"a=[1,2]\nprint(a[0])","correct_answer":"1"}
    assert explicit_model(q)["answer"]=="1"
    with pytest.raises(ValueError):explicit_model({**q,"correct_answer":"2"})
    with pytest.raises(ValueError):explicit_model({**q,"question_code":"import os\nprint(1)"})
