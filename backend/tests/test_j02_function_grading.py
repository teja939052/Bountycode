"""Typed function contract, private grading, actual fixed-language harnesses."""
from dataclasses import asdict
from pathlib import Path
import os
import shutil
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.services.code_executor import CodeExecutionEngine
from app.services.function_grading import VERSION, build_function_source, prepare_function_cases
from app.services.question_release import digest, resolve_release, public_question

FIXTURES = {
    "python": "def total(a, n):\n    return sum(a[:n])",
    "c": "int32_t total(int32_t *a, int32_t n) { int32_t s=0; for(int i=0;i<n;i++)s+=a[i]; return s; }",
    "cpp": "int32_t total(const std::vector<int32_t>& a, int32_t n) { int32_t s=0; for(int i=0;i<n;i++)s+=a[i]; return s; }",
    # Main.java is compiled by Docker. The fixed source-only JDK fixture
    # delegates from the first class to Main for hosts without javac.
    "java": "class Solution { static int total(int[] a,int n){int s=0;for(int i=0;i<n;i++)s+=a[i];return s;} public static void main(String[] a){Main.main(a);} }",
}
CONTRACT = {"version":VERSION,"parameters":["int32_array","int32"],"returns":"int32"}
CASES = [
    {"args":[[2,3],2],"expected":5,"is_hidden":False},
    {"args":[[],0],"expected":0,"is_hidden":True},
    {"args":[[-8,3],2],"expected":-4,"is_hidden":True},
]


def test_typed_contract_hash_and_private_projection():
    q = {"id":"fixture-function","type":"coding","topic":"loops","difficulty":"easy",
         "language":"java","question":"Return sum.","function_name":"total",
         "function_contract":CONTRACT,"visible_test_cases":CASES[:1],"hidden_test_cases":CASES[1:]}
    release = {"question_id":q["id"],"trust_status":"TRUSTED","serving_status":"PUBLISHED",
               "is_active":True,"content_hash":digest(q),"content_version":"v1",
               "canonical_skill_id":"coding.loops","estimated_minutes":2}
    resolved = resolve_release(q,release)
    assert resolved is not None
    dto = public_question(resolved)
    assert dto["function_contract"] == CONTRACT and dto["function_name"] == "total"
    assert "hidden_test_cases" not in dto and "visible_test_cases" not in dto
    changed = {**q,"function_contract":{**CONTRACT,"returns":"bool"}}
    assert resolve_release(changed,release) is None
    assert resolve_release(changed,{**release,"content_hash":digest(changed)}) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("language",list(FIXTURES))
async def test_fixed_function_harness_actual_toolchains(language,tmp_path):
    """Only exact, allowlisted test-author harnesses may run on this host."""
    parameters, returns, cases = prepare_function_cases(language,"total",CONTRACT,CASES)
    allowed = {build_function_source(FIXTURES[language],language,"total",parameters,returns,c["args"]) for c in cases}
    engine = CodeExecutionEngine.__new__(CodeExecutionEngine)
    async def runner(code, lang, stdin, timeout):
        assert code in allowed and lang == language and stdin == ""
        # Expected private values are not injected into the program.
        if lang == "python":
            path = tmp_path/"main.py"; path.write_text(code); cmd=[sys.executable,"-I",str(path)]
        elif lang == "java":
            path=tmp_path/"Main.java";path.write_text(code)
            java=shutil.which("java")
            assert java, "Java toolchain required"
            cmd=[java,"-Xmx96m",str(path)]
        else:
            compiler=shutil.which("gcc" if lang=="c" else "g++")
            assert compiler, "Native compiler required"
            path=tmp_path/("main.c" if lang=="c" else "main.cpp")
            path.write_text(code); exe=tmp_path/"fixed"
            result=subprocess.run([compiler,str(path),"-o",str(exe)],capture_output=True,text=True,timeout=15)
            assert result.returncode == 0, result.stderr
            cmd=[str(exe)]
        result=subprocess.run(cmd,capture_output=True,text=True,timeout=15,cwd=tmp_path)
        return {"success":result.returncode==0,"exit_code":result.returncode,
                "stdout":result.stdout,"stderr":result.stderr}
    # Run sequentially to ensure fixture paths are never concurrently edited.
    verdict = []
    for case in CASES:
        result = await engine.execute_against_test_cases(FIXTURES[language],language,[case],
            function_name="total",function_contract=CONTRACT,execute_case=runner)
        assert result["success"],result
        verdict.append(result["all_passed"])
        if case["is_hidden"]:
            assert result["results"][0]["actual"] == "[HIDDEN]"
    assert verdict == [True,True,False]


