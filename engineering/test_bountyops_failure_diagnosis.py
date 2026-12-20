import json, subprocess, tempfile, unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from bountyops_adapter_dispatch import TrustedAdapterDispatcher
from bountyops_adapter_registry import CapabilitySnapshot,TrustedAdapterRegistry
from bountyops_authority import canonical
from bountyops_check_catalog import CheckDefinition,TrustedCheckCatalog
from bountyops_failure_diagnosis import TrustedFailureDiagnoser
from bountyops_repo_test_exec import FunctionCase,RepositoryModule,RepositoryPythonPlan,ReceiptBoundRepositoryPythonExecutor
from bountyops_repo_verification_chain import TrustedRepositorySuite,TrustedRepositoryVerificationChain
from bountyops_repository import FilePolicy,Repository
from bountyops_sandbox import CandidateSandbox,SandboxResult
from bountyops_workspace import CandidateWorkspace

KEY=b'z'*32; DISPATCH=b'd'*32; CHILD=b'c'*32; DIAG=b'g'*32
def catalog(enabled=True):
 b=TrustedCheckCatalog()
 return TrustedCheckCatalog(tuple(CheckDefinition(x.check_id,x.version,x.adapter,x.scope,enabled if x.check_id=='behavior.python.tests' else x.enabled) for x in (b.definition(i) for i in b.check_ids)))

