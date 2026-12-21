import gzip
import json
from collections import Counter
import pytest
from app.services.practice_walkthrough import validate_walkthrough
from scripts.build_dsa_teaching_traces import ROOT,SOURCE,Unsupported,build,draft
from scripts.question_visual_rollout import records


def test_private_corpus_regenerates_and_never_passes_review_gate():
    path=ROOT/"app/data/intake/cresnel_v1/question_visual_drafts/dsa_workbook_trace_v1.json.gz"
    with gzip.open(path,"rt",encoding="utf-8") as f:archive=json.load(f)
    assert archive==build()
    assert archive["publication_authorized"] is False
    assert len(archive["items"])==493 and len(archive["blocked"])==7
    assert sum(len(x["proposed_practice_walkthrough"]["frames"]) for x in archive["items"])==25586
    assert any("intermediate events omitted" in f["caption"] for x in archive["items"] for f in x["proposed_practice_walkthrough"]["frames"])
    for row in archive["items"]:
        w=row["proposed_practice_walkthrough"]
        assert row["execution_verified"] is False
        assert validate_walkthrough(w,w["answer"]) is None
        assert validate_walkthrough(w,w["answer"],expected_status="UNVERIFIED") is not None


def test_actual_additional_workbook_fixtures_match_or_fail_closed():
    qs=records(json.loads((ROOT/SOURCE).read_text(encoding="utf-8-sig")))
    counts=Counter()
    for q in qs:
        for i in range(len(q.get("workbook_function_tests",[]))):
            try:draft(q,i);counts["matched"]+=1
            except (Unsupported,ValueError,TypeError,ArithmeticError,IndexError,KeyError,RecursionError) as e:
                assert "disagreement" not in str(e)
                counts["blocked"]+=1
    assert counts=={"matched":1595,"blocked":44}


@pytest.mark.parametrize("source",[
    "def f(a):\n    import os\n    return 1",
    "def f(a):\n    return open('x')",
    "def f(a):\n    while True: pass",
    "def f(a):\n    return [0]*999999999",
    "def f(a):\n    return 2",
])
def test_unsupported_or_mismatched_program_never_becomes_a_trace(source):
    q={"topic":"Test","reference_implementations":{"python":{"kind":"callable_function","source":source}},
       "workbook_function_tests":[{"arguments":[1],"expected":1,"result_encoding":"ret"}]}
    with pytest.raises(Unsupported):draft(q)


def test_loop_and_array_mutation_produce_real_modeled_result():
    source="def f(a,n):\n    for i in range(n):\n        a[i] += 1"
    q={"topic":"Increment","reference_implementations":{"python":{"kind":"callable_function","source":source}},
       "workbook_function_tests":[{"arguments":[[1,3],2],"expected":[2,4],"result_encoding":["array",0]}]}
    w,n=draft(q)
    assert n>=6
    assert w["answer"]=="[2,4]"
    assert any(f["source_line"]==3 and any(c["value"]=="[2, 4]" for c in f["cells"]) for f in w["frames"])
