import json,unittest
from dataclasses import replace
from unittest.mock import patch
import test_bountyops_repair_loop as repair_fixture
from bountyops_heldout_repair_evaluation import HeldoutRepairCase,HeldoutRepairEvaluator
from bountyops_sandbox import SandboxResult
class HeldoutRepairEvaluationTests(unittest.TestCase):
 setUpBase=repair_fixture.RepairLoopTests.setUp; tearDownBase=repair_fixture.RepairLoopTests.tearDown; evidence=repair_fixture.RepairLoopTests.evidence; draft=repair_fixture.RepairLoopTests.draft; proposal=repair_fixture.RepairLoopTests.proposal
 def setUp(self):
  self.setUpBase();self.ev=HeldoutRepairEvaluator(b'e'*32,diagnoser=self.diag,proposer=self.prop,loop=self.loop);self.case=HeldoutRepairCase('foreign.calc.offbyone')
 def tearDown(self):self.tearDownBase()
 def mission(self,verify=b'12\n'):
  from bountyops_workspace import CandidateWorkspace
  ws=CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent);ws.__enter__()
  se,de,pr=self.proposal(ws)
  with patch.object(self.sb,'run',return_value=SandboxResult('EXECUTED',verify,returncode=0)):
   dec=self.loop.verify_proposal(self.repo,ws,self.source,self.suite,se,de,pr,self.parent,issued_at=100)
  return ws,se,de,pr,dec
 def test_heldout_repair_pass(self):
  ws,se,de,pr,d=self.mission();e=self.ev.evaluate(self.case,ws,self.source,self.suite,se,de,pr,d,now=100);self.assertEqual(self.ev.inspect(e)['status'],'PASS');ws.__exit__(None,None,None)
 def test_failed_repair_is_fail(self):
  ws,se,de,pr,d=self.mission(b'13\n');e=self.ev.evaluate(self.case,ws,self.source,self.suite,se,de,pr,d,now=100);self.assertEqual(self.ev.inspect(e)['reason'],'REPAIR_NOT_INDEPENDENTLY_ACCEPTED');ws.__exit__(None,None,None)
 def test_tampered_decision_blocks(self):
  ws,se,de,pr,d=self.mission();d=replace(d,mac='0'*64);e=self.ev.evaluate(self.case,ws,self.source,self.suite,se,de,pr,d,now=100);self.assertEqual(self.ev.inspect(e)['status'],'BLOCKED');ws.__exit__(None,None,None)
 def test_tampered_diagnosis_blocks(self):
  ws,se,de,pr,d=self.mission();de=replace(de,mac='0'*64);e=self.ev.evaluate(self.case,ws,self.source,self.suite,se,de,pr,d,now=100);self.assertEqual(self.ev.inspect(e)['status'],'BLOCKED');ws.__exit__(None,None,None)
 def test_tampered_proposal_blocks(self):
  ws,se,de,pr,d=self.mission();pr=replace(pr,mac='0'*64);e=self.ev.evaluate(self.case,ws,self.source,self.suite,se,de,pr,d,now=100);self.assertEqual(self.ev.inspect(e)['status'],'BLOCKED');ws.__exit__(None,None,None)
 def test_evidence_tamper_rejected(self):
  ws,se,de,pr,d=self.mission();e=self.ev.evaluate(self.case,ws,self.source,self.suite,se,de,pr,d,now=100);self.assertIsNone(self.ev.inspect(replace(e,mac='0'*64)));ws.__exit__(None,None,None)
 def test_foreign_evaluator_rejects(self):
  ws,se,de,pr,d=self.mission();e=self.ev.evaluate(self.case,ws,self.source,self.suite,se,de,pr,d,now=100);other=HeldoutRepairEvaluator(b'x'*32,diagnoser=self.diag,proposer=self.prop,loop=self.loop);self.assertIsNone(other.inspect(e));ws.__exit__(None,None,None)
 def test_development_marker_rejected(self):
  ws,se,de,pr,d=self.mission()
  with self.assertRaises(ValueError):self.ev.evaluate(HeldoutRepairCase('bountycode.calc.bug'),ws,self.source,self.suite,se,de,pr,d,now=100)
  ws.__exit__(None,None,None)
 def test_release_authority_absent(self):
  ws,se,de,pr,d=self.mission();e=self.ev.evaluate(self.case,ws,self.source,self.suite,se,de,pr,d,now=100);self.assertFalse(e.release_authorized);self.assertFalse(self.ev.inspect(e)['release_authorized']);ws.__exit__(None,None,None)
 def test_case_validation(self):
  with self.assertRaises(ValueError):HeldoutRepairCase('x')
 def test_chain_mismatch_rejected(self):
  with self.assertRaises(ValueError):HeldoutRepairEvaluator(b'e'*32,diagnoser=self.diag,proposer=self.prop,loop=object())
 def test_report_binds_all_stages(self):
  ws,se,de,pr,d=self.mission();r=self.ev.inspect(self.ev.evaluate(self.case,ws,self.source,self.suite,se,de,pr,d,now=100));self.assertTrue(all(r[k] for k in ('source_suite_sha256','diagnosis_sha256','proposal_sha256','decision_sha256','verification_sha256')));ws.__exit__(None,None,None)
 def test_stale_chain_blocks(self):
  ws,se,de,pr,d=self.mission();e=self.ev.evaluate(self.case,ws,self.source,self.suite,se,de,pr,d,now=2000);self.assertEqual(self.ev.inspect(e)['status'],'BLOCKED');ws.__exit__(None,None,None)
 def test_wrong_source_candidate_blocks(self):
  ws,se,de,pr,d=self.mission();e=self.ev.evaluate(self.case,ws,pr.candidate,self.suite,se,de,pr,d,now=100);self.assertEqual(self.ev.inspect(e)['status'],'BLOCKED');ws.__exit__(None,None,None)
 def test_wrong_suite_blocks(self):
  ws,se,de,pr,d=self.mission();from bountyops_repo_verification_chain import TrustedRepositorySuite
  bad=TrustedRepositorySuite('other',self.suite.plans);e=self.ev.evaluate(self.case,ws,self.source,bad,se,de,pr,d,now=100);self.assertEqual(self.ev.inspect(e)['status'],'BLOCKED');ws.__exit__(None,None,None)
 def test_pass_boolean_true_only_on_pass(self):
  ws,se,de,pr,d=self.mission();r=self.ev.inspect(self.ev.evaluate(self.case,ws,self.source,self.suite,se,de,pr,d,now=100));self.assertIs(r['passed'],True);ws.__exit__(None,None,None)
 def test_rejected_boolean_false(self):
  ws,se,de,pr,d=self.mission(b'13\n');r=self.ev.inspect(self.ev.evaluate(self.case,ws,self.source,self.suite,se,de,pr,d,now=100));self.assertIs(r['passed'],False);ws.__exit__(None,None,None)
 def test_policy_digest_is_bound(self):self.assertEqual(len(self.ev.policy_sha256),64)
if __name__=='__main__':unittest.main()
