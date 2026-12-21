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
    assert counts=={"computed_reasoning":1298,"draft_v2":5156,"existing_v1":4844,"explicit_pseudocode":100,
        "hint_frames":9529,"missing_authored_hints":1093,"neutral_frames":5736,"private_trace_references":367,
        "single_frame_solution":350,"single_frame_with_multiframe_walkthrough":20,"solution_frames":14707,"static_ast_maps":100,"topic_hint_proposals":1093}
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

@pytest.mark.parametrize("question,answer,kind",[
    ("Find the next letter (wrap after Z): X, Z, B, ?", "D", "assumed_alphabet_step"),
    ("Given int a[4] = {3, 6, 9, 12}; what is *(a+2)?", "9", "c_array_pointer"),
    ("What is 13u & 7u?", "5", "c_unsigned_and"),
    ("How many times does the body execute in for(int i=10; i>=2; i-=3)?", "3", "c_descending_loop"),
    ("Given int rem(int a,int b) {return a%b;} what is rem(23,5)?", "3", "c_remainder"),
    ("What is printed by `int a=7, b=3; std::cout << a / b;`?", "2", "cpp_integer_division"),
    ("In {AB→C,C→D,AB→D}, identify a redundant FD.", "AB→D is redundant because AB→C and C→D imply it.", "fd_redundancy"),
    ("A receiver has 128 KiB available for a constant 4 MiB/s input stream while its consumer pauses. How long can it pause from an empty buffer before the buffer becomes full?", "31.25 ms. 128 KiB / 4096 KiB/s = 0.03125 seconds.", "buffer_fill_time"),
])
def test_extended_models_derive_source_agreement(question,answer,kind):
    q={"question":question,"answer":answer}
    actual,neutral,solution=model(q)
    assert actual==kind and neutral and len(solution)>=2
    assert all(frame(x) is not None for x in neutral+solution)
    with pytest.raises(ModelMismatch):model({**q,"answer":"wrong"})

def test_extended_models_fail_closed_on_ambiguous_or_unsupported_input():
    for prompt in [
        "Find the next letter (wrap after Z): A, B, F, ?",
        "Given int a[2] = {1, 2}; what is *(a+2)?",
        "How many times does the body execute in for(int i=10; i>=2; i-=0)?",
        "What is printed by `int a=7, b=0; std::cout << a / b;`?",
    ]:
        assert model({"question":prompt,"answer":"2"}) is None

def test_literal_verbal_evidence_requires_unique_answer_option():
    q={"question":"The team reviewed the report. Next they will publish the report.\nWhat action is planned next?",
       "options":{"A":"publish the report","B":"cancel the meeting"},"answer":"A","answer_text":"publish the report"}
    kind,neutral,solution=model(q)
    assert kind=="literal_next_action_evidence" and len(solution)==2
    assert "publish the report" not in str(neutral)
    with pytest.raises(ModelMismatch):model({**q,"answer":"B"})
    assert model({**q,"options":{"A":"publish the report","B":"the report"}}) is None

def test_source_dataset_projection_deduplicates_and_checks_key():
    q={"question":"Using RA, project Branch from STUDENT. Give the result under set semantics.",
       "dataset_ids":["RA"],"answer":"π[Branch](STUDENT) = {(CSE),(ECE)}."}
    datasets={"RA":{"tables":{"STUDENT":{"columns":["SID","Name","Branch"],
        "rows":[[1,"Ravi","CSE"],[2,"Priya","ECE"],[3,"Arjun","CSE"]]}}}}
    kind,neutral,solution=model(q,datasets)
    assert kind=="relational_projection" and len(solution)==2
    assert [c["value"] for c in solution[-1]["cells"]]==["CSE","ECE"]
    assert model(q,{}) is None
    with pytest.raises(ModelMismatch):model({**q,"answer":"wrong"},datasets)
    stale=deepcopy(datasets);stale["RA"]["tables"]["STUDENT"]["rows"][1][2]="CSE"
    with pytest.raises(ModelMismatch):model(q,stale)

def test_java_dispatch_only_uses_visible_declarations():
    declarations='interface I { default String name(){return "I";} } static class A {public String name(){return "A";}} static class B extends A implements I {}'
    q={"question":"Predict the exact output: inherited class method versus default (Java 21).",
       "code":"System.out.print(new B().name());","question_declarations":declarations,
       "private_test_harness_support":"irrelevant","answer":"A"}
    kind,_,solution=model(q)
    assert kind=="java_class_method_precedence" and solution[-1]["cells"][0]["value"]=="A"
    assert model({**q,"question_declarations":""}) is None
    with pytest.raises(ModelMismatch):model({**q,"answer":"I"})