@pytest.mark.asyncio
@pytest.mark.parametrize("name,contract,cases",[
    ("total",None,CASES),("x);evil(",CONTRACT,CASES),
    ("total",{**CONTRACT,"returns":"float"},CASES),
    ("total",CONTRACT,[{"args":[[True],1],"expected":1}]),
    ("total",CONTRACT,[{"args":[[2],2],"expected":2}]),
])
async def test_invalid_contract_never_executes(name,contract,cases):
    engine=CodeExecutionEngine.__new__(CodeExecutionEngine)
    runner=AsyncMock()
    result=await engine.execute_against_test_cases("anything","c",cases,
        function_name=name,function_contract=contract,execute_case=runner)
    assert not result["success"] and "score" not in result
    runner.assert_not_awaited()


@pytest.mark.asyncio
async def test_function_grading_never_falls_back_even_for_visible_case(monkeypatch):
    from app.services import code_executor
    engine=CodeExecutionEngine.__new__(CodeExecutionEngine)
    engine.execute_code=AsyncMock()
    monkeypatch.setattr(code_executor,"get_settings",lambda:SimpleNamespace(DOCKER_SANDBOX_ENABLED=False))
    result=await engine.execute_against_test_cases(FIXTURES["python"],"python",CASES[:1],
        function_name="total",function_contract=CONTRACT)
    assert not result["success"] and "score" not in result
    engine.execute_code.assert_not_awaited()


@pytest.mark.skipif(os.environ.get("BOUNTYCODE_RUN_DOCKER_FIXTURES")!="1",reason="actual Docker required")
@pytest.mark.asyncio
@pytest.mark.parametrize("language",list(FIXTURES))
async def test_actual_docker_typed_function_batch(language,monkeypatch):
    from app.services import code_executor,docker_sandbox
    sandbox=docker_sandbox.DockerSandbox()
    monkeypatch.setattr(docker_sandbox,"get_docker_sandbox",lambda:sandbox)
    monkeypatch.setattr(code_executor,"get_settings",lambda:SimpleNamespace(
        DOCKER_SANDBOX_ENABLED=True,DOCKER_SANDBOX_NETWORK_DISABLED=True,DOCKER_SANDBOX_READ_ONLY_ROOTFS=True))
    engine=CodeExecutionEngine.__new__(CodeExecutionEngine)
    engine.execute_code=AsyncMock(side_effect=AssertionError("protected fallback"))
    try:
        outcome=await engine.execute_against_test_cases(FIXTURES[language],language,CASES,
            function_name="total",function_contract=CONTRACT,protected=True,timeout=20)
        assert outcome["success"] and outcome["passed_count"]==2,outcome
        assert all(row["input"]==row["expected"]==row["actual"]=="[HIDDEN]" for row in outcome["results"][1:])
        engine.execute_code.assert_not_awaited()
    finally:
        await sandbox.close()


@pytest.mark.asyncio
async def test_release_solve_uses_server_owned_function_and_checks_exact_release(monkeypatch):
    from app.routes import questions_solve as route
    from fastapi import HTTPException
    q = {"id":"fixture-function","version":"v1","format":"code","language":"java",
         "function_name":"total","function_contract":CONTRACT,
         "visible_test_cases":CASES[:1],"hidden_test_cases":CASES[1:]}
    get = AsyncMock(return_value=q)
    monkeypatch.setattr(route,"get_grading_question",get)
    judge=AsyncMock(return_value={"success":True,"passed_count":2,"total_count":3})
    monkeypatch.setattr(route,"CodeExecutionEngine",lambda:SimpleNamespace(execute_against_test_cases=judge))
    payload=route.SubmitAnswer(question_id=q["id"],answer=FIXTURES["java"],language="java")
    result=await route.submit_answer(payload,user={"id":"fixture"})
    assert result["score"] == 66.67 and result["mode"] == "formative"
    assert not result["solved"] and not result["xp_gained"]
    call=judge.await_args
    assert call.kwargs=={"protected":True,"function_name":"total","function_contract":CONTRACT}
    assert call.args[2]==CASES
    assert "args" not in str(result) and "expected" not in str(result)
    get.side_effect=[q,{**q,"hidden_test_cases":[*CASES[1:],CASES[0]]}]
    with pytest.raises(HTTPException) as stale:
        await route.submit_answer(payload,user={"id":"fixture"})
    assert stale.value.status_code==409


