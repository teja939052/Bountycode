import gzip
import json
from collections import Counter
import pytest
from app.services.source_analysis import inspect_structure
from app.services.practice_walkthrough import validate_walkthrough
from scripts.build_pseudocode_teaching_traces import ROOT,build,draft,Unsupported
from scripts.question_visual_rollout import records


def test_all_sixty_pseudocode_models_are_source_bound_and_output_agrees():
    path=ROOT/"app/data/intake/cresnel_v1/question_visual_drafts/pseudocode_trace_v1.json.gz"
    with gzip.open(path,"rt",encoding="utf-8") as f:
        data=json.load(f)
    assert data==build()
    assert data["publication_authorized"] is False
    assert len(data["items"])==60 and data["blocked"]==[]
    assert sum(len(q["proposed_practice_walkthrough"]["frames"]) for q in data["items"])==1763
    assert any("intermediate events omitted" in f["caption"] for q in data["items"] for f in q["proposed_practice_walkthrough"]["frames"])
    for q in data["items"]:
        w=q["proposed_practice_walkthrough"]
        assert validate_walkthrough(w,w["answer"]) is None
        assert validate_walkthrough(w,w["answer"],expected_status="UNVERIFIED") is not None
        assert q["execution_verified"] is False


@pytest.mark.parametrize("source",["import os\nprint(1)","print(open('a'))","while True:\n    x = 1","print('x' * 999999999)","print(2)"])
def test_teaching_model_fails_closed_for_unsupported_or_mismatching_code(source):
    question={"question":"What is the output of the following code?\n\n"+source,"correct_answer":"1"}
    with pytest.raises(Unsupported):draft(question)


def test_real_dsa_reference_source_corpus_has_static_maps():
    path=ROOT/"app/data/intake/questions _json_files/BountyCode_DSA_500_Complete_Code_Draft.json"
    counts=Counter()
    for q in records(json.loads(path.read_text(encoding="utf-8-sig"))):
        for language,value in q["reference_implementations"].items():
            r=inspect_structure(value["source"],language)
            assert r["success"],(q["id"],language,r)
            assert r["execution_verified"] is False and all(not s["variables"] for s in r["steps"])
            counts[language]+=1
    assert counts=={"c":500,"cpp":500,"python":500,"java":500}
