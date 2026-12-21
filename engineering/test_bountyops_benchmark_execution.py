import hashlib,hmac,unittest
from dataclasses import replace
from bountyops_authority import canonical
from bountyops_benchmark_protocol import *
from bountyops_benchmark_execution import *
from bountyops_heldout_evaluation import HeldoutEvidence,HeldoutRepositoryEvaluator
from bountyops_heldout_repair_evaluation import HeldoutRepairEvidence,HeldoutRepairEvaluator
import test_bountyops_repair_loop as rf
class T(unittest.TestCase):
 def setUp(self):
  rf.RepairLoopTests.setUp(self);self.re=HeldoutRepositoryEvaluator(b'r'*32);self.pe=HeldoutRepairEvaluator(b'e'*32,diagnoser=self.diag,proposer=self.prop,loop=self.loop);self.bc=BenchmarkController(b'b'*32,repository_evaluator=self.re,repair_evaluator=self.pe);self.x=BenchmarkExecutionController(b'x'*32,benchmark_controller=self.bc)
  self.p=BenchmarkProtocol('corpus.v1',1,44,(BenchmarkCase('calc.repo','repository','python',1,1),BenchmarkCase('repair.case','repair','python',2,2),BenchmarkCase('web.ts','repository','typescript',1,1,'UNSUPPORTED')))
 def tearDown(self):rf.RepairLoopTests.tearDown(self)
 def ev(self,cid,status,repair=False):
  e=self.pe if repair else self.re;cl=HeldoutRepairEvidence if repair else HeldoutEvidence;p={'case_id':cid,'corpus':'heldout','policy_sha256':e.policy_sha256,'status':status,'reason':None,'passed':status=='PASS','release_authorized':False};b=canonical(p);return cl(b,hmac.new(e._key,b,hashlib.sha256).hexdigest(),hashlib.sha256(b).hexdigest(),False)
 def m(self,e,cid,ms=10,a=1):return CaseMeasurement(cid,hashlib.sha256(e.report).hexdigest(),ms,a)
 def full(self):
  a=self.ev('calc.repo','PASS');b=self.ev('repair.case','PASS',True);c=self.ev('web.ts','UNSUPPORTED');return (a,b,c),(self.m(a,'calc.repo'),self.m(b,'repair.case',20,2),self.m(c,'web.ts'))
 def test_measured_corpus_report(self):
  r,m=self.full();x=self.x.inspect(self.x.report(self.p,r,m));self.assertEqual((x['total_declared'],x['pass'],x['unsupported']),(3,2,1));self.assertEqual(x['pass_rate_all'],2/3);self.assertEqual(x['budget_compliance_rate'],1)
 def test_runtime_aggregated(self):r,m=self.full();x=self.x.inspect(self.x.report(self.p,r,m));self.assertEqual(x['total_elapsed_ms'],40);self.assertEqual(x['max_elapsed_ms'],20)
 def test_attempts_aggregated(self):r,m=self.full();self.assertEqual(self.x.inspect(self.x.report(self.p,r,m))['total_attempts'],4)
 def test_time_budget_exceeded_blocks(self):
  e=self.ev('calc.repo','PASS');x=self.x.inspect(self.x.report(self.p,(e,),(self.m(e,'calc.repo',1001),)));row=x['rows'][0];self.assertEqual((row['status'],row['reason']),('BLOCKED','TIME_BUDGET_EXCEEDED'))
 def test_attempt_budget_exceeded_blocks(self):
  e=self.ev('calc.repo','PASS');x=self.x.inspect(self.x.report(self.p,(e,),(self.m(e,'calc.repo',1,2),)));self.assertEqual(x['rows'][0]['reason'],'ATTEMPT_BUDGET_EXCEEDED')
 def test_missing_result_stays_denominator(self):
  x=self.x.inspect(self.x.report(self.p,(),()));self.assertEqual(x['blocked'],3);self.assertEqual(x['pass_rate_all'],0)
 def test_result_requires_measurement(self):
  e=self.ev('calc.repo','PASS')
  with self.assertRaises(ValueError):self.x.report(self.p,(e,),())
 def test_measurement_without_result_rejected(self):
  with self.assertRaises(ValueError):self.x.report(self.p,(),(CaseMeasurement('calc.repo','0'*64,1,1),))
 def test_digest_mismatch_rejected(self):
  e=self.ev('calc.repo','PASS')
  with self.assertRaises(ValueError):self.x.report(self.p,(e,),(CaseMeasurement('calc.repo','0'*64,1,1),))
 def test_duplicate_measurement_rejected(self):
  e=self.ev('calc.repo','PASS');m=self.m(e,'calc.repo')
  with self.assertRaises(ValueError):self.x.report(self.p,(e,),(m,m))
 def test_undeclared_measurement_rejected(self):
  with self.assertRaises(ValueError):self.x.report(self.p,(),(CaseMeasurement('other.case','0'*64,1,1),))
 def test_unsupported_measured_honestly(self):
  e=self.ev('web.ts','UNSUPPORTED');x=self.x.inspect(self.x.report(self.p,(e,),(self.m(e,'web.ts'),)));self.assertEqual(x['unsupported'],1)
 def test_failed_case_counted(self):
  e=self.ev('calc.repo','FAIL');x=self.x.inspect(self.x.report(self.p,(e,),(self.m(e,'calc.repo'),)));self.assertEqual(x['fail'],1)
 def test_report_tamper_rejected(self):
  r,m=self.full();e=self.x.report(self.p,r,m);self.assertIsNone(self.x.inspect(replace(e,report=e.report+b'x')))
 def test_foreign_key_rejected(self):
  r,m=self.full();e=self.x.report(self.p,r,m);o=BenchmarkExecutionController(b'o'*32,benchmark_controller=self.bc);self.assertIsNone(o.inspect(e))
 def test_release_false(self):r,m=self.full();e=self.x.report(self.p,r,m);self.assertFalse(e.release_authorized);self.assertFalse(self.x.inspect(e)['release_authorized'])
 def test_measurement_validation(self):
  with self.assertRaises(ValueError):CaseMeasurement('x','0'*64,-1,1)
 def test_zero_attempt_rejected(self):
  with self.assertRaises(ValueError):CaseMeasurement('x','0'*64,1,0)
 def test_protocol_digest_bound(self):r,m=self.full();x=self.x.inspect(self.x.report(self.p,r,m));self.assertEqual(x['protocol_sha256'],self.bc.protocol_sha256(self.p))
 def test_score_digest_bound(self):r,m=self.full();x=self.x.inspect(self.x.report(self.p,r,m));self.assertEqual(len(x['benchmark_score_sha256']),64)
if __name__=='__main__':unittest.main()
