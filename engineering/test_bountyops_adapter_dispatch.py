import json, subprocess, tempfile, unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from bountyops_adapter_dispatch import TrustedAdapterDispatcher, DispatchBundle
from bountyops_adapter_registry import CapabilitySnapshot, TrustedAdapterRegistry
from bountyops_authority import canonical
from bountyops_behavior_exec import PythonCase, PythonPlan, ReceiptBoundPythonExecutor
from bountyops_check_catalog import CheckDefinition, TrustedCheckCatalog
from bountyops_repository import FilePolicy, Repository
from bountyops_sandbox import CandidateSandbox, SandboxResult
from bountyops_workspace import CandidateWorkspace
KEY=b"d"*32; CHILD=b"e"*32

def enabled_catalog(py=True,web=False):
    base=TrustedCheckCatalog(); out=[]
    for cid in base.check_ids:
        d=base.definition(cid); enabled=(py if cid=="behavior.python.tests" else web if cid=="behavior.web.tests" else d.enabled)
        out.append(CheckDefinition(d.check_id,d.version,d.adapter,d.scope,enabled))
    return TrustedCheckCatalog(out)

class DispatchTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); root=Path(self.t.name); repo=root/"repo"; repo.mkdir()
        subprocess.run(["git","init","-q",str(repo)],check=True); subprocess.run(["git","-C",str(repo),"config","user.email","x@y.invalid"],check=True); subprocess.run(["git","-C",str(repo),"config","user.name","T"],check=True)
        (repo/"app.py").write_text("print('base')\n"); subprocess.run(["git","-C",str(repo),"add","app.py"],check=True); subprocess.run(["git","-C",str(repo),"commit","-qm","b"],check=True)
        self.repo=Repository(repo); self.commit=subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip(); self.policy=FilePolicy(("app.py",)); old=self.repo.inspect(self.commit,self.policy).files[0].sha256
        self.candidate=self.repo.create(self.commit,self.policy,canonical({"schema":1,"changes":[{"path":"app.py","before_sha256":old,"replacement":"print('ok')\n"}]})); self.parent=root/"w"; self.parent.mkdir(mode=0o700)
        self.catalog=enabled_catalog(); self.registry=TrustedAdapterRegistry(self.catalog); self.caps=CapabilitySnapshot(("sandbox.python",)); self.sandbox=CandidateSandbox(enabled=True)
        self.child=ReceiptBoundPythonExecutor(CHILD,catalog=self.catalog,sandbox=self.sandbox); self.plan=PythonPlan("behavior.python.tests","app.py",(PythonCase(b"",b"ok\n"),))
    def tearDown(self): self.t.cleanup()
    def ws(self): return CandidateWorkspace(self.repo,self.commit,self.policy,self.candidate,self.parent)
    def dispatcher(self,**kw): return TrustedAdapterDispatcher(KEY,registry=kw.get("registry",self.registry),capabilities=kw.get("capabilities",self.caps),python_executor=kw.get("python_executor",self.child))
    def runseq(self,result): return [SandboxResult("EXECUTED",b"BOUNTYOPS_ISOLATION_PROBE_OK\n",returncode=0),result]
    def test_selected_python_dispatches_authenticated_child(self):
        d=self.dispatcher()
        with self.ws() as ws, patch.object(self.sandbox,"_execute",side_effect=self.runseq(SandboxResult("EXECUTED",b"ok\n",b"",0))):
            b=d.execute(ws,self.candidate,"behavior.python.tests",self.plan,issued_at=100); r=d.inspect(ws,self.candidate,"behavior.python.tests",self.plan,b,now=100)
            self.assertEqual(b.status,"PASS"); self.assertEqual(r["reason"],"trusted_child_pass"); self.assertFalse(b.release_authorized)
    def test_child_failure_propagates_without_becoming_pass(self):
        with self.ws() as ws, patch.object(self.sandbox,"_execute",side_effect=self.runseq(SandboxResult("EXECUTED",b"bad\n",b"",0))): self.assertEqual(self.dispatcher().execute(ws,self.candidate,"behavior.python.tests",self.plan,issued_at=1).status,"FAIL")
    def test_disabled_policy_never_calls_child(self):
        cat=enabled_catalog(False); reg=TrustedAdapterRegistry(cat); child=ReceiptBoundPythonExecutor(CHILD,catalog=cat,sandbox=self.sandbox); d=TrustedAdapterDispatcher(KEY,registry=reg,capabilities=self.caps,python_executor=child)
        with self.ws() as ws, patch.object(child,"execute") as run:
            self.assertEqual(d.execute(ws,self.candidate,"behavior.python.tests",self.plan,issued_at=1).status,"BLOCKED"); run.assert_not_called()
    def test_missing_capability_never_calls_child(self):
        d=self.dispatcher(capabilities=CapabilitySnapshot(()))
        with self.ws() as ws, patch.object(self.child,"execute") as run:
            self.assertEqual(d.execute(ws,self.candidate,"behavior.python.tests",self.plan,issued_at=1).status,"UNSUPPORTED"); run.assert_not_called()
    def test_selected_but_unimplemented_web_is_unsupported(self):
        cat=enabled_catalog(True,True); reg=TrustedAdapterRegistry(cat); caps=CapabilitySnapshot(("browser.isolated","network.loopback-only","sandbox.python")); child=ReceiptBoundPythonExecutor(CHILD,catalog=cat,sandbox=self.sandbox); d=TrustedAdapterDispatcher(KEY,registry=reg,capabilities=caps,python_executor=child)
        with self.ws() as ws: self.assertEqual(d.execute(ws,self.candidate,"behavior.web.tests",None,issued_at=1).status,"UNSUPPORTED")
    def test_wrong_plan_kind_blocks_before_child(self):
        d=self.dispatcher()
        with self.ws() as ws, patch.object(self.child,"execute") as run:
            self.assertEqual(d.execute(ws,self.candidate,"behavior.python.tests",object(),issued_at=1).status,"BLOCKED"); run.assert_not_called()
    def test_missing_python_implementation_is_unsupported(self):
        d=TrustedAdapterDispatcher(KEY,registry=self.registry,capabilities=self.caps)
        with self.ws() as ws: self.assertEqual(d.execute(ws,self.candidate,"behavior.python.tests",self.plan,issued_at=1).status,"UNSUPPORTED")
    def test_executor_catalog_mismatch_rejected(self):
        with self.assertRaises(ValueError): TrustedAdapterDispatcher(KEY,registry=self.registry,capabilities=self.caps,python_executor=ReceiptBoundPythonExecutor(CHILD,sandbox=self.sandbox))
    def test_tampered_mac_and_status_rejected(self):
        d=self.dispatcher()
        with self.ws() as ws, patch.object(self.sandbox,"_execute",side_effect=self.runseq(SandboxResult("EXECUTED",b"ok\n",b"",0))):
            b=d.execute(ws,self.candidate,"behavior.python.tests",self.plan,issued_at=10)
            self.assertIsNone(d.inspect(ws,self.candidate,"behavior.python.tests",self.plan,replace(b,mac="0"*64),now=10)); self.assertIsNone(d.inspect(ws,self.candidate,"behavior.python.tests",self.plan,replace(b,status="FAIL"),now=10))
    def test_foreign_capability_snapshot_cannot_validate_evidence(self):
        d=self.dispatcher()
        with self.ws() as ws, patch.object(self.sandbox,"_execute",side_effect=self.runseq(SandboxResult("EXECUTED",b"ok\n",b"",0))):
            b=d.execute(ws,self.candidate,"behavior.python.tests",self.plan,issued_at=10); other=self.dispatcher(capabilities=CapabilitySnapshot(("extra.cap", "sandbox.python")))
            self.assertIsNone(other.inspect(ws,self.candidate,"behavior.python.tests",self.plan,b,now=10))
    def test_stale_evidence_rejected(self):
        d=self.dispatcher()
        with self.ws() as ws, patch.object(self.sandbox,"_execute",side_effect=self.runseq(SandboxResult("EXECUTED",b"ok\n",b"",0))):
            b=d.execute(ws,self.candidate,"behavior.python.tests",self.plan,issued_at=1); self.assertEqual(d.evaluate(ws,self.candidate,"behavior.python.tests",self.plan,b,now=10000),"BLOCKED")
    def test_forged_report_rejected(self):
        d=self.dispatcher()
        with self.ws() as ws, patch.object(self.sandbox,"_execute",side_effect=self.runseq(SandboxResult("EXECUTED",b"bad\n",b"",0))):
            b=d.execute(ws,self.candidate,"behavior.python.tests",self.plan,issued_at=1); o=json.loads(b.report); o["status"]="PASS"; forged=DispatchBundle(json.dumps(o,sort_keys=True,separators=(",",":")).encode(),b.mac,"PASS"); self.assertIsNone(d.inspect(ws,self.candidate,"behavior.python.tests",self.plan,forged,now=1))
    def test_release_claim_rejected(self):
        d=self.dispatcher()
        with self.ws() as ws:
            b=d.execute(ws,self.candidate,"behavior.python.tests",self.plan,issued_at=1); self.assertIsNone(d.inspect(ws,self.candidate,"behavior.python.tests",self.plan,replace(b,release_authorized=True),now=1))
    def test_unregistered_check_rejected(self):
        with self.ws() as ws, self.assertRaises(ValueError): self.dispatcher().execute(ws,self.candidate,"behavior.unknown",self.plan,issued_at=1)
    def test_no_candidate_command_surface(self):
        fields=TrustedAdapterDispatcher.__init__.__code__.co_varnames
        for x in ("command","argv","cwd","script","executable"): self.assertNotIn(x,fields)
    def test_invalid_configuration_rejected(self):
        with self.assertRaises(ValueError): TrustedAdapterDispatcher(b"x",registry=self.registry,capabilities=self.caps)
        with self.assertRaises(ValueError): TrustedAdapterDispatcher(KEY,registry=object(),capabilities=self.caps)
if __name__=="__main__": unittest.main()
