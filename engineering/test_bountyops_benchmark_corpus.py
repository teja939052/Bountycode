import unittest
from bountyops_benchmark_corpus import *
from bountyops_benchmark_protocol import BenchmarkController
from bountyops_benchmark_execution import BenchmarkExecutionController
from bountyops_heldout_evaluation import HeldoutRepositoryEvaluator
from bountyops_heldout_repair_evaluation import HeldoutRepairEvaluator
import test_bountyops_repair_loop as rf
class T(unittest.TestCase):
 def setUp(self):
  rf.RepairLoopTests.setUp(self);self.re=HeldoutRepositoryEvaluator(b'r'*32);self.pe=HeldoutRepairEvaluator(b'e'*32,diagnoser=self.diag,proposer=self.prop,loop=self.loop);self.bc=BenchmarkController(b'b'*32,repository_evaluator=self.re,repair_evaluator=self.pe);self.x=BenchmarkExecutionController(b'x'*32,benchmark_controller=self.bc)
 def tearDown(self):rf.RepairLoopTests.tearDown(self)
 def test_corpus_is_multi_repo(self):self.assertGreaterEqual(len(CORPUS),5)
 def test_no_development_markers(self):self.assertFalse(any('bounty' in (x.case_id+repr(x.files)).lower() for x in CORPUS))
 def test_protocol_frozen_denominator(self):self.assertEqual(len(protocol().cases),len(CORPUS))
 def test_real_corpus_results_complete(self):r,m=execute(self.re);self.assertEqual(len(r),len(CORPUS));self.assertEqual(len(m),len(CORPUS))
 def test_real_corpus_expected_results(self):
  r,m=execute(self.re);s=self.bc.inspect(self.bc.score(protocol(),r));self.assertEqual(s['expected_match_rate'],1);self.assertEqual((s['pass'],s['unsupported']),(4,1))
 def test_real_corpus_measured_report(self):
  r,m=execute(self.re);x=self.x.inspect(self.x.report(protocol(),r,m));self.assertEqual((x['total_declared'],x['pass'],x['unsupported']),(5,4,1));self.assertEqual(x['pass_rate_all'],.8);self.assertEqual(x['budget_compliance_rate'],1)
 def test_every_result_has_measurement(self):r,m=execute(self.re);self.assertEqual({x.case_id for x in m},{x.case_id for x in CORPUS})
 def test_typescript_not_hidden(self):r,m=execute(self.re);s=self.bc.inspect(self.bc.score(protocol(),r));self.assertEqual([x for x in s['rows'] if x['language']=='typescript'][0]['status'],'UNSUPPORTED')
 def test_python_cases_all_pass(self):r,m=execute(self.re);s=self.bc.inspect(self.bc.score(protocol(),r));self.assertTrue(all(x['status']=='PASS' for x in s['rows'] if x['language']=='python'))
 def test_protocol_digest_reproducible(self):self.assertEqual(self.bc.protocol_sha256(protocol()),self.bc.protocol_sha256(protocol()))
if __name__=='__main__':unittest.main()
