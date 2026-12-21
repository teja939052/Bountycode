import unittest
from dataclasses import replace
from bountyops_repair_generalization import *
class T(unittest.TestCase):
 def setUp(self):self.c=RepairGeneralizationController(b'g'*32)
 def good(self,c):return GeneralizationResult(c.case_id,'PASS',True,True,True,True,1)
 def test_corpus_broader_than_045(self):self.assertGreaterEqual(len(CORPUS),8)
 def test_multiple_defect_families(self):self.assertGreaterEqual(len({x.defect_family for x in CORPUS}),7)
 def test_has_multi_file_cases(self):self.assertGreaterEqual(sum(len(x.files)>1 for x in CORPUS),2)
 def test_has_deliberate_unsolved_cases(self):self.assertGreaterEqual(sum(x.expected_status!='PASS' for x in CORPUS),2)
 def test_ids_unique(self):self.assertEqual(len(CORPUS),len({x.case_id for x in CORPUS}))
 def test_no_development_markers(self):self.assertFalse(any('bounty' in repr(x).lower() for x in CORPUS))
 def test_pass_requires_full_chain(self):
  with self.assertRaises(ValueError):GeneralizationResult('x','PASS',True,True,True,False,1)
 def test_no_stage_skipping(self):
  with self.assertRaises(ValueError):GeneralizationResult('x','FAIL',True,False,True,False,1)
 def test_verified_cannot_be_fail(self):
  with self.assertRaises(ValueError):GeneralizationResult('x','FAIL',True,True,True,True,1)
 def test_missing_cases_stay_denominator(self):
  r=self.c.inspect(self.c.report((self.good(CORPUS[0]),)));self.assertEqual(r['total_declared'],len(CORPUS));self.assertEqual(r['blocked'],len(CORPUS)-1)
 def test_stage_rates_are_separate(self):
  rs=(GeneralizationResult(CORPUS[0].case_id,'FAIL',True,True,False,False,0,'NO_CANDIDATE'),)
  r=self.c.inspect(self.c.report(rs));self.assertGreater(r['diagnosis_rate'],r['generation_rate']);self.assertEqual(r['repair_success_rate'],0)
 def test_attempt_budget_excess_blocks(self):
  c=CORPUS[0];r=self.c.inspect(self.c.report((GeneralizationResult(c.case_id,'PASS',True,True,True,True,c.max_attempts+1),)));self.assertEqual(r['rows'][0]['status'],'BLOCKED');self.assertEqual(r['rows'][0]['reason'],'ATTEMPT_BUDGET_EXCEEDED')
 def test_failures_not_promoted(self):
  c=next(x for x in CORPUS if x.expected_status=='FAIL');rr=GeneralizationResult(c.case_id,'FAIL',True,True,False,False,2,'UNSUPPORTED_MUTATION');r=self.c.inspect(self.c.report((rr,)));row=next(x for x in r['rows'] if x['case_id']==c.case_id);self.assertEqual(row['status'],'FAIL');self.assertFalse(row['verified'])
 def test_expected_failure_can_match_without_being_pass(self):
  c=next(x for x in CORPUS if x.expected_status=='FAIL');r=self.c.inspect(self.c.report((GeneralizationResult(c.case_id,'FAIL',True,True,False,False,1),)));row=next(x for x in r['rows'] if x['case_id']==c.case_id);self.assertTrue(row['matched_expected']);self.assertEqual(r['pass'],0)
 def test_duplicate_result_rejected(self):
  x=self.good(CORPUS[0])
  with self.assertRaises(ValueError):self.c.report((x,x))
 def test_undeclared_result_rejected(self):
  with self.assertRaises(ValueError):self.c.report((GeneralizationResult('foreign','FAIL',True,False,False,False,0),))
 def test_corpus_digest_changes_on_case_change(self):
  cases=(replace(CORPUS[0],max_attempts=7),)+CORPUS[1:];self.assertNotEqual(self.c.corpus_sha256,RepairGeneralizationController(b'g'*32,cases=cases).corpus_sha256)
 def test_tampered_evidence_rejected(self):
  e=self.c.report(());bad=GeneralizationEvidence(e.report+b'x',e.mac,e.sha256,False);self.assertIsNone(self.c.inspect(bad))
 def test_foreign_key_rejected(self):self.assertIsNone(RepairGeneralizationController(b'z'*32).inspect(self.c.report(())))
 def test_release_authority_absent(self):self.assertFalse(self.c.report(()).release_authorized)
 def test_report_counts_multi_file(self):self.assertGreaterEqual(self.c.inspect(self.c.report(()))['multi_file_cases'],2)
 def test_attempts_accounted(self):
  x=self.good(CORPUS[0]);r=self.c.inspect(self.c.report((x,)));self.assertEqual(r['total_attempts'],1)
if __name__=='__main__':unittest.main()
