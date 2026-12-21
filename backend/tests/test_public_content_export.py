import hashlib
import json
import pytest
from scripts.export_public_content import approved_rows, pack, project_lesson, project_question

def test_public_approval_is_explicit():
    assert approved_rows({"schema_version":1,"approvals":[]}) == {}
    with pytest.raises(ValueError):
        approved_rows({"schema_version":1,"approvals":[{"kind":"question","id":"x"}]})

def test_reserved_question_never_exports():
    for raw in ({},{"assessment_only":True},{"assessment_only":False,"cognitive_check":{}},{"assessment_only":False,"cognitive_protocol":{}}):
        with pytest.raises(ValueError):
            project_question(raw,{"format":"single"},{})

def test_hash_addressed_pack_and_no_overwrite(tmp_path):
    item=question(1)
    output=tmp_path/"content"
    manifest=pack([item],output)
    assert manifest["count"]==1
    for file in (output/"objects").glob("*.json"):
        assert hashlib.sha256(file.read_bytes()).hexdigest()==file.stem
    with pytest.raises(ValueError):
        pack([item],output)


def question(i):
    return {"kind":"question","id":"sample."+str(i),"version":"1","title":"Sample "+str(i),
            "skill_id":"coding.variables","mode":"public_formative_read_only",
            "prompt":"Which value is "+str(i)+"?", "options":[str(i),str(i+1)],"difficulty":"easy"}


def test_pack_rejects_private_keys_and_nested_payloads(tmp_path):
    from scripts.export_public_content import validate_projection
    base = question(1)
    for extra in ({"correct_index":0},{"hidden_tests":[]},{"solution":"secret"},
                  {"options":[{"text":"answer","correct":True},"other"]}):
        with pytest.raises(ValueError):
            validate_projection({**base,**extra})
    phases = ("feel","discover","predict","build","break","transfer","return")
    lesson = {"kind":"lesson","id":"sample.lesson","version":"1","title":"Sample",
              "skill_id":"coding.variables","mode":"public_formative_read_only","objective":"Learn",
              "theme":"iris","scenes":[{"phase":p,"title":p,"narration":"Example"} for p in phases]}
    lesson["scenes"][2].update(prompt="Predict", options=["1","2"])
    validate_projection(lesson)
    lesson["scenes"][2]["correct_index"] = 0
    with pytest.raises(ValueError):
        pack([lesson],tmp_path/"invalid")
    assert not (tmp_path/"invalid").exists()


def test_pack_ten_thousand_distinct_questions(tmp_path):
    from scripts.export_public_content import MAX_BYTES
    items=[question(i) for i in range(10000)]
    output=tmp_path/"content"
    manifest=pack(items,output)
    assert manifest["count"]==10000
    ids=set()
    for shard in manifest["shards"].values():
        f=output/"objects"/(shard+".json")
        assert f.stat().st_size<=MAX_BYTES
        for row in json.loads(f.read_bytes())["entries"]:
            assert row["id"] not in ids
            ids.add(row["id"])
            raw=(output/"objects"/(row["hash"]+".json")).read_bytes()
            assert hashlib.sha256(raw).hexdigest()==row["hash"]
            assert json.loads(raw)["id"]==row["id"]
    assert len(ids)==10000
    catalog_ids=set()
    for bucket in manifest["catalog"].values():
        groups=json.loads((output/"objects"/(bucket+".json")).read_bytes())["groups"]
        for group in groups:
            assert group["count"]==10000
            assert len(group["pages"])==209
            for index, page_hash in enumerate(group["pages"],1):
                raw=(output/"objects"/(page_hash+".json")).read_bytes()
                assert len(raw)<=MAX_BYTES
                assert hashlib.sha256(raw).hexdigest()==page_hash
                page=json.loads(raw)
                assert page["page"]==index
                assert page["skill_id"]=="coding.variables"
                assert page["kind"]=="question"
                assert 1<=len(page["entries"])<=48
                for entry in page["entries"]:
                    assert entry["id"] not in catalog_ids
                    catalog_ids.add(entry["id"])
    assert catalog_ids==ids


def test_public_visual_is_neutral_only_and_sink_rejects_private_fields():
    from copy import deepcopy
    from scripts.export_public_content import validate_projection
    neutral={"layout":"array","caption":"Initial array","cells":[{"label":"0","value":"4"}]}
    step={"state":[{"label":"x","value":"1"}],"next_state":[{"label":"x","value":"2"}],
          "prompt":"Next value?","options":["1","2"],"correct_index":1,"explanation":"Increment"}
    lab={"version":"guided-trace-v1","title":"Trace","goal":"Understand increment",
         "scenarios":[{"label":"A","setup":"Start","steps":[step]},
                      {"label":"B","setup":"Compare","steps":[deepcopy(step)]}]}
    raw={"assessment_only":False}
    resolved={"id":"fixture","version":"1","format":"single","question":"Prompt","title":"Example",
              "skill_id":"coding.variables","options":["1","2"],"difficulty":"easy",
              "assessment_only":False,"trust_status":"TRUSTED","serving_status":"PUBLISHED",
              "hints":["Look at x"],"practice_visuals":{"version":"practice-visual-v1",
              "review_status":"HUMAN_REVIEWED","neutral":neutral,"hints":[neutral],"solution":lab}}
    projected=project_question(raw,resolved,{})
    assert projected["neutral"]==neutral
    assert "hints" not in projected and "solution" not in projected
    validate_projection(projected)
    projected["neutral"]["cells"][0]["correct_index"]=1
    with pytest.raises(ValueError):
        validate_projection(projected)
    resolved["practice_visuals"]["review_status"]="UNVERIFIED"
    assert "neutral" not in project_question(raw,resolved,{})


def test_v2_offline_projection_stays_v1_compatible_and_excludes_all_later_pages():
    from scripts.export_public_content import validate_projection
    f={"layout":"relation","caption":"Given","cells":[{"label":"x","value":"1"}],
       "visual":{"kind":"coordinates","x":0,"y":0,"extent":2}}
    hidden={**f,"caption":"Private page"}
    resolved={"id":"fixture","version":"1","format":"single","question":"Prompt",
        "skill_id":"coding.variables","options":["1","2"],"difficulty":"easy","assessment_only":False,
        "trust_status":"TRUSTED","serving_status":"PUBLISHED","hints":["Inspect x"],
        "practice_visuals":{"version":"practice-visual-v2","review_status":"HUMAN_REVIEWED",
            "neutral":[f,hidden],"hints":[[hidden]],"solution":None,"solution_sequence":[hidden]}}
    item=project_question({"assessment_only":False},resolved,{})
    assert set(item["neutral"])=={"layout","cells","caption"}
    assert "Private page" not in str(item) and "hint_sequences" not in item and "solution_sequence" not in item
    validate_projection(item)
    item["neutral"]=f
    with pytest.raises(ValueError):validate_projection(item)
