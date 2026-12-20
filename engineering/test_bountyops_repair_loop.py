import hashlib,json,subprocess,tempfile,unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from bountyops_adapter_dispatch import TrustedAdapterDispatcher
from bountyops_adapter_registry import CapabilitySnapshot,TrustedAdapterRegistry
from bountyops_authority import canonical
from bountyops_check_catalog import CheckDefinition,TrustedCheckCatalog
from bountyops_failure_diagnosis import TrustedFailureDiagnoser
from bountyops_repair_proposal import BoundedRepairProposer
from bountyops_repair_loop import AutonomousRepairLoop
from bountyops_repo_test_exec import FunctionCase,RepositoryModule,RepositoryPythonPlan,ReceiptBoundRepositoryPythonExecutor
from bountyops_repo_verification_chain import TrustedRepositorySuite,TrustedRepositoryVerificationChain
from bountyops_repository import FilePolicy,Repository
from bountyops_sandbox import CandidateSandbox,SandboxResult
from bountyops_workspace import CandidateWorkspace
KEY=b'z'*32; DISPATCH=b'd'*32; CHILD=b'c'*32; DIAG=b'g'*32; REPAIR=b'r'*32; LOOP=b'l'*32
def catalog():
 b=TrustedCheckCatalog(); return TrustedCheckCatalog(tuple(CheckDefinition(x.check_id,x.version,x.adapter,x.scope,True if x.check_id=='behavior.python.tests' else x.enabled) for x in (b.definition(i) for i in b.check_ids)))
