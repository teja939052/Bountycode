import json
from dataclasses import replace
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from bountyops_authority import canonical
from bountyops_behavior_exec import PythonCase, PythonPlan, ReceiptBoundPythonExecutor, MAX_AGE
from bountyops_behavior_suite import TrustedBehaviorSuite, TrustedBehaviorSuiteExecutor, SuiteBundle
from bountyops_check_catalog import CheckDefinition, TrustedCheckCatalog
from bountyops_repository import FilePolicy, Repository
from bountyops_sandbox import CandidateSandbox, SandboxResult
from bountyops_workspace import CandidateWorkspace

KEY=b"s"*32
CHILD=b"e"*32

class TrustedBehaviorSuiteTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.root=Path(self.temp.name); repo=self.root/"repo"; repo.mkdir()
        subprocess.run(["git","init","-q",str(repo)],check=True)
        subprocess.run(["git","-C",str(repo),"config","user.email","test@example.invalid"],check=True)
        subprocess.run(["git","-C",str(repo),"config","user.name","Test"],check=True)
        (repo/"a.py").write_text("print('A:'+input())\n",encoding="utf-8")
        (repo/"b.py").write_text("print('B:'+input())\n",encoding="utf-8")
        subprocess.run(["git","-C",str(repo),"add","a.py","b.py"],check=True); subprocess.run(["git","-C",str(repo),"commit","-qm","base"],check=True)
        self.repo=Repository(repo); self.commit=subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip(); self.policy=FilePolicy(("a.py","b.py"))
        snap=self.repo.inspect(self.commit,self.policy); old={x.path:x.sha256 for x in snap.files}
        draft=canonical({"schema":1,"changes":[
            {"path":"a.py","before_sha256":old["a.py"],"replacement":"print('A2:'+input())\n"},
            {"path":"b.py","before_sha256":old["b.py"],"replacement":"print('B2:'+input())\n"}]})
        self.candidate=self.repo.create(self.commit,self.policy,draft); self.parent=self.root/"work"; self.parent.mkdir(mode=0o700)
        base=TrustedCheckCatalog(); checks=[]
        for cid in base.check_ids:
            d=base.definition(cid); checks.append(CheckDefinition(d.check_id,d.version,d.adapter,d.scope, True if cid=="behavior.python.tests" else d.enabled))
        self.catalog=TrustedCheckCatalog(checks)
        self.child=ReceiptBoundPythonExecutor(CHILD,catalog=self.catalog,sandbox=CandidateSandbox(enabled=True))
        self.runner=TrustedBehaviorSuiteExecutor(KEY,executor=self.child)
        self.p1=PythonPlan("behavior.python.tests","a.py",(PythonCase(b"x\n",b"A2:x\n"),))
        self.p2=PythonPlan("behavior.python.tests","b.py",(PythonCase(b"y\n",b"B2:y\n"),))
        self.suite=TrustedBehaviorSuite("core.python",(self.p1,self.p2))
    def tearDown(self):
        for w in reversed(getattr(self,"_active",[])):
            try: w.__exit__(None,None,None)
            except Exception: pass
        self.temp.cleanup()
    def workspace(self):
        w=CandidateWorkspace(self.repo,self.commit,self.policy,self.candidate,self.parent); w.__enter__()
        self._active=getattr(self,"_active",[]); self._active.append(w); return w
    def execute(self,w,suite=None,outputs=None):
        suite=self.suite if suite is None else suite
        outputs=[b"A2:x\n",b"B2:y\n"] if outputs is None else outputs
        probe=SandboxResult("EXECUTED",b"BOUNTYOPS_ISOLATION_PROBE_OK\n",b"",0)
        results=[]
        for x in outputs: results.extend([probe,SandboxResult("EXECUTED",x,b"",0)])
        with patch.object(self.child._sandbox,"_execute",side_effect=results):
            return self.runner.execute(w,self.candidate,suite,issued_at=100)
    def test_two_plan_suite_passes_with_complete_ordered_evidence(self):
        w=self.workspace(); b=self.execute(w)
        r=self.runner.inspect(w,self.candidate,self.suite,b,now=100)
        self.assertEqual("PASS",b.status); self.assertEqual([0,1],[x["index"] for x in r["results"]]); self.assertFalse(r["release_authorized"])
    def test_suite_definition_is_deterministic_and_rejects_duplicates(self):
        self.assertEqual(self.suite.sha256,TrustedBehaviorSuite("core.python",(self.p1,self.p2)).sha256)
        with self.assertRaises(ValueError): TrustedBehaviorSuite("core.python",(self.p1,self.p1))
        with self.assertRaises(ValueError): TrustedBehaviorSuite("X",(self.p1,))
    def test_failure_stops_suite_and_cannot_pass(self):
        bad=PythonPlan("behavior.python.tests","a.py",(PythonCase(b"x\n",b"wrong\n"),)); suite=TrustedBehaviorSuite("core.bad",(bad,self.p2)); w=self.workspace()
        b=self.execute(w,suite,outputs=[b"A2:x\n"]); r=self.runner.inspect(w,self.candidate,suite,b,now=100)
        self.assertEqual("FAIL",b.status); self.assertEqual(1,len(r["results"])); self.assertEqual("trusted_plan_failed",r["reason"])
    def test_blocked_child_stops_suite(self):
        child=ReceiptBoundPythonExecutor(CHILD,catalog=self.catalog,sandbox=CandidateSandbox(enabled=False)); runner=TrustedBehaviorSuiteExecutor(KEY,executor=child); w=self.workspace()
        b=runner.execute(w,self.candidate,self.suite,issued_at=100); self.assertEqual("BLOCKED",runner.evaluate(w,self.candidate,self.suite,b,now=100))
    def test_candidate_cannot_choose_commands_or_assertions(self):
        self.assertFalse(json.loads(canonical({"candidate_commands":False}).decode())["candidate_commands"])
        self.assertNotIn("command",self.suite.__dataclass_fields__); self.assertNotIn("expected",self.suite.__dataclass_fields__)
    def test_tampered_aggregate_report_fails_closed(self):
        w=self.workspace(); b=self.execute(w); data=json.loads(b.report); data["suite_id"]="tampered"
        forged=replace(b,report=canonical(data)); self.assertIsNone(self.runner.inspect(w,self.candidate,self.suite,forged,now=100))
    def test_forged_mac_fails_closed(self):
        w=self.workspace(); b=self.execute(w)
        self.assertEqual("BLOCKED",self.runner.evaluate(w,self.candidate,self.suite,replace(b,mac="0"*64),now=100))
    def test_stale_evidence_fails_closed(self):
        w=self.workspace(); b=self.execute(w)
        self.assertIsNone(self.runner.inspect(w,self.candidate,self.suite,b,now=100+MAX_AGE+1))
    def test_foreign_suite_definition_fails_closed(self):
        w=self.workspace(); b=self.execute(w); other=TrustedBehaviorSuite("core.other",(self.p1,self.p2))
        self.assertIsNone(self.runner.inspect(w,self.candidate,other,b,now=100))
    def test_reordered_plan_inventory_fails_closed(self):
        w=self.workspace(); b=self.execute(w); other=TrustedBehaviorSuite("core.python",(self.p2,self.p1))
        self.assertIsNone(self.runner.inspect(w,self.candidate,other,b,now=100))
    def test_foreign_candidate_fails_closed(self):
        w=self.workspace(); b=self.execute(w); snap=self.repo.inspect(self.commit,self.policy); old={x.path:x.sha256 for x in snap.files}; foreign=self.repo.create(self.commit,self.policy,canonical({"schema":1,"changes":[{"path":"a.py","before_sha256":old["a.py"],"replacement":"print('foreign')\n"}]}))
        self.assertIsNone(self.runner.inspect(w,foreign,self.suite,b,now=100))
    def test_workspace_mutation_after_execution_fails_closed(self):
        w=self.workspace(); b=self.execute(w); (w.path/"a.py").write_text("tamper",encoding="utf-8")
        self.assertIsNone(self.runner.inspect(w,self.candidate,self.suite,b,now=100))
    def test_child_evidence_digest_is_bound_into_manifest(self):
        w=self.workspace(); b=self.execute(w); data=json.loads(b.report); data["results"][0]["evidence_sha256"]="0"*64
        forged_report=canonical(data); forged=SuiteBundle(forged_report,b.mac,b.status,False)
        self.assertIsNone(self.runner.inspect(w,self.candidate,self.suite,forged,now=100))
    def test_invalid_child_result_is_blocked_not_pass(self):
        w=self.workspace()
        with patch.object(self.child,"execute",return_value=object()):
            b=self.runner.execute(w,self.candidate,self.suite,issued_at=100)
        self.assertEqual("BLOCKED",b.status)
    def test_constructor_rejects_untrusted_executor(self):
        with self.assertRaises(ValueError): TrustedBehaviorSuiteExecutor(KEY,executor=object())
        with self.assertRaises(ValueError): TrustedBehaviorSuiteExecutor(b"x",executor=self.child)

if __name__=="__main__": unittest.main()
