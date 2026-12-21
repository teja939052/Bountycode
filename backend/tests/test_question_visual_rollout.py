from scripts.question_visual_rollout import allocate, extract_examples, extract_cpu_timeline


def row(domain, identity, **patch):
    return dict(domain=domain,id=identity,source="bank.json",source_index=0,
                excluded=False,visual_frames_valid=False,walkthrough_valid=False,actions=[],**patch)


def test_target_slots_never_invent_or_cross_fill_missing_domain():
    rows=[row("dsa","a"),row("dsa","b"),row("extra","c")]
    batches,overflow=allocate({"dsa":1,"interview":2},rows,batch_size=2)
    assert [len(b["slots"]) for b in batches]==[2,1]
    assert [r["id"] for b in batches for r in b["slots"]]==["a",None,None]
    assert {r["id"] for r in overflow}=={"b","c"}


def test_example_extract_does_not_copy_answers_or_hidden_tests():
    q={"public_examples":[{"format":"illustrative_not_stdin","input_display":"[1,2]",
                           "output_display":"SECRET"}, {"format":"hidden","input_display":"SECRET"}],
       "hidden_tests":["SECRET"], "correct_answer":"SECRET"}
    frames=extract_examples(q)
    assert len(frames)==1
    assert frames[0]["cells"]==[{"label":"0","value":"1"},{"label":"1","value":"2"}]
    assert "SECRET" not in str(frames)
    q["public_examples"][0]["input_display"]="x"*181
    assert extract_examples(q)==[]


def test_cpu_visual_uses_authored_intervals_without_inferring_missing_states():
    q={"solution_trace":{"kind":"cpu_timeline","intervals":[
        {"process":"P1","start":0,"end":2},{"process":"P2","start":5,"end":7}]}}
    frames=extract_cpu_timeline(q)
    assert len(frames)==2
    assert frames[1]["cells"][-2]["value"]=="5"
    q["solution_trace"]["intervals"][1]["start"]=1
    assert extract_cpu_timeline(q)==[]


def test_system_trace_uses_explicit_states_and_fails_on_invalid_payload():
    from scripts.question_visual_rollout import extract_system_trace
    q={"solution_trace":{"kind":"page_trace","steps":[
        {"reference":1,"resident_pages":[1],"fault":True,"evicted":None},
        {"reference":1,"resident_pages":[1],"fault":False,"evicted":None}]}}
    frames=extract_system_trace(q)
    assert [f["caption"] for f in frames]==["Page fault","Page hit"]
    assert frames[1]["cells"][-1]["value"]=="1"
    q["solution_trace"]["steps"][1]["fault"]="false"
    assert extract_system_trace(q)==[]
