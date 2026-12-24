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
    # Exercise a realistic mixed catalog, not only tiny MCQ objects.
    for item in items[:8000]:
        item.pop("options")
        item["format"] = "code"
    output=tmp_path/"content"
    manifest=pack(items,output)
    assert manifest["count"]==10000
    ids=set()
    code_count=0
    for shard in manifest["shards"].values():
        f=output/"objects"/(shard+".json")
        assert f.stat().st_size<=MAX_BYTES
        for row in json.loads(f.read_bytes())["entries"]:
            assert row["id"] not in ids
            ids.add(row["id"])
            raw=(output/"objects"/(row["hash"]+".json")).read_bytes()
            assert hashlib.sha256(raw).hexdigest()==row["hash"]
            payload=json.loads(raw)
            assert payload["id"]==row["id"]
            code_count += payload.get("format") == "code"
    assert len(ids)==10000 and code_count==8000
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


def test_coding_statement_public_projection_strips_all_execution_and_answer_data(tmp_path):
    from scripts.export_public_content import validate_projection
    source = {"assessment_only": False}
    resolved = {"id":"coding.sample", "version":"v1", "format":"code",
                "question":"Example statement", "title":"Example",
                "skill_id":"dsa.arrays", "difficulty":"easy",
                "trust_status":"TRUSTED", "serving_status":"PUBLISHED",
                "hidden_test_cases":[{"input":"private","expected":"private"}],
                "visible_test_cases":[{"input":"visible","expected":"visible"}],
                "starter_code":"private", "reference_solution":"private",
                "function_name":"private", "options":["private"], "correct_index":0,
                "hints":["Private hint"],
                "practice_visuals":{"version":"practice-visual-v1","review_status":"HUMAN_REVIEWED",
                    "neutral":{"layout":"array","caption":"Illustrative state",
                               "cells":[{"label":"index","value":"0"}]},
                    "hints":[None],"solution":None}}
    projected = project_question(source,resolved,{})
    assert set(projected) == {"kind","id","version","format","title","skill_id","mode","prompt","difficulty","neutral"}
    assert projected["format"] == "code"
    assert "private" not in json.dumps(projected)
    assert projected["neutral"] == resolved["practice_visuals"]["neutral"]
    validate_projection(projected)
    manifest = pack([projected,question(1)],tmp_path/"mixed")
    assert manifest["count"] == 2
    for key in ("options","correct_index","solution","starter_code","hidden_test_cases","hints","browser_function"):
        with pytest.raises(ValueError,match="Unexpected public question fields"):
            validate_projection({**projected,key:[]})
    for raw in ({},{ "assessment_only":True},{"assessment_only":False,"cognitive_protocol":{}},
                {"assessment_only":False,"cognitive_check":{}}):
        with pytest.raises(ValueError):
            project_question(raw,resolved,{})
    with pytest.raises(ValueError,match="trusted and published"):
        project_question(source,{**resolved,"trust_status":"UNVERIFIED"},{})
    with pytest.raises(ValueError,match="Only reviewed"):
        project_question(source,{**resolved,"format":"sql"},{})
    resolved["practice_visuals"]["review_status"]="UNVERIFIED"
    assert "neutral" not in project_question(source,resolved,{})