class RepairLoopTests(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory(); root=Path(self.t.name); rp=root/'repo'; rp.mkdir()
  subprocess.run(['git','init','-q',str(rp)],check=True); subprocess.run(['git','-C',str(rp),'config','user.email','x@y.invalid'],check=True); subprocess.run(['git','-C',str(rp),'config','user.name','T'],check=True)
  (rp/'helper.py').write_text('def inc(x): return x+1\n'); (rp/'other.py').write_text('def spare(x): return x\n'); (rp/'app.py').write_text('import helper\ndef calc(x): return helper.inc(x)*2\n\ndef untouched(): return 7\n')
  subprocess.run(['git','-C',str(rp),'add','.'],check=True); subprocess.run(['git','-C',str(rp),'commit','-qm','base'],check=True)
  self.repo=Repository(rp); self.commit=subprocess.check_output(['git','-C',str(rp),'rev-parse','HEAD'],text=True).strip(); self.policy=FilePolicy(('app.py','helper.py','other.py')); snap=self.repo.inspect(self.commit,self.policy)
  old=next(x for x in snap.files if x.path=='app.py').sha256
  self.source=self.repo.create(self.commit,self.policy,canonical({'schema':1,'changes':[{'path':'app.py','before_sha256':old,'replacement':'import helper\ndef calc(x): return helper.inc(x)*3\n\ndef untouched(): return 7\n'}]}))
  self.parent=root/'w'; self.parent.mkdir(mode=0o700); self.cat=catalog(); self.sb=CandidateSandbox(enabled=True); self.ex=ReceiptBoundRepositoryPythonExecutor(CHILD,catalog=self.cat,sandbox=self.sb)
  reg=TrustedAdapterRegistry(self.cat); disp=TrustedAdapterDispatcher(DISPATCH,registry=reg,capabilities=CapabilitySnapshot(('sandbox.python',)),repository_python_executor=self.ex)
  self.plan=RepositoryPythonPlan('behavior.python.tests',(RepositoryModule('app','app.py'),RepositoryModule('helper','helper.py')),(FunctionCase('app','calc',b'[3]',b'12'),)); self.suite=TrustedRepositorySuite('repo.core',(self.plan,))
  self.chain=TrustedRepositoryVerificationChain(KEY,dispatcher=disp); self.diag=TrustedFailureDiagnoser(DIAG,chain=self.chain,executor=self.ex); self.prop=BoundedRepairProposer(REPAIR,diagnoser=self.diag); self.loop=AutonomousRepairLoop(LOOP,proposer=self.prop,chain=self.chain,max_attempts=2)
 def tearDown(self): self.t.cleanup()
 def evidence(self,ws):
  with patch.object(self.sb,'run',return_value=SandboxResult('EXECUTED',b'18\n',returncode=0)): se=self.chain.execute(ws,self.source,self.suite,issued_at=100)
  with patch.object(self.sb,'run',return_value=SandboxResult('EXECUTED',b'18\n',returncode=0)): de=self.diag.diagnose(ws,self.source,self.suite,se,issued_at=100)
  return se,de
 def draft(self,path='app.py',replacement='import helper\ndef calc(x): return helper.inc(x)+helper.inc(x)\n\ndef untouched(): return 7\n',before=None):
  snap=self.repo.inspect(self.commit,FilePolicy((path,))); f=snap.files[0]
  return canonical({'schema':1,'changes':[{'path':path,'before_sha256':before or f.sha256,'replacement':replacement}]})
 def proposal(self,ws):
  se,de=self.evidence(ws); pr=self.prop.propose(self.repo,ws,self.source,self.suite,se,de,self.draft(),issued_at=100); return se,de,pr
 def test_pass_is_accepted_by_independent_verification(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de,pr=self.proposal(ws)
   with patch.object(self.sb,'run',return_value=SandboxResult('EXECUTED',b'12\n',returncode=0)): d=self.loop.verify_proposal(self.repo,ws,self.source,self.suite,se,de,pr,self.parent,attempt=1,issued_at=100)
   r=self.loop.inspect(pr,self.suite,d,now=100); self.assertEqual(d.status,'ACCEPTED'); self.assertFalse(r['retry_allowed']); self.assertEqual(d.verification.status,'PASS')
 def test_fail_is_rejected_and_retry_allowed(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de,pr=self.proposal(ws)
   with patch.object(self.sb,'run',return_value=SandboxResult('EXECUTED',b'13\n',returncode=0)): d=self.loop.verify_proposal(self.repo,ws,self.source,self.suite,se,de,pr,self.parent,attempt=1,issued_at=100)
   r=self.loop.inspect(pr,self.suite,d,now=100); self.assertEqual(d.status,'REJECTED'); self.assertTrue(r['retry_allowed']); self.assertEqual(d.verification.status,'FAIL')
 def test_final_attempt_disables_retry(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de,pr=self.proposal(ws)
   with patch.object(self.sb,'run',return_value=SandboxResult('EXECUTED',b'13\n',returncode=0)): d=self.loop.verify_proposal(self.repo,ws,self.source,self.suite,se,de,pr,self.parent,attempt=2,issued_at=100)
   self.assertFalse(self.loop.inspect(pr,self.suite,d,now=100)['retry_allowed'])
 def test_attempt_over_bound_rejected(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de,pr=self.proposal(ws)
   with self.assertRaises(ValueError): self.loop.verify_proposal(self.repo,ws,self.source,self.suite,se,de,pr,self.parent,attempt=3,issued_at=100)
 def test_tampered_proposal_blocks_before_verification(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de,pr=self.proposal(ws); pr=replace(pr,mac='0'*64)
   with patch.object(self.chain,'execute') as run:
    d=self.loop.verify_proposal(self.repo,ws,self.source,self.suite,se,de,pr,self.parent,issued_at=100)
   self.assertEqual(d.status,'BLOCKED'); run.assert_not_called()
 def test_untrusted_verification_cannot_accept(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de,pr=self.proposal(ws)
   with patch.object(self.sb,'run',return_value=SandboxResult('EXECUTED',b'12\n',returncode=0)), patch.object(self.chain,'inspect',return_value=None):
    d=self.loop.verify_proposal(self.repo,ws,self.source,self.suite,se,de,pr,self.parent,issued_at=100)
   self.assertEqual(d.status,'BLOCKED')
 def test_decision_mac_tamper_rejected(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de,pr=self.proposal(ws)
   with patch.object(self.sb,'run',return_value=SandboxResult('EXECUTED',b'12\n',returncode=0)): d=self.loop.verify_proposal(self.repo,ws,self.source,self.suite,se,de,pr,self.parent,issued_at=100)
   self.assertIsNone(self.loop.inspect(pr,self.suite,replace(d,mac='0'*64),now=100))
 def test_decision_status_forgery_rejected(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de,pr=self.proposal(ws)
   with patch.object(self.sb,'run',return_value=SandboxResult('EXECUTED',b'12\n',returncode=0)): d=self.loop.verify_proposal(self.repo,ws,self.source,self.suite,se,de,pr,self.parent,issued_at=100)
   self.assertIsNone(self.loop.inspect(pr,self.suite,replace(d,status='REJECTED'),now=100))
 def test_verification_swap_rejected(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de,pr=self.proposal(ws)
   with patch.object(self.sb,'run',return_value=SandboxResult('EXECUTED',b'12\n',returncode=0)): d=self.loop.verify_proposal(self.repo,ws,self.source,self.suite,se,de,pr,self.parent,issued_at=100)
   self.assertIsNone(self.loop.inspect(pr,self.suite,replace(d,verification=se),now=100))
 def test_stale_decision_rejected(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de,pr=self.proposal(ws)
   with patch.object(self.sb,'run',return_value=SandboxResult('EXECUTED',b'12\n',returncode=0)): d=self.loop.verify_proposal(self.repo,ws,self.source,self.suite,se,de,pr,self.parent,issued_at=100)
   self.assertIsNone(self.loop.inspect(pr,self.suite,d,now=2000))
 def test_infra_or_blocked_verification_never_accepts(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de,pr=self.proposal(ws)
   with patch.object(self.sb,'run',return_value=SandboxResult('BLOCKED',b'',returncode=None)): d=self.loop.verify_proposal(self.repo,ws,self.source,self.suite,se,de,pr,self.parent,issued_at=100)
   self.assertEqual(d.status,'BLOCKED')
 def test_release_authority_absent(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de,pr=self.proposal(ws)
   with patch.object(self.sb,'run',return_value=SandboxResult('EXECUTED',b'12\n',returncode=0)): d=self.loop.verify_proposal(self.repo,ws,self.source,self.suite,se,de,pr,self.parent,issued_at=100)
   self.assertFalse(d.release_authorized); self.assertFalse(json.loads(d.report)['release_authorized'])
 def test_wrong_chain_binding_rejected(self):
  reg=TrustedAdapterRegistry(self.cat); disp=TrustedAdapterDispatcher(DISPATCH,registry=reg,capabilities=CapabilitySnapshot(('sandbox.python',)),repository_python_executor=self.ex); other=TrustedRepositoryVerificationChain(b'x'*32,dispatcher=disp)
  with self.assertRaises(ValueError): AutonomousRepairLoop(LOOP,proposer=self.prop,chain=other)
 def test_no_candidate_command_or_release_parameters(self):
  names=AutonomousRepairLoop.verify_proposal.__code__.co_varnames
  for x in ('command','argv','executable','release_authorized'): self.assertNotIn(x,names)
if __name__=='__main__': unittest.main()
