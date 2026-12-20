import json
from dataclasses import replace
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from bountyops_authority import canonical
from bountyops_behavior_exec import ExecutionBundle, PythonCase, PythonPlan, ReceiptBoundPythonExecutor, MAX_AGE
from bountyops_check_catalog import CheckDefinition, TrustedCheckCatalog
from bountyops_repository import FilePolicy, Repository
from bountyops_sandbox import CandidateSandbox, SandboxResult
from bountyops_workspace import CandidateWorkspace

KEY=b"e"*32

class ReceiptBoundExecutionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.root=Path(self.temp.name); repo=self.root/"repo"; repo.mkdir()
        subprocess.run(["git","init","-q",str(repo)],check=True)
        subprocess.run(["git","-C",str(repo),"config","user.email","test@example.invalid"],check=True)
        subprocess.run(["git","-C",str(repo),"config","user.name","Test"],check=True)
        (repo/"app.py").write_text("name=input()\nprint('hello '+name)\n",encoding="utf-8")
        subprocess.run(["git","-C",str(repo),"add","app.py"],check=True); subprocess.run(["git","-C",str(repo),"commit","-qm","base"],check=True)
        self.repo=Repository(repo); self.commit=subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip(); self.policy=FilePolicy(("app.py",))
        snap=self.repo.inspect(self.commit,self.policy); old=snap.files[0].sha256
        draft=canonical({"schema":1,"changes":[{"path":"app.py","before_sha256":old,"replacement":"name=input()\nprint('hi '+name)\n"}]})
        self.candidate=self.repo.create(self.commit,self.policy,draft); self.parent=self.root/"work"; self.parent.mkdir(mode=0o700)
        base=TrustedCheckCatalog(); checks=[]
        for cid in base.check_ids:
            d=base.definition(cid); checks.append(CheckDefinition(d.check_id,d.version,d.adapter,d.scope, True if cid=="behavior.python.tests" else d.enabled))
        self.catalog=TrustedCheckCatalog(checks); self.sandbox=CandidateSandbox(enabled=True)
        self.plan=PythonPlan("behavior.python.tests","app.py",(PythonCase(b"Ada\n",b"hi Ada\n"),PythonCase(b"Lin\n",b"hi Lin\n")))
    def tearDown(self): self.temp.cleanup()
    def workspace(self): return CandidateWorkspace(self.repo,self.commit,self.policy,self.candidate,self.parent)
    def executor(self): return ReceiptBoundPythonExecutor(KEY,catalog=self.catalog,sandbox=self.sandbox)
    def results(self,*items):
        probe=SandboxResult("EXECUTED",b"BOUNTYOPS_ISOLATION_PROBE_OK\n",returncode=0)
        seq=[]
        for item in items: seq.extend([probe,item])
        return seq
    def test_controller_assertions_can_pass_complete_plan(self):
        ex=self.executor()
        with self.workspace() as ws, patch.object(self.sandbox,"_execute",side_effect=self.results(SandboxResult("EXECUTED",b"hi Ada\n",b"",0),SandboxResult("EXECUTED",b"hi Lin\n",b"",0))):
            b=ex.execute(ws,self.candidate,self.plan,issued_at=100); r=ex.inspect(ws,self.candidate,self.plan,b,now=100)
            self.assertEqual(b.status,"PASS"); self.assertEqual([x["status"] for x in r["cases"]],["PASS","PASS"]); self.assertFalse(b.release_authorized)
    def test_candidate_cannot_print_pass_to_mint_success(self):
        ex=self.executor()
        with self.workspace() as ws, patch.object(self.sandbox,"_execute",side_effect=self.results(SandboxResult("EXECUTED",b"PASS\n",b"",0))):
            one=PythonPlan("behavior.python.tests","app.py",(self.plan.cases[0],)); b=ex.execute(ws,self.candidate,one,issued_at=100)
            self.assertEqual(b.status,"FAIL")
    def test_nonzero_and_stderr_fail(self):
        for result in (SandboxResult("FAILED",b"hi Ada\n",b"",1),SandboxResult("EXECUTED",b"hi Ada\n",b"warning",0)):
            with self.subTest(result=result), self.workspace() as ws, patch.object(self.sandbox,"_execute",side_effect=self.results(result)):
                one=PythonPlan("behavior.python.tests","app.py",(self.plan.cases[0],)); self.assertEqual(self.executor().execute(ws,self.candidate,one,issued_at=100).status,"FAIL")
    def test_timeout_output_limit_and_unavailable_block(self):
        for state in ("TIMED_OUT","OUTPUT_LIMIT","UNAVAILABLE","BLOCKED"):
            with self.subTest(state=state), self.workspace() as ws, patch.object(self.sandbox,"_execute",side_effect=self.results(SandboxResult(state))):
                one=PythonPlan("behavior.python.tests","app.py",(self.plan.cases[0],)); self.assertEqual(self.executor().execute(ws,self.candidate,one,issued_at=100).status,"BLOCKED")
    def test_stops_after_first_failed_case(self):
        ex=self.executor()
        with self.workspace() as ws, patch.object(self.sandbox,"_execute",side_effect=self.results(SandboxResult("EXECUTED",b"wrong\n",b"",0))) as run:
            b=ex.execute(ws,self.candidate,self.plan,issued_at=100); r=ex.inspect(ws,self.candidate,self.plan,b,now=100)
            self.assertEqual(b.status,"FAIL"); self.assertEqual(len(r["cases"]),1); self.assertEqual(run.call_count,2)
    def test_disabled_adapter_never_executes(self):
        ex=ReceiptBoundPythonExecutor(KEY,sandbox=self.sandbox)
        with self.workspace() as ws, patch.object(self.sandbox,"run") as run:
            b=ex.execute(ws,self.candidate,self.plan,issued_at=100); self.assertEqual(b.status,"BLOCKED"); run.assert_not_called()
    def test_wrong_path_and_invalid_plans_rejected(self):
        for args in (("x","app.py",self.plan.cases),("behavior.python.tests","../app.py",self.plan.cases),("behavior.python.tests","app.py",())):
            with self.subTest(args=args),self.assertRaises(ValueError): PythonPlan(*args)
        with self.assertRaises(ValueError): PythonCase("x",b"x")
    def test_foreign_candidate_and_tampered_workspace_block(self):
        ex=self.executor()
        snap=self.repo.inspect(self.commit,self.policy); old=snap.files[0].sha256
        draft=canonical({"schema":1,"changes":[{"path":"app.py","before_sha256":old,"replacement":"print('other')\n"}]})
        other=self.repo.create(self.commit,self.policy,draft)
        with self.workspace() as ws:
            b=ex.execute(ws,other,self.plan,issued_at=100); self.assertEqual(b.status,"BLOCKED")
    def test_evidence_authentication_identity_and_freshness(self):
        ex=self.executor(); one=PythonPlan("behavior.python.tests","app.py",(self.plan.cases[0],))
        with self.workspace() as ws, patch.object(self.sandbox,"_execute",side_effect=self.results(SandboxResult("EXECUTED",b"hi Ada\n",b"",0))):
            b=ex.execute(ws,self.candidate,one,issued_at=100); self.assertEqual(ex.evaluate(ws,self.candidate,one,b,now=100),"PASS")
            self.assertIsNone(ex.inspect(ws,self.candidate,one,replace(b,mac="0"*64),now=100)); self.assertIsNone(ex.inspect(ws,self.candidate,one,b,now=100+MAX_AGE+1)); self.assertIsNone(ex.inspect(ws,self.candidate,one,b,now=99))
    def test_forged_complete_pass_rejected_without_valid_mac(self):
        ex=self.executor(); one=PythonPlan("behavior.python.tests","app.py",(self.plan.cases[0],))
        with self.workspace() as ws, patch.object(self.sandbox,"_execute",side_effect=self.results(SandboxResult("EXECUTED",b"wrong\n",b"",0))):
            b=ex.execute(ws,self.candidate,one,issued_at=100); obj=json.loads(b.report); obj["status"]="PASS"; obj["cases"][0]["status"]="PASS"
            forged=ExecutionBundle(json.dumps(obj,sort_keys=True,separators=(",",":")).encode("ascii"),b.mac,"PASS")
            self.assertIsNone(ex.inspect(ws,self.candidate,one,forged,now=100))
    def test_release_claim_rejected(self):
        ex=self.executor(); one=PythonPlan("behavior.python.tests","app.py",(self.plan.cases[0],))
        with self.workspace() as ws, patch.object(self.sandbox,"_execute",side_effect=self.results(SandboxResult("EXECUTED",b"hi Ada\n",b"",0))):
            b=ex.execute(ws,self.candidate,one,issued_at=100); self.assertIsNone(ex.inspect(ws,self.candidate,one,replace(b,release_authorized=True),now=100))
    def test_invalid_configuration_rejected(self):
        with self.assertRaises(ValueError): ReceiptBoundPythonExecutor(b"short")
        with self.assertRaises(ValueError): ReceiptBoundPythonExecutor(KEY,catalog=object())
        with self.assertRaises(ValueError): ReceiptBoundPythonExecutor(KEY,sandbox=object())

if __name__=="__main__": unittest.main()