@pytest.mark.asyncio
async def test_compiler_sync_and_queued_function_contract(monkeypatch):
    from app.routes import compiler
    from app.services import code_execution_worker as worker_module
    judge=AsyncMock(return_value={"success":True,"passed_count":2,"total_count":3})
    monkeypatch.setattr(compiler,"is_feature_enabled",lambda _:True)
    monkeypatch.setattr(compiler.settings,"DOCKER_SANDBOX_ENABLED",False)
    monkeypatch.setattr(compiler.engine,"execute_against_test_cases",judge)
    req=compiler.ExecuteTestCasesRequest(code=FIXTURES["java"],language="java",test_cases=CASES,
        function_name="total",function_contract=CONTRACT)
    assert (await compiler.execute_test_cases(req,user={"id":"owner"}))["success"]
    assert judge.await_args.kwargs["function_contract"]==CONTRACT
    enqueue=AsyncMock(return_value="job")
    monkeypatch.setattr(compiler.job_queue,"enqueue",enqueue)
    req.async_mode=True
    assert (await compiler.execute_test_cases(req,user={"id":"owner"}))["status"]=="queued"
    job=enqueue.await_args.args[0]
    assert job.payload["function_contract"]==CONTRACT and job.user_id=="owner"
    worker=worker_module.CodeExecutionWorker.__new__(worker_module.CodeExecutionWorker)
    worker.engine=SimpleNamespace(execute_against_test_cases=judge)
    worker.ws_manager=SimpleNamespace(send_personal=AsyncMock())
    assert (await worker._handle_test_cases(job))["success"]
    assert judge.await_args.kwargs["function_contract"]==CONTRACT


@pytest.mark.asyncio
async def test_company_mock_grades_only_current_owned_typed_release(monkeypatch):
    from datetime import datetime, timezone, timedelta
    from uuid import uuid4
    from fastapi import HTTPException
    from app.routes import company_mocks as route
    from app.services import question_store
    q = {"id":"fixture-function","version":"v1","format":"code","language":"java",
         "function_name":"total","function_contract":CONTRACT,
         "visible_test_cases":CASES[:1],"hidden_test_cases":CASES[1:]}
    metadata = {"status":"in_progress","ends_at":(datetime.now(timezone.utc)+timedelta(minutes=5)).isoformat(),
                "questions":[{"id":q["id"],"version":"v1"}],"answers":[]}
    monkeypatch.setattr(route,"_load_owned_mock_session",AsyncMock(return_value=(None,metadata)))
    read = AsyncMock(side_effect=[q, {**q,"question":"changed"}])
    monkeypatch.setattr(question_store,"get_grading_question",read)
    judge=AsyncMock(return_value={"success":True,"passed_count":2,"total_count":3})
    monkeypatch.setattr(route,"CodeExecutionEngine",lambda:SimpleNamespace(execute_against_test_cases=judge))
    session=SimpleNamespace(execute=AsyncMock())
    with pytest.raises(HTTPException) as error:
        await route.submit_company_mock_answer(str(uuid4()),
            {"question_id":q["id"],"code":FIXTURES["java"],"language":"java"},
            {"id":str(uuid4())},session)
    assert error.value.status_code==409
    assert judge.call_args.kwargs["function_contract"]==CONTRACT
    assert judge.call_args.kwargs["protected"] is True
    assert read.call_args.kwargs["lock"] is True
    session.execute.assert_not_awaited()
