import json,unittest
from unittest.mock import patch
from bountyops_sandbox import CandidateSandbox,SandboxResult
from bountyops_repair_generalization import CORPUS
from bountyops_frozen_repair_execution import FIXTURES,FrozenRepairExecutor,summary
class T(unittest.TestCase):
 def test_fixture_membership_exact(self):self.assertEqual(tuple(x.case_id for x in FIXTURES),tuple(x.case_id for x in CORPUS))
 def test_fixture_files_exact(self):
  for f,c in zip(FIXTURES,CORPUS):self.assertEqual(tuple(sorted(x[0] for x in f.files)),tuple(sorted(c.files)))
 def test_no_development_markers(self):self.assertFalse(any('bounty' in repr(x).lower() for x in FIXTURES))
 def test_default_uses_enabled_real_sandbox(self):self.assertIs(type(FrozenRepairExecutor().sandbox),CandidateSandbox)
 def test_bad_sandbox_rejected(self):
  with self.assertRaises(ValueError):FrozenRepairExecutor(sandbox=object())
 def test_attempt_bound_rejected(self):
  with self.assertRaises(ValueError):FrozenRepairExecutor(max_attempts=5)
 def test_candidate_bound_rejected(self):
  with self.assertRaises(ValueError):FrozenRepairExecutor(max_candidates=0)
 def blocked(self):
  x=FrozenRepairExecutor()
  with patch.object(x.sandbox,'probe',return_value=SandboxResult('UNAVAILABLE')):return x,x.run()
 def test_unavailable_is_all_blocked(self):
  x,(rs,e)=self.blocked();self.assertEqual({r.status for r in rs},{'BLOCKED'});self.assertEqual(len(rs),8)
 def test_unavailable_does_not_execute_cases(self):
  x=FrozenRepairExecutor()
  with patch.object(x.sandbox,'probe',return_value=SandboxResult('UNAVAILABLE')),patch.object(x,'_run_case') as run:x.run()
  run.assert_not_called()
 def test_blocked_reason_explicit(self):
  x,(rs,e)=self.blocked();self.assertTrue(all(r.reason=='ISOLATION_UNAVAILABLE' for r in rs))
 def test_blocked_report_keeps_denominator(self):
  x,(rs,e)=self.blocked();r=x.generalization.inspect(e);self.assertEqual(r['total_declared'],8);self.assertEqual(r['blocked'],8)
 def test_blocked_report_zero_success(self):
  x,(rs,e)=self.blocked();r=x.generalization.inspect(e);self.assertEqual(r['repair_success_rate'],0)
 def test_summary_authenticated(self):
  x,(rs,e)=self.blocked();s=summary(e,x.generalization);self.assertEqual(s['total_cases'],8);self.assertFalse(s['release_authorized'])
 def test_report_no_release_authority(self):
  x,(rs,e)=self.blocked();self.assertFalse(e.release_authorized);self.assertFalse(x.generalization.inspect(e)['release_authorized'])
 def test_expected_hard_cases_unchanged(self):self.assertEqual([x.case_id for x in CORPUS if x.expected_status=='FAIL'],['exception.contract','algorithm.structural'])
 def test_multifile_cases_preserved(self):self.assertEqual(sum(len(x.files)>1 for x in CORPUS),2)
 def test_exception_fixture_is_real_defect(self):
  f=next(x for x in FIXTURES if x.case_id=='exception.contract');self.assertIn('raise ValueError',f.files[0][1]);self.assertNotIn('raise ValueError',f.defective_changes[0][1])
 def test_structural_fixture_is_real_defect(self):
  f=next(x for x in FIXTURES if x.case_id=='algorithm.structural');self.assertIn('sorted',f.files[0][1]);self.assertNotIn('sorted',f.defective_changes[0][1])
 def test_no_expected_output_in_generator_source(self):
  import inspect,bountyops_autonomous_repair as m;self.assertNotIn('expected_json',inspect.getsource(m.DiagnosisBoundRepairGenerator))
 def test_execution_report_is_deterministic_when_blocked(self):
  x,(r1,e1)=self.blocked()
  with patch.object(x.sandbox,'probe',return_value=SandboxResult('UNAVAILABLE')):r2,e2=x.run()
  self.assertEqual(e1.report,e2.report)
if __name__=='__main__':unittest.main()
