import json, subprocess, tempfile, unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from bountyops_adapter_dispatch import TrustedAdapterDispatcher
from bountyops_adapter_registry import CapabilitySnapshot,TrustedAdapterRegistry
from bountyops_authority import canonical
from bountyops_check_catalog import CheckDefinition,TrustedCheckCatalog
from bountyops_repo_test_exec import FunctionCase,RepositoryModule,RepositoryPythonPlan,ReceiptBoundRepositoryPythonExecutor
from bountyops_repo_verification_chain import TrustedRepositorySuite,TrustedRepositoryVerificationChain
from bountyops_repository import FilePolicy,Repository
from bountyops_sandbox import CandidateSandbox,SandboxResult
from bountyops_workspace import CandidateWorkspace
KEY=b'z'*32; DISPATCH=b'd'*32; CHILD=b'c'*32

def catalog(enabled=True):
 b=TrustedCheckCatalog(); return TrustedCheckCatalog(tuple(CheckDefinition(x.check_id,x.version,x.adapter,x.scope,enabled if x.check_id=='behavior.python.tests' else x.enabled) for x in (b.definition(i) for i in b.check_ids)))
class ChainTests(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory(); root=Path(self.t.name); repo=root/'repo'; repo.mkdir(); subprocess.run(['git','init','-q',str(repo)],check=True); subprocess.run(['git','-C',str(repo),'config','user.email','x@y.invalid'],check=True); subprocess.run(['git','-C',str(repo),'config','user.name','T'],check=True)
  (repo/'helper.py').write_text('def inc(x): return x+1\n'); (repo/'app.py').write_text('import helper\ndef calc(x): return helper.inc(x)*2\n'); subprocess.run(['git','-C',str(repo),'add','.'],check=True); subprocess.run(['git','-C',str(repo),'commit','-qm','base'],check=True)
  self.repo=Repository(repo); self.commit=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip(); self.policy=FilePolicy(('app.py','helper.py')); snap=self.repo.inspect(self.commit,self.policy); old=next(x for x in snap.files if x.path=='app.py').sha256
  self.candidate=self.repo.create(self.commit,self.policy,canonical({'schema':1,'changes':[{'path':'app.py','before_sha256':old,'replacement':'import helper\ndef calc(x): return helper.inc(x)*3\n'}]})); self.parent=root/'w'; self.parent.mkdir(mode=0o700)
  self.cat=catalog(); self.sandbox=CandidateSandbox(enabled=True); self.repoexec=ReceiptBoundRepositoryPythonExecutor(CHILD,catalog=self.cat,sandbox=self.sandbox); self.registry=TrustedAdapterRegistry(self.cat); self.caps=CapabilitySnapshot(('sandbox.python',)); self.dispatch=TrustedAdapterDispatcher(DISPATCH,registry=self.registry,capabilities=self.caps,repository_python_executor=self.repoexec)
  self.plan=RepositoryPythonPlan('behavior.python.tests',(RepositoryModule('app','app.py'),RepositoryModule('helper','helper.py')),(FunctionCase('app','calc',b'[3]',b'12'),FunctionCase('helper','inc',b'[8]',b'9'))); self.suite=TrustedRepositorySuite('repo.core',(self.plan,)); self.chain=TrustedRepositoryVerificationChain(KEY,dispatcher=self.dispatch)
 def tearDown(self): self.t.cleanup()
 def ws(self): return CandidateWorkspace(self.repo,self.commit,self.policy,self.candidate,self.parent)
 def test_repository_plan_routes_through_dispatch_and_suite(self):
  with self.ws() as ws, patch.object(self.sandbox,'run',side_effect=[SandboxResult('EXECUTED',b'12\n',returncode=0),SandboxResult('EXECUTED',b'9\n',returncode=0)]):
   b=self.chain.execute(ws,self.candidate,self.suite,issued_at=100); self.assertEqual(b.status,'PASS'); r=self.chain.inspect(ws,self.candidate,self.suite,b,now=100); self.assertEqual(r['results'][0]['status'],'PASS')
 def test_repository_failure_propagates(self):
  with self.ws() as ws, patch.object(self.sandbox,'run',return_value=SandboxResult('EXECUTED',b'11\n',returncode=0)): self.assertEqual(self.chain.execute(ws,self.candidate,self.suite,issued_at=1).status,'FAIL')
 def test_disabled_policy_blocks_before_repository_executor(self):
  cat=catalog(False); reg=TrustedAdapterRegistry(cat); ex=ReceiptBoundRepositoryPythonExecutor(CHILD,catalog=cat,sandbox=self.sandbox); d=TrustedAdapterDispatcher(DISPATCH,registry=reg,capabilities=self.caps,repository_python_executor=ex); chain=TrustedRepositoryVerificationChain(KEY,dispatcher=d)
  with self.ws() as ws, patch.object(ex,'execute') as run: self.assertEqual(chain.execute(ws,self.candidate,self.suite,issued_at=1).status,'BLOCKED'); run.assert_not_called()
 def test_missing_capability_is_unsupported_without_execution(self):
  d=TrustedAdapterDispatcher(DISPATCH,registry=self.registry,capabilities=CapabilitySnapshot(()),repository_python_executor=self.repoexec); chain=TrustedRepositoryVerificationChain(KEY,dispatcher=d)
  with self.ws() as ws, patch.object(self.repoexec,'execute') as run: self.assertEqual(chain.execute(ws,self.candidate,self.suite,issued_at=1).status,'UNSUPPORTED'); run.assert_not_called()
 def test_missing_repository_implementation_is_unsupported(self):
  d=TrustedAdapterDispatcher(DISPATCH,registry=self.registry,capabilities=self.caps); chain=TrustedRepositoryVerificationChain(KEY,dispatcher=d)
  with self.ws() as ws: self.assertEqual(chain.execute(ws,self.candidate,self.suite,issued_at=1).status,'UNSUPPORTED')
 def test_wrong_repository_plan_cannot_be_substituted(self):
  with self.assertRaises(ValueError): TrustedRepositorySuite('repo.core',(object(),))
 def test_duplicate_plan_rejected(self):
  with self.assertRaises(ValueError): TrustedRepositorySuite('repo.core',(self.plan,self.plan))
 def test_tampered_suite_mac_rejected(self):
  with self.ws() as ws, patch.object(self.sandbox,'run',side_effect=[SandboxResult('EXECUTED',b'12\n',returncode=0),SandboxResult('EXECUTED',b'9\n',returncode=0)]):
   b=self.chain.execute(ws,self.candidate,self.suite,issued_at=100); self.assertEqual(self.chain.evaluate(ws,self.candidate,self.suite,replace(b,mac='0'*64),now=100),'BLOCKED')
 def test_forged_suite_status_rejected(self):
  with self.ws() as ws, patch.object(self.sandbox,'run',return_value=SandboxResult('EXECUTED',b'11\n',returncode=0)):
   b=self.chain.execute(ws,self.candidate,self.suite,issued_at=100); self.assertIsNone(self.chain.inspect(ws,self.candidate,self.suite,replace(b,status='PASS'),now=100))
 def test_stale_suite_evidence_rejected(self):
  with self.ws() as ws, patch.object(self.sandbox,'run',side_effect=[SandboxResult('EXECUTED',b'12\n',returncode=0),SandboxResult('EXECUTED',b'9\n',returncode=0)]):
   b=self.chain.execute(ws,self.candidate,self.suite,issued_at=1); self.assertEqual(self.chain.evaluate(ws,self.candidate,self.suite,b,now=10000),'BLOCKED')
 def test_workspace_mutation_invalidates_suite(self):
  ws=self.ws(); ws.__enter__()
  try:
   with patch.object(self.sandbox,'run',side_effect=[SandboxResult('EXECUTED',b'12\n',returncode=0),SandboxResult('EXECUTED',b'9\n',returncode=0)]): b=self.chain.execute(ws,self.candidate,self.suite,issued_at=100)
   (ws.path/'app.py').write_text('def calc(x): return 0\n'); self.assertEqual(self.chain.evaluate(ws,self.candidate,self.suite,b,now=100),'BLOCKED')
  finally:
   try: ws.close()
   except Exception: pass
 def test_dispatch_policy_binds_repository_executor(self):
  d2=TrustedAdapterDispatcher(DISPATCH,registry=self.registry,capabilities=self.caps)
  self.assertNotEqual(self.dispatch._policy,d2._policy)
 def test_repository_executor_catalog_mismatch_rejected(self):
  with self.assertRaises(ValueError): TrustedAdapterDispatcher(DISPATCH,registry=self.registry,capabilities=self.caps,repository_python_executor=ReceiptBoundRepositoryPythonExecutor(CHILD,sandbox=self.sandbox))
 def test_no_release_authority_or_command_surface(self):
  self.assertFalse(getattr(self.chain,'release_authorized',False)); self.assertNotIn('command',TrustedRepositoryVerificationChain.__init__.__code__.co_varnames); self.assertNotIn('command',TrustedAdapterDispatcher.__init__.__code__.co_varnames)
if __name__=='__main__': unittest.main()
