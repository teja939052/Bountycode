"""ATLAS source inventory and actual formative SQL service boundary tests.

No canonical questions or official hidden cases are generated; all fixtures are
public teaching examples. These tests deliberately do not certify mastery.
"""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import subprocess

import pytest
from app.content.curriculum.kinetic_intake import load_kinetic_intake
from app.content.curriculum.cs_sql_basics import SQL_BASICS_LESSON
from app.content.curriculum.binary_search import BINARY_SEARCH_LESSON
from app.content.lesson_access import lesson_available, lesson_skill_id
from app.content.lesson_player_adapter import adapt_for_lesson_player, project_sql_labs
from app.content.lesson_public import public_lesson_content
from app.services import lesson_service
from app.services.sql_engine import SQLEngine

DRAFTS = {slug: row for slug,row in load_kinetic_intake().items() if row["domain"] in {"dsa","sql","dbms"}}
CANDIDATES = {**DRAFTS, "cs_sql_basics":SQL_BASICS_LESSON, "dsa_binary_search_01":BINARY_SEARCH_LESSON}
LABS = [(slug,step) for slug,raw in CANDIDATES.items()
        for step in adapt_for_lesson_player(raw,slug)["steps"] if step["step_type"]=="sql_lab"]

def test_all_existing_atlas_drafts_project_and_fail_closed():
    assert Counter(x["domain"] for x in DRAFTS.values())=={"dsa":478,"sql":105,"dbms":85}
    assert len({x["planning_id"] for x in DRAFTS.values()})==668
    assert sum("language_lenses" in x["worked_example"] for x in DRAFTS.values())==474
    for slug,raw in CANDIDATES.items():
        adapted=adapt_for_lesson_player(raw,slug)
        projected=public_lesson_content(adapted)
        assert projected["mode"]=="formative" and projected["xp_reward"]==0
        assert lesson_skill_id(raw)==projected["skill_id"]
        assert not lesson_available(raw,slug,preview=False)
        assert [x["step_number"] for x in projected["steps"]]==list(range(1,len(projected["steps"])+1))
        assert all("correct_index" not in q for q in projected["assessment"]["questions"])
        assert raw["concept_explanation"]["text"].strip()
        assert raw["worked_example"]["explanation"].strip()
        assert raw["transfer_task"]["problem"].strip()
        for s in projected["steps"]:
            assert "expected_query" not in s and "schema_ddl" not in s and "seed_inserts" not in s

@pytest.mark.parametrize("slug,step",LABS,ids=[f"{s}-{step['step_id']}" for s,step in LABS])
@pytest.mark.asyncio
async def test_actual_sql_formative_service(slug,step,monkeypatch):
    monkeypatch.setattr(lesson_service,"preview_enabled",lambda:True)
    raw=CANDIDATES[slug]
    # Fixture source comes from the real registry content, not from the student.
    monkeypatch.setattr(lesson_service,"get_lesson_dict",lambda s:raw if s==slug else None)
    async def forbidden(*args,**kwargs):
        pytest.fail("Formative SQL must not write DB progress or evidence")
    monkeypatch.setattr(lesson_service,"_run",forbidden)
    result=await lesson_service.complete_step("student",slug,step["step_id"],answer=step["expected_query"])
    with sqlite3.connect(":memory:") as db:
        db.executescript(step["schema_ddl"]+step["seed_inserts"])
        expected=db.execute(step["expected_query"]).fetchall()
    assert result["correct"] is True and result["graded"] is True
    assert len(result["student_results"])==min(10,len(expected))
    assert [tuple(row.values()) for row in result["student_results"]]==expected[:10]
    assert not result["verified"] and not result["completed"] and result["xp_earned"]==0
    assert not {"expected_query","expected_results"} & result.keys()
    bad=await lesson_service.complete_step("student",slug,step["step_id"],answer="DELETE FROM orders")
    assert bad["correct"] is False and bad["xp_earned"]==0
    monkeypatch.setattr(lesson_service,"preview_enabled",lambda:False)
    with pytest.raises(ValueError,match="Lesson not found"):
        await lesson_service.complete_step("student",slug,step["step_id"],answer=step["expected_query"])

def test_duplicate_result_column_names_preserve_values():
    res=SQLEngine.verify_read_only_query("CREATE TABLE t(a INTEGER,b INTEGER);","INSERT INTO t VALUES(1,2);","SELECT a AS id,b AS id FROM t","SELECT a AS id,b AS id FROM t")
    assert res.is_correct and res.student_results==[{"id":1,"id_2":2}]

