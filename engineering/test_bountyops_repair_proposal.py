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
from bountyops_repo_test_exec import FunctionCase,RepositoryModule,RepositoryPythonPlan,ReceiptBoundRepositoryPythonExecutor
from bountyops_repo_verification_chain import TrustedRepositorySuite,TrustedRepositoryVerificationChain
from bountyops_repository import FilePolicy,Repository
from bountyops_sandbox import CandidateSandbox,SandboxResult
from bountyops_workspace import CandidateWorkspace
KEY=b'z'*32; DISPATCH=b'd'*32; CHILD=b'c'*32; DIAG=b'g'*32; REPAIR=b'r'*32
def catalog():
 b=TrustedCheckCatalog(); return TrustedCheckCatalog(tuple(CheckDefinition(x.check_id,x.version,x.adapter,x.scope,True if x.check_id=='behavior.python.tests' else x.enabled) for x in (b.definition(i) for i in b.check_ids)))
class RepairProposalTests(unittest.TestCase):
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
  self.chain=TrustedRepositoryVerificationChain(KEY,dispatcher=disp); self.diag=TrustedFailureDiagnoser(DIAG,chain=self.chain,executor=self.ex); self.prop=BoundedRepairProposer(REPAIR,diagnoser=self.diag)
 def tearDown(self): self.t.cleanup()
 def evidence(self,ws):
  with patch.object(self.sb,'run',return_value=SandboxResult('EXECUTED',b'18\n',returncode=0)): se=self.chain.execute(ws,self.source,self.suite,issued_at=100)
  with patch.object(self.sb,'run',return_value=SandboxResult('EXECUTED',b'18\n',returncode=0)): de=self.diag.diagnose(ws,self.source,self.suite,se,issued_at=100)
  return se,de
 def draft(self,path='app.py',replacement='import helper\ndef calc(x): return helper.inc(x)+helper.inc(x)\n\ndef untouched(): return 7\n',before=None):
  snap=self.repo.inspect(self.commit,FilePolicy((path,))); f=snap.files[0]
  return canonical({'schema':1,'changes':[{'path':path,'before_sha256':before or f.sha256,'replacement':replacement}]})
 def test_creates_bounded_candidate(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de=self.evidence(ws); b=self.prop.propose(self.repo,ws,self.source,self.suite,se,de,self.draft(),issued_at=100); r=self.prop.inspect(ws,self.source,self.suite,se,de,b,now=100)
   self.assertEqual(b.status,'PROPOSED'); self.assertEqual(r['proposed_candidate_sha256'],b.candidate.sha256); self.assertFalse(r['verified']); self.assertFalse(r['accepted'])
 def test_repair_changes_diagnosed_symbol(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de=self.evidence(ws); b=self.prop.propose(self.repo,ws,self.source,self.suite,se,de,self.draft(),issued_at=100)
   self.assertEqual(json.loads(b.report)['changes'][0]['diagnosed_symbols'],['calc'])
 def test_outside_symbol_change_rejected(self):
  repl='import helper\ndef calc(x): return helper.inc(x)*2\n\ndef untouched(): return 8\n'
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de=self.evidence(ws)
   with self.assertRaises(ValueError): self.prop.propose(self.repo,ws,self.source,self.suite,se,de,self.draft(replacement=repl),issued_at=100)
 def test_undiagnosed_file_rejected(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de=self.evidence(ws)
   with self.assertRaises(ValueError): self.prop.propose(self.repo,ws,self.source,self.suite,se,de,self.draft(path='other.py',replacement='def spare(x): return x+1\n'),issued_at=100)
 def test_stale_before_digest_rejected(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de=self.evidence(ws)
   with self.assertRaises(ValueError): self.prop.propose(self.repo,ws,self.source,self.suite,se,de,self.draft(before='0'*64),issued_at=100)
 def test_tampered_diagnosis_rejected(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de=self.evidence(ws)
   with self.assertRaises(ValueError): self.prop.propose(self.repo,ws,self.source,self.suite,se,replace(de,mac='0'*64),self.draft(),issued_at=100)
 def test_pass_diagnosis_cannot_propose(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   with patch.object(self.sb,'run',return_value=SandboxResult('EXECUTED',b'12\n',returncode=0)): se=self.chain.execute(ws,self.source,self.suite,issued_at=100)
   de=self.diag.diagnose(ws,self.source,self.suite,se,issued_at=100)
   with self.assertRaises(ValueError): self.prop.propose(self.repo,ws,self.source,self.suite,se,de,self.draft(),issued_at=100)
 def test_proposal_mac_tamper_rejected(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de=self.evidence(ws); b=self.prop.propose(self.repo,ws,self.source,self.suite,se,de,self.draft(),issued_at=100)
   self.assertIsNone(self.prop.inspect(ws,self.source,self.suite,se,de,replace(b,mac='0'*64),now=100))
 def test_candidate_swap_rejected(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de=self.evidence(ws); b=self.prop.propose(self.repo,ws,self.source,self.suite,se,de,self.draft(),issued_at=100)
   self.assertIsNone(self.prop.inspect(ws,self.source,self.suite,se,de,replace(b,candidate=self.source),now=100))
 def test_stale_proposal_rejected(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de=self.evidence(ws); b=self.prop.propose(self.repo,ws,self.source,self.suite,se,de,self.draft(),issued_at=100)
   self.assertIsNone(self.prop.inspect(ws,self.source,self.suite,se,de,b,now=2000))
 def test_workspace_mutation_rejected(self):
  ws=CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent); ws.__enter__()
  try:
   se,de=self.evidence(ws); b=self.prop.propose(self.repo,ws,self.source,self.suite,se,de,self.draft(),issued_at=100); (ws.path/'app.py').write_text('bad')
   self.assertIsNone(self.prop.inspect(ws,self.source,self.suite,se,de,b,now=100))
  finally:
   try: ws.close()
   except Exception: pass
 def test_syntax_invalid_replacement_rejected(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de=self.evidence(ws)
   with self.assertRaises(SyntaxError): self.prop.propose(self.repo,ws,self.source,self.suite,se,de,self.draft(replacement='def calc(:\n'),issued_at=100)
 def test_release_authority_absent(self):
  with CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent) as ws:
   se,de=self.evidence(ws); b=self.prop.propose(self.repo,ws,self.source,self.suite,se,de,self.draft(),issued_at=100)
   self.assertFalse(b.release_authorized); self.assertFalse(json.loads(b.report)['release_authorized'])
 def test_no_command_or_acceptance_parameters(self):
  names=BoundedRepairProposer.propose.__code__.co_varnames
  for x in ('command','argv','executable','accepted','release_authorized'): self.assertNotIn(x,names)
if __name__=='__main__': unittest.main()
