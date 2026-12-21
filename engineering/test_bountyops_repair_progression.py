import dataclasses,json,unittest
from bountyops_repair_generalization import CORPUS,GeneralizationResult
from bountyops_repair_progression import *

def result(c,status=None,verified=None,attempts=1):
 s=status or c.expected_status;v=(s=='PASS') if verified is None else verified
 # hard historical FAIL cases still reached generation, but were not verified.
 return GeneralizationResult(c.case_id,s,True,True,True,v,attempts,None if s=='PASS' else 'NO_REPAIR')
def baseline():return tuple(result(c) for c in CORPUS)
def current(solve_hard=True):
 return tuple(result(c,'PASS',True,2 if c.expected_status=='FAIL' else 1) if solve_hard and c.expected_status=='FAIL' else result(c) for c in CORPUS)

class T(unittest.TestCase):
 def setUp(self):self.p=FrozenRepairProgression(b'k'*32,baseline_results=baseline())
 def inspect(self,e):return self.p.inspect(e)
 def test_frozen_eight_cases(self):self.assertEqual(len(CORPUS),8)
 def test_corpus_digest_bound(self):self.assertEqual(self.inspect(self.p.compare(current()))['corpus_sha256'],self.p._g.corpus_sha256)
 def test_baseline_digest_bound(self):self.assertEqual(self.inspect(self.p.compare(current()))['baseline_sha256'],self.p.baseline_sha256)
 def test_hard_cases_can_become_pass_without_relabel(self):
  r=self.inspect(self.p.compare(current()));self.assertEqual(r['newly_verified'],2);self.assertEqual(sum(x['expected_status_046']=='FAIL' and x['current']['status']=='PASS' for x in r['rows']),2)
 def test_improvement_measured_verified_only(self):
  r=self.inspect(self.p.compare(current()));self.assertEqual((r['baseline_verified'],r['current_verified']),(6,8));self.assertEqual(r['absolute_rate_delta'],.25)
 def test_expectation_match_drops_when_hard_cases_solved(self):self.assertEqual(self.inspect(self.p.compare(current()))['current_expected_match_rate'],.75)
 def test_no_case_dropping(self):
  with self.assertRaises(ValueError):self.p.compare(current()[:-1])
 def test_no_duplicate_case(self):
  x=current();
  with self.assertRaises(ValueError):self.p.compare(x[:-1]+(x[0],))
 def test_no_undeclared_case(self):
  x=list(current());x[-1]=GeneralizationResult('foreign','PASS',True,True,True,True,1)
  with self.assertRaises(ValueError):self.p.compare(tuple(x))
 def test_regression_visible(self):
  x=list(current(False));c=CORPUS[0];x[0]=GeneralizationResult(c.case_id,'FAIL',True,True,True,False,2,'REGRESSION');r=self.inspect(self.p.compare(tuple(x)));self.assertEqual(r['regressed'],1)
 def test_stage_rates_reported(self):
  r=self.inspect(self.p.compare(current()));self.assertEqual(r['current_reproduction_rate'],1);self.assertEqual(r['current_diagnosis_rate'],1);self.assertEqual(r['current_generation_rate'],1)
 def test_attempts_reported(self):self.assertEqual(self.inspect(self.p.compare(current()))['total_attempts'],10)
 def test_rows_preserve_defect_family(self):self.assertEqual([x['defect_family'] for x in self.inspect(self.p.compare(current()))['rows']],[x.defect_family for x in CORPUS])
 def test_multifile_files_preserved(self):self.assertTrue(any(len(x['files'])>1 for x in self.inspect(self.p.compare(current()))['rows']))
 def test_tampered_report_rejected(self):
  e=self.p.compare(current());bad=dataclasses.replace(e,report=e.report+b'x');self.assertIsNone(self.p.inspect(bad))
 def test_tampered_mac_rejected(self):self.assertIsNone(self.p.inspect(dataclasses.replace(self.p.compare(current()),mac='0'*64)))
 def test_foreign_key_rejected(self):
  e=self.p.compare(current());q=FrozenRepairProgression(b'z'*32,baseline_results=baseline());self.assertIsNone(q.inspect(e))
 def test_release_authority_false(self):
  e=self.p.compare(current());self.assertFalse(e.release_authorized);self.assertFalse(self.inspect(e)['release_authorized'])
 def test_policy_says_expectations_immutable(self):self.assertIn('expectations_mutable',json.loads(__import__('bountyops_authority').canonical({'expectations_mutable':False}).decode()))
 def test_baseline_must_be_complete(self):
  with self.assertRaises(ValueError):FrozenRepairProgression(b'k'*32,baseline_results=baseline()[:-1])
if __name__=='__main__':unittest.main()