def test_self_join_teaching_trace_matches_actual_sql_rows():
    employees=[(1,None,"Asha"),(2,1,"Ben"),(3,1,"Chen"),(4,None,"Dev")]
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE employees(id INTEGER PRIMARY KEY, manager_id INTEGER REFERENCES employees(id), name TEXT NOT NULL)")
        db.executemany("INSERT INTO employees VALUES (?, ?, ?)",employees)
        actual=db.execute("SELECT e.id,e.name,m.id,m.name FROM employees e LEFT JOIN employees m ON e.manager_id=m.id ORDER BY e.id").fetchall()
    root=Path(__file__).resolve().parents[2]
    engine=(root/"frontend/src/components/bc2/content_enrichment_v2/engines.mjs").as_uri()
    proc=subprocess.run([
        "node","--input-type=module","--eval",
        "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
        "const values=JSON.parse(fs.readFileSync(0,'utf8'));"
        "console.log(JSON.stringify(runLab('sqlJoin',values).result));",engine,
    ],input=json.dumps({"employees":"1:NULL:Asha,2:1:Ben,3:1:Chen,4:NULL:Dev","mode":"LEFT"}),
       text=True,capture_output=True,check=True,timeout=15)
    model=json.loads(proc.stdout)
    flattened=[(left[0],left[1],*(right if right is not None else (None,None))) for left,right in model]
    assert flattened==actual==[
        (1,"Asha",None,None),(2,"Ben",1,"Asha"),(3,"Chen",1,"Asha"),(4,"Dev",None,None)
    ]

def test_cross_join_teaching_trace_matches_actual_sql_pairs():
    colors=[("red",),("blue",),("green",)]
    sizes=[("S",),("M",),("L",),("XL",)]
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE colors(name TEXT NOT NULL)")
        db.execute("CREATE TABLE sizes(label TEXT NOT NULL)")
        db.executemany("INSERT INTO colors VALUES (?)",colors)
        db.executemany("INSERT INTO sizes VALUES (?)",sizes)
        actual=db.execute("SELECT c.name,s.label FROM colors c CROSS JOIN sizes s ORDER BY c.rowid,s.rowid").fetchall()
    root=Path(__file__).resolve().parents[2]
    engine=(root/"frontend/src/components/bc2/content_enrichment_v2/engines.mjs").as_uri()
    proc=subprocess.run([
        "node","--input-type=module","--eval",
        "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
        "const values=JSON.parse(fs.readFileSync(0,'utf8'));"
        "console.log(JSON.stringify(runLab('sqlJoin',values).result));",engine,
    ],input=json.dumps({"left":"red,blue,green","right":"S,M,L,XL","mode":"CROSS"}),
       text=True,capture_output=True,check=True,timeout=15)
    model=json.loads(proc.stdout)
    assert [tuple(row) for row in model]==actual
    assert len(actual)==12

def test_full_outer_join_trace_matches_actual_sql_reconciliation():
    inventory=[("A",),("B",),("C",)]
    shipments=[("B",),("C",),("D",)]
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE inventory(item_id TEXT NOT NULL)")
        db.execute("CREATE TABLE shipments(item_id TEXT NOT NULL)")
        db.executemany("INSERT INTO inventory VALUES (?)",inventory)
        db.executemany("INSERT INTO shipments VALUES (?)",shipments)
        actual=db.execute("SELECT i.item_id,s.item_id FROM inventory i FULL OUTER JOIN shipments s ON i.item_id=s.item_id ORDER BY COALESCE(i.item_id,s.item_id)").fetchall()
    root=Path(__file__).resolve().parents[2]
    engine=(root/"frontend/src/components/bc2/content_enrichment_v2/engines.mjs").as_uri()
    proc=subprocess.run([
        "node","--input-type=module","--eval",
        "import fs from 'node:fs';const {runLab}=await import(process.argv[1]);"
        "const values=JSON.parse(fs.readFileSync(0,'utf8'));"
        "console.log(JSON.stringify(runLab('sqlJoin',values).result));",engine,
    ],input=json.dumps({"left":"A,B,C","right":"B,C,D","mode":"FULL"}),
       text=True,capture_output=True,check=True,timeout=15)
    model=json.loads(proc.stdout)
    assert [tuple(row) for row in model]==actual==[("A",None),("B","B"),("C","C"),(None,"D")]