class DiagnosisTests(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory(); root=Path(self.t.name); repo=root/'repo'; repo.mkdir()
  subprocess.run(['git','init','-q',str(repo)],check=True); subprocess.run(['git','-C',str(repo),'config','user.email','x@y.invalid'],check=True); subprocess.run(['git','-C',str(repo),'config','user.name','T'],check=True)
  (repo/'helper.py').write_text('def inc(x): return x+1\n')
  (repo/'app.py').write_text('import helper\ndef calc(x): return helper.inc(x)*2\n')
  subprocess.run(['git','-C',str(repo),'add','.'],check=True); subprocess.run(['git','-C',str(repo),'commit','-qm','base'],check=True)
  self.repo=Repository(repo); self.commit=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip(); self.policy=FilePolicy(('app.py','helper.py'))
  snap=self.repo.inspect(self.commit,self.policy); old=next(x for x in snap.files if x.path=='app.py').sha256
  self.candidate=self.repo.create(self.commit,self.policy,canonical({'schema':1,'changes':[{'path':'app.py','before_sha256':old,'replacement':'import helper\ndef calc(x): return helper.inc(x)*3\n'}]}))
  self.parent=root/'w'; self.parent.mkdir(mode=0o700); self.cat=catalog(); self.sandbox=CandidateSandbox(enabled=True)
  self.ex=ReceiptBoundRepositoryPythonExecutor(CHILD,catalog=self.cat,sandbox=self.sandbox); reg=TrustedAdapterRegistry(self.cat)
  self.dispatch=TrustedAdapterDispatcher(DISPATCH,registry=reg,capabilities=CapabilitySnapshot(('sandbox.python',)),repository_python_executor=self.ex)
  self.plan=RepositoryPythonPlan('behavior.python.tests',(RepositoryModule('app','app.py'),RepositoryModule('helper','helper.py')),(FunctionCase('app','calc',b'[3]',b'12'),))
  self.suite=TrustedRepositorySuite('repo.core',(self.plan,)); self.chain=TrustedRepositoryVerificationChain(KEY,dispatcher=self.dispatch)
  self.diag=TrustedFailureDiagnoser(DIAG,chain=self.chain,executor=self.ex)
 def tearDown(self): self.t.cleanup()
 def ws(self): return CandidateWorkspace(self.repo,self.commit,self.policy,self.candidate,self.parent)
 def fail_suite(self,ws,stamp=100):
  with patch.object(self.sandbox,'run',return_value=SandboxResult('EXECUTED',b'18\n',returncode=0)):
   return self.chain.execute(ws,self.candidate,self.suite,issued_at=stamp)
 def pass_suite(self,ws,stamp=100):
  with patch.object(self.sandbox,'run',return_value=SandboxResult('EXECUTED',b'12\n',returncode=0)):
   return self.chain.execute(ws,self.candidate,self.suite,issued_at=stamp)
 def test_failed_suite_replayed_and_diagnosed(self):
  with self.ws() as ws:
   sb=self.fail_suite(ws)
   with patch.object(self.sandbox,'run',return_value=SandboxResult('EXECUTED',b'18\n',returncode=0)):
    b=self.diag.diagnose(ws,self.candidate,self.suite,sb,issued_at=100)
   self.assertEqual(b.status,'DIAGNOSED'); r=self.diag.inspect(ws,self.candidate,self.suite,sb,b,now=100)
   self.assertEqual(r['failures'][0]['function'],'calc'); self.assertEqual(r['hypotheses'][0]['module'],'app'); self.assertEqual(r['hypotheses'][0]['symbol'],'calc')
 def test_dependency_symbol_is_ranked(self):
  with self.ws() as ws:
   sb=self.fail_suite(ws)
   with patch.object(self.sandbox,'run',return_value=SandboxResult('EXECUTED',b'18\n',returncode=0)):
    b=self.diag.diagnose(ws,self.candidate,self.suite,sb,issued_at=100)
   r=json.loads(b.report); self.assertTrue(any(x['module']=='helper' and x['symbol']=='inc' for x in r['hypotheses']))
 def test_passed_suite_has_no_diagnosis(self):
  with self.ws() as ws:
   sb=self.pass_suite(ws); b=self.diag.diagnose(ws,self.candidate,self.suite,sb,issued_at=100)
   self.assertEqual(b.status,'NO_FAILURE'); self.assertEqual(json.loads(b.report)['hypotheses'],[])
 def test_tampered_suite_evidence_blocks(self):
  with self.ws() as ws:
   sb=self.fail_suite(ws); sb=replace(sb,mac='0'*64); b=self.diag.diagnose(ws,self.candidate,self.suite,sb,issued_at=100); self.assertEqual(b.status,'BLOCKED')
 def test_stale_suite_evidence_blocks(self):
  with self.ws() as ws:
   sb=self.fail_suite(ws,1); b=self.diag.diagnose(ws,self.candidate,self.suite,sb,issued_at=10000); self.assertEqual(b.status,'BLOCKED')
 def test_untrusted_diagnostic_replay_blocks(self):
  with self.ws() as ws:
   sb=self.fail_suite(ws)
   with patch.object(self.ex,'inspect',return_value=None): b=self.diag.diagnose(ws,self.candidate,self.suite,sb,issued_at=100)
   self.assertEqual(b.status,'BLOCKED')
 def test_replay_without_case_failure_is_insufficient(self):
  with self.ws() as ws:
   sb=self.fail_suite(ws)
   with patch.object(self.sandbox,'run',return_value=SandboxResult('EXECUTED',b'12\n',returncode=0)):
    b=self.diag.diagnose(ws,self.candidate,self.suite,sb,issued_at=100)
   self.assertEqual(b.status,'INSUFFICIENT_EVIDENCE')
 def test_diagnosis_mac_tamper_rejected(self):
  with self.ws() as ws:
   sb=self.fail_suite(ws)
   with patch.object(self.sandbox,'run',return_value=SandboxResult('EXECUTED',b'18\n',returncode=0)): b=self.diag.diagnose(ws,self.candidate,self.suite,sb,issued_at=100)
   self.assertIsNone(self.diag.inspect(ws,self.candidate,self.suite,sb,replace(b,mac='0'*64),now=100))
 def test_diagnosis_status_forgery_rejected(self):
  with self.ws() as ws:
   sb=self.fail_suite(ws)
   with patch.object(self.sandbox,'run',return_value=SandboxResult('EXECUTED',b'18\n',returncode=0)): b=self.diag.diagnose(ws,self.candidate,self.suite,sb,issued_at=100)
   self.assertIsNone(self.diag.inspect(ws,self.candidate,self.suite,sb,replace(b,status='NO_FAILURE'),now=100))
 def test_diagnosis_staleness_rejected(self):
  with self.ws() as ws:
   sb=self.fail_suite(ws,1)
   with patch.object(self.sandbox,'run',return_value=SandboxResult('EXECUTED',b'18\n',returncode=0)): b=self.diag.diagnose(ws,self.candidate,self.suite,sb,issued_at=1)
   self.assertEqual(self.diag.evaluate(ws,self.candidate,self.suite,sb,b,now=10000),'BLOCKED')
 def test_workspace_mutation_invalidates_diagnosis(self):
  ws=self.ws(); ws.__enter__()
  try:
   sb=self.fail_suite(ws)
   with patch.object(self.sandbox,'run',return_value=SandboxResult('EXECUTED',b'18\n',returncode=0)): b=self.diag.diagnose(ws,self.candidate,self.suite,sb,issued_at=100)
   (ws.path/'app.py').write_text('def calc(x): return 0\n')
   self.assertEqual(self.diag.evaluate(ws,self.candidate,self.suite,sb,b,now=100),'BLOCKED')
  finally:
   try: ws.close()
   except Exception: pass
 def test_wrong_executor_binding_rejected(self):
  other=ReceiptBoundRepositoryPythonExecutor(CHILD,catalog=self.cat,sandbox=self.sandbox)
  with self.assertRaises(ValueError): TrustedFailureDiagnoser(DIAG,chain=self.chain,executor=other)
 def test_short_key_rejected(self):
  with self.assertRaises(ValueError): TrustedFailureDiagnoser(b'x',chain=self.chain,executor=self.ex)
 def test_diagnosis_has_no_release_authority(self):
  with self.ws() as ws:
   sb=self.fail_suite(ws)
   with patch.object(self.sandbox,'run',return_value=SandboxResult('EXECUTED',b'18\n',returncode=0)): b=self.diag.diagnose(ws,self.candidate,self.suite,sb,issued_at=100)
   self.assertFalse(b.release_authorized); self.assertFalse(json.loads(b.report)['release_authorized'])
 def test_no_command_or_edit_surface(self):
  names=TrustedFailureDiagnoser.__init__.__code__.co_varnames+TrustedFailureDiagnoser.diagnose.__code__.co_varnames
  self.assertNotIn('command',names); self.assertNotIn('replacement',names); self.assertNotIn('patch',names)

if __name__=='__main__': unittest.main()
