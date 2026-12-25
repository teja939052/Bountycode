import json, subprocess, sys, tempfile, unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from bountyops_authority import canonical
from bountyops_check_catalog import CheckDefinition, TrustedCheckCatalog
from bountyops_repo_test_exec import (FunctionCase,RepositoryModule,RepositoryPythonPlan,
    ReceiptBoundRepositoryPythonExecutor,_wrapper,MAX_AGE)
from bountyops_repository import FilePolicy,Repository
from bountyops_sandbox import CandidateSandbox,SandboxResult
from bountyops_workspace import CandidateWorkspace

KEY=b'r'*32
class RepositoryPythonExecutionTests(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory(); self.root=Path(self.t.name); repo=self.root/'repo'; repo.mkdir()
  subprocess.run(['git','init','-q',str(repo)],check=True); subprocess.run(['git','-C',str(repo),'config','user.email','x@example.invalid'],check=True); subprocess.run(['git','-C',str(repo),'config','user.name','T'],check=True)
  (repo/'helper.py').write_text('def inc(x): return x+1\n'); (repo/'app.py').write_text('import helper\ndef calc(x): return helper.inc(x)*2\n')
  subprocess.run(['git','-C',str(repo),'add','.'],check=True); subprocess.run(['git','-C',str(repo),'commit','-qm','base'],check=True)
  self.repo=Repository(repo); self.commit=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip(); self.policy=FilePolicy(('app.py','helper.py'))
  snap=self.repo.inspect(self.commit,self.policy); old=next(x for x in snap.files if x.path=='app.py').sha256
  draft=canonical({'schema':1,'changes':[{'path':'app.py','before_sha256':old,'replacement':'import helper\ndef calc(x): return helper.inc(x)*3\n'}]})
  self.candidate=self.repo.create(self.commit,self.policy,draft); self.parent=self.root/'work'; self.parent.mkdir(mode=0o700)
  base=TrustedCheckCatalog(); checks=[]
  for cid in base.check_ids:
   d=base.definition(cid); checks.append(CheckDefinition(d.check_id,d.version,d.adapter,d.scope,True if cid=='behavior.python.tests' else d.enabled))
  self.catalog=TrustedCheckCatalog(checks); self.sandbox=CandidateSandbox(enabled=True)
  self.plan=RepositoryPythonPlan('behavior.python.tests',(RepositoryModule('app','app.py'),RepositoryModule('helper','helper.py')),(FunctionCase('app','calc',b'[3]',b'12'),FunctionCase('helper','inc',b'[8]',b'9')))
 def tearDown(self): self.t.cleanup()
 def ws(self): return CandidateWorkspace(self.repo,self.commit,self.policy,self.candidate,self.parent)
 def ex(self): return ReceiptBoundRepositoryPythonExecutor(KEY,catalog=self.catalog,sandbox=self.sandbox)
 def test_wrapper_executes_real_multi_module_graph(self):
  w=_wrapper({'app':b'import helper\ndef calc(x): return helper.inc(x)*3\n','helper':b'def inc(x): return x+1\n'},self.plan.cases[0])
  self.assertNotIn('12',w); p=subprocess.run([sys.executable,'-I','-S','-c',w],capture_output=True,timeout=3); self.assertEqual((p.returncode,p.stdout,p.stderr),(0,b'12\n',b''))
 def test_complete_receipt_bound_plan_can_pass(self):
  with self.ws() as ws, patch.object(self.sandbox,'run',side_effect=[SandboxResult('EXECUTED',b'12\n',returncode=0),SandboxResult('EXECUTED',b'9\n',returncode=0)]):
   b=self.ex().execute(ws,self.candidate,self.plan,issued_at=100); self.assertEqual(b.status,'PASS'); self.assertEqual(self.ex().evaluate(ws,self.candidate,self.plan,b,now=100),'PASS')
 def test_exception_contract_receipt_bound_and_distinct_from_return(self):
  c=FunctionCase('app','calc',b'[3]',b'"ValueError"',"exception")
  plan=RepositoryPythonPlan(self.plan.check_id,self.plan.modules,(c,))
  returned=RepositoryPythonPlan(self.plan.check_id,self.plan.modules,(replace(c,outcome_mode="return"),))
  with self.ws() as ws, patch.object(self.sandbox,'run',return_value=SandboxResult('EXECUTED',b'{"kind":"raised","type":"ValueError"}\n',returncode=0)):
   ex=self.ex();b=ex.execute(ws,self.candidate,plan,issued_at=100)
   self.assertEqual(ex.evaluate(ws,self.candidate,plan,b,now=100),'PASS')
   self.assertEqual(ex.evaluate(ws,self.candidate,returned,b,now=100),'BLOCKED')
 def test_exception_wrong_outcome_fails_closed(self):
  c=FunctionCase('app','calc',b'[3]',b'"ValueError"',"exception")
  plan=RepositoryPythonPlan(self.plan.check_id,self.plan.modules,(c,))
  for raw in (b'{"kind":"returned"}\n',b'{"kind":"raised","type":"TypeError"}\n',b'"ValueError"\n'):
   with self.subTest(raw=raw),self.ws() as ws,patch.object(self.sandbox,'run',return_value=SandboxResult('EXECUTED',raw,returncode=0)):
    self.assertEqual(self.ex().execute(ws,self.candidate,plan,issued_at=100).status,'FAIL')
 def test_wrong_result_fails(self):
  with self.ws() as ws, patch.object(self.sandbox,'run',return_value=SandboxResult('EXECUTED',b'11\n',returncode=0)):
   self.assertEqual(self.ex().execute(ws,self.candidate,self.plan,issued_at=100).status,'FAIL')
 def test_candidate_stdout_noise_fails_protocol(self):
  with self.ws() as ws, patch.object(self.sandbox,'run',return_value=SandboxResult('EXECUTED',b'PASS\n12\n',returncode=0)):
   self.assertEqual(self.ex().execute(ws,self.candidate,self.plan).status,'FAIL')
 def test_sandbox_block_fails_closed(self):
  with self.ws() as ws, patch.object(self.sandbox,'run',return_value=SandboxResult('BLOCKED')):
   self.assertEqual(self.ex().execute(ws,self.candidate,self.plan).status,'BLOCKED')
 def test_invalid_sandbox_object_is_infra_error(self):
  with self.ws() as ws, patch.object(self.sandbox,'run',return_value=object()): self.assertEqual(self.ex().execute(ws,self.candidate,self.plan).status,'INFRA_ERROR')
 def test_disabled_catalog_never_runs(self):
  ex=ReceiptBoundRepositoryPythonExecutor(KEY,sandbox=self.sandbox)
  with self.ws() as ws, patch.object(self.sandbox,'run') as run:
   self.assertEqual(ex.execute(ws,self.candidate,self.plan).status,'BLOCKED'); run.assert_not_called()
 def test_expected_values_are_absent_from_wrapper(self):
  c=FunctionCase('app','calc',b'[99991]',b'8675309'); w=_wrapper({'app':b'def calc(x): return x\n'},c); self.assertNotIn('8675309',w)
 def test_noncanonical_and_nonarray_arguments_rejected(self):
  for args in (b'[1, 2]',b'{"x":1}',b'bad'):
   with self.subTest(args=args),self.assertRaises(ValueError): FunctionCase('app','calc',args,b'1')
 def test_duplicate_or_unsorted_modules_rejected(self):
  c=(FunctionCase('app','calc',b'[1]',b'1'),)
  for mods in ((RepositoryModule('helper','helper.py'),RepositoryModule('app','app.py')),(RepositoryModule('app','app.py'),RepositoryModule('app','helper.py'))):
   with self.subTest(mods=mods),self.assertRaises(ValueError): RepositoryPythonPlan('behavior.python.tests',mods,c)
 def test_case_cannot_target_unlisted_module(self):
  with self.assertRaises(ValueError): RepositoryPythonPlan('behavior.python.tests',(RepositoryModule('app','app.py'),),(FunctionCase('other','x',b'[]',b'1'),))
 def test_forged_mac_rejected(self):
  with self.ws() as ws, patch.object(self.sandbox,'run',side_effect=[SandboxResult('EXECUTED',b'12\n',returncode=0),SandboxResult('EXECUTED',b'9\n',returncode=0)]):
   ex=self.ex(); b=ex.execute(ws,self.candidate,self.plan,issued_at=100); bad=replace(b,mac='0'*64); self.assertEqual(ex.evaluate(ws,self.candidate,self.plan,bad,now=100),'BLOCKED')
 def test_stale_evidence_rejected(self):
  with self.ws() as ws, patch.object(self.sandbox,'run',side_effect=[SandboxResult('EXECUTED',b'12\n',returncode=0),SandboxResult('EXECUTED',b'9\n',returncode=0)]):
   ex=self.ex(); b=ex.execute(ws,self.candidate,self.plan,issued_at=100); self.assertEqual(ex.evaluate(ws,self.candidate,self.plan,b,now=100+MAX_AGE+1),'BLOCKED')
 def test_tampered_report_rejected(self):
  with self.ws() as ws, patch.object(self.sandbox,'run',side_effect=[SandboxResult('EXECUTED',b'12\n',returncode=0),SandboxResult('EXECUTED',b'9\n',returncode=0)]):
   ex=self.ex(); b=ex.execute(ws,self.candidate,self.plan,issued_at=100); r=json.loads(b.report); r['release_authorized']=True; raw=canonical(r); bad=replace(b,report=raw,mac=ex._mac(raw)); self.assertEqual(ex.evaluate(ws,self.candidate,self.plan,bad,now=100),'BLOCKED')
 def test_workspace_mutation_invalidates_evidence(self):
  ws=self.ws(); ws.__enter__()
  try:
   with patch.object(self.sandbox,'run',side_effect=[SandboxResult('EXECUTED',b'12\n',returncode=0),SandboxResult('EXECUTED',b'9\n',returncode=0)]):
    ex=self.ex(); b=ex.execute(ws,self.candidate,self.plan,issued_at=100); (ws.path/'app.py').write_text('def calc(x): return 0\n'); self.assertEqual(ex.evaluate(ws,self.candidate,self.plan,b,now=100),'BLOCKED')
  finally:
   try: ws.close()
   except Exception: pass
 def test_policy_explicitly_has_no_mount_command_or_release(self):
  ex=self.ex(); self.assertNotIn('command',ex._policy); self.assertFalse(getattr(ex,'release_authorized',False))
if __name__=='__main__': unittest.main()