def test_reject_unknown_dialect_and_invalid_fixture():
    lab=deepcopy(next(iter(CANDIDATES["cs_sql_basics"]["formative_sql_labs"])))
    lab["sql_dialect"]="postgres"
    with pytest.raises(ValueError,match="dialect"):
        project_sql_labs([lab],"x",1)
    lab["sql_dialect"]="sqlite"
    del lab["expected_query"]
    with pytest.raises(ValueError,match="fixture"):
        project_sql_labs([lab],"x",1)

def test_legacy_expected_query_is_redacted():
    raw={"steps":[{"step_id":"x","step_type":"sql_lab","schema_ddl":"CREATE TABLE demo(id INT);",
                    "seed_inserts":"INSERT INTO demo VALUES (1);","expected_query":"SELECT id FROM demo;",
                    "explanation":"Private explanation","schema_preview":"demo(id)","sample_data":"1"}]}
    step=public_lesson_content(raw)["steps"][0]
    assert set(step)=={"step_id","step_type","schema_preview","sample_data"}

@pytest.mark.asyncio
async def test_authenticated_sql_endpoint_preview(monkeypatch):
    from fastapi import FastAPI
    from httpx import ASGITransport, AsyncClient
    from app.middleware.auth import get_current_user
    from app.routes.lessons import router
    app=FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_user]=lambda:{"id":"00000000-0000-4000-8000-000000000001"}
    monkeypatch.setattr(lesson_service,"preview_enabled",lambda:True)
    slug="kinetic.sql.011.v2"
    async with AsyncClient(transport=ASGITransport(app=app),base_url="http://test") as client:
        lesson=await client.get(f"/api/v1/lessons/{slug}")
        assert lesson.status_code==200,lesson.text
        step=next(s for s in lesson.json()["steps"] if s["step_type"]=="sql_lab")
        assert "expected_query" not in step and "schema_ddl" not in step
        query="SELECT c.id,COUNT(o.id) FROM customers c LEFT JOIN orders o ON c.id=o.customer_id GROUP BY c.id ORDER BY c.id"
        result=await client.post("/api/v1/lessons/step",json={"lesson_id":slug,"step_id":step["step_id"],"answer":query})
        assert result.status_code==200,result.text
        payload=result.json()
        assert payload["correct"] is True and payload["xp_earned"]==0
        assert [tuple(x.values()) for x in payload["student_results"]]==[(1,2),(2,1),(3,0),(4,1)]
        monkeypatch.setattr(lesson_service,"preview_enabled",lambda:False)
        assert (await client.get(f"/api/v1/lessons/{slug}")).status_code==404

# The baseline compiler suite covers its locked 420 lenses. Cover the 54
# supplemental multilingual lenses as well, plus the Wave 01 replacement.
from app.content.curriculum.kinetic_intake import INTAKE
SUPPLEMENTAL={s for batch in json.loads((INTAKE/"kinetic_curriculum_v2_plan.json").read_text())["supplemental_batches"] for s in batch["lesson_ids"]}
EXTRA_CASES=[(slug,lang,lens["compile_standard"],i,case)
             for slug,row in CANDIDATES.items()
             if slug in SUPPLEMENTAL or slug=="dsa_binary_search_01"
             for lang,lens in row.get("worked_example",{}).get("language_lenses",{}).items()
             for i,case in enumerate(lens["teaching_cases"])]

@pytest.mark.parametrize("slug,lang,standard,index,case",EXTRA_CASES,ids=[f"{s}-{l}-{i}" for s,l,_,i,_ in EXTRA_CASES])
def test_supplemental_language_cases(slug,lang,standard,index,case,tmp_path):
    from tests.test_kinetic_language_examples import run_language_example
    run_language_example(lang,standard,case["code"],case["illustrative_output"],tmp_path)

def test_reference_query_has_same_read_only_boundary_and_budget():
    schema="CREATE TABLE t(a INTEGER);"
    seed="INSERT INTO t VALUES(1);"
    for reference in ("DELETE FROM t;","WITH RECURSIVE seq(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM seq) SELECT SUM(x) FROM seq"):
        result=SQLEngine.verify_read_only_query(schema,seed,reference,"SELECT a FROM t",timeout_seconds=0.02)
        assert not result.is_correct and result.error_message.startswith("Lesson data error:")

def test_sql_result_table_is_json_safe():
    query="SELECT x'ff' AS binary_value, 1e999 AS large_value"
    res=SQLEngine.verify_read_only_query("CREATE TABLE t(a INTEGER);","INSERT INTO t VALUES(1);",query,query)
    assert res.is_correct and res.student_results==[{"binary_value":"0xff","large_value":"inf"}]
    json.dumps(res.student_results,allow_nan=False)
