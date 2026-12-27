from app.services.revision_visuals import source_replay


def test_cpu_trace_preserves_each_source_interval_without_inference():
    raw = {"solution_trace":{"kind":"cpu_timeline","intervals":[
        {"process":"P1","start":0,"end":3},{"process":"P2","start":3,"end":8}],
        "metrics":[{"secret":"not projected"}]}}
    v = source_replay(raw)
    assert v["execution_verified"] is False
    assert len(v["frames"]) == 2
    assert v["frames"][1]["cells"] == [{"label":"Process","value":"P2"},
                                       {"label":"Start","value":"3"},{"label":"End","value":"8"}]
    assert "secret" not in str(v)


def test_page_and_disk_state_use_existing_data():
    raw = {"solution_trace":{"kind":"page_trace","steps":[
        {"reference":0,"resident_pages":[7,0],"fault":True,"evicted":None}]}}
    assert source_replay(raw)["frames"][0]["cells"][-1] == {"label":"Resident 1","value":"0"}
    raw = {"solution_trace":{"kind":"disk_head_path","cylinders":[53,98],"total_movement":45}}
    assert source_replay(raw)["frames"][1]["cells"][-1] == {"label":"Source total movement","value":"45"}


def test_explicit_arrow_text_and_no_fabricated_walkthrough():
    v = source_replay({"solution_trace":"HTTP → TCP → IP"})
    assert v["frames"][0]["layout"] == "flow"
    assert [c["value"] for c in v["frames"][0]["cells"]] == ["HTTP","TCP","IP"]
    assert source_replay({"explanation":"Generic source explanation"}) is None
    assert source_replay({"solution_trace":{"kind":"unknown","steps":[{}]}}) is None
    assert source_replay({"solution_trace":{"kind":"cpu_timeline","intervals":[
        {"process":"P1","start":0,"end":3,"hidden_test":"private"}]}}) is None
