import hashlib,hmac,json,unittest
from dataclasses import replace
from bountyops_authority import canonical
from bountyops_benchmark_protocol import *
from bountyops_heldout_evaluation import HeldoutEvidence,HeldoutRepositoryEvaluator
from bountyops_heldout_repair_evaluation import HeldoutRepairEvidence,HeldoutRepairEvaluator
import test_bountyops_repair_loop as rf
class BenchmarkProtocolTests(unittest.TestCase):
 def setUp(self):
  rf.RepairLoopTests.setUp(self);self.repo_eval=HeldoutRepositoryEvaluator(b'r'*32);self.repair_eval=HeldoutRepairEvaluator(b'e'*32,diagnoser=self.diag,proposer=self.prop,loop=self.loop);self.bc=BenchmarkController(b'b'*32,repository_evaluator=self.repo_eval,repair_evaluator=self.repair_eval)
  self.p=BenchmarkProtocol('heldout.v1',1,20261221,(BenchmarkCase('foreign.repo.ok','repository','python',30,1),BenchmarkCase('foreign.repair.ok','repair','python',60,2),BenchmarkCase('foreign.ts.unsupported','repository','typescript',30,1,'UNSUPPORTED')))
 def tearDown(self):rf.RepairLoopTests.tearDown(self)
 def ev(self,cid,status,kind='repository'):
  ev=self.repo_eval if kind=='repository' else self.repair_eval;cls=HeldoutEvidence if kind=='repository' else HeldoutRepairEvidence
  p={'case_id':cid,'corpus':'heldout','policy_sha256':ev.policy_sha256,'status':status,'reason':None,'passed':status=='PASS','release_authorized':False};b=canonical(p);return cls(b,hmac.new(ev._key,b,hashlib.sha256).hexdigest(),hashlib.sha256(b).hexdigest(),False)
 def test_protocol_digest_deterministic(self):self.assertEqual(self.bc.protocol_sha256(self.p),self.bc.protocol_sha256(self.p))
 def test_full_denominator(self):
  r=self.bc.inspect(self.bc.score(self.p,(self.ev('foreign.repo.ok','PASS'),self.ev('foreign.repair.ok','PASS','repair'),self.ev('foreign.ts.unsupported','UNSUPPORTED'))));self.assertEqual(r['total_declared'],3);self.assertEqual(r['pass'],2);self.assertEqual(r['unsupported'],1);self.assertEqual(r['pass_rate_all'],2/3)
 def test_missing_case_is_blocked_not_dropped(self):
  r=self.bc.inspect(self.bc.score(self.p,(self.ev('foreign.repo.ok','PASS'),)));self.assertEqual(r['total_declared'],3);self.assertEqual(r['blocked'],2);self.assertEqual(r['total_results_supplied'],1)
 def test_unsupported_in_denominator(self):
  r=self.bc.inspect(self.bc.score(self.p,(self.ev('foreign.repo.ok','PASS'),self.ev('foreign.repair.ok','PASS','repair'),self.ev('foreign.ts.unsupported','UNSUPPORTED'))));self.assertFalse(r['all_declared_passed'])
 def test_expected_outcome_scored(self):
  r=self.bc.inspect(self.bc.score(self.p,(self.ev('foreign.repo.ok','PASS'),self.ev('foreign.repair.ok','PASS','repair'),self.ev('foreign.ts.unsupported','UNSUPPORTED'))));self.assertEqual(r['expected_match_rate'],1.0)
 def test_wrong_expected_reduces_match(self):
  p=BenchmarkProtocol('heldout.v2',1,1,(BenchmarkCase('foreign.repo.ok','repository','python',10,1,'FAIL'),));r=self.bc.inspect(self.bc.score(p,(self.ev('foreign.repo.ok','PASS'),)));self.assertEqual(r['expected_match_rate'],0)
 def test_duplicate_case_rejected(self):
  c=BenchmarkCase('foreign.same','repository','python',10,1)
  with self.assertRaises(ValueError):BenchmarkProtocol('dup.v1',1,1,(c,c))
 def test_duplicate_result_rejected(self):
  e=self.ev('foreign.repo.ok','PASS')
  with self.assertRaises(ValueError):self.bc.score(self.p,(e,e))
 def test_undeclared_result_rejected(self):
  with self.assertRaises(ValueError):self.bc.score(self.p,(self.ev('foreign.extra','PASS'),))
 def test_tampered_result_rejected(self):
  e=replace(self.ev('foreign.repo.ok','PASS'),mac='0'*64)
  with self.assertRaises(ValueError):self.bc.score(self.p,(e,))
 def test_foreign_result_rejected(self):
  e=self.ev('foreign.repo.ok','PASS');other=HeldoutRepositoryEvaluator(b'x'*32);b=BenchmarkController(b'b'*32,repository_evaluator=other,repair_evaluator=self.repair_eval)
  with self.assertRaises(ValueError):b.score(self.p,(e,))
 def test_kind_mismatch_blocks(self):
  r=self.bc.inspect(self.bc.score(self.p,(self.ev('foreign.repair.ok','PASS'),)));row=[x for x in r['rows'] if x['case_id']=='foreign.repair.ok'][0];self.assertEqual(row['status'],'BLOCKED');self.assertEqual(row['reason'],'RESULT_KIND_MISMATCH')
 def test_budget_bound_to_protocol_digest(self):
  q=BenchmarkProtocol('heldout.v1',1,20261221,(BenchmarkCase('foreign.repo.ok','repository','python',31,1),BenchmarkCase('foreign.repair.ok','repair','python',60,2),BenchmarkCase('foreign.ts.unsupported','repository','typescript',30,1,'UNSUPPORTED')));self.assertNotEqual(self.bc.protocol_sha256(self.p),self.bc.protocol_sha256(q))
 def test_seed_bound_to_digest(self):
  q=BenchmarkProtocol('heldout.v1',1,99,self.p.cases);self.assertNotEqual(self.bc.protocol_sha256(self.p),self.bc.protocol_sha256(q))
 def test_order_bound_to_digest(self):
  q=BenchmarkProtocol('heldout.v1',1,20261221,tuple(reversed(self.p.cases)));self.assertNotEqual(self.bc.protocol_sha256(self.p),self.bc.protocol_sha256(q))
 def test_evidence_tamper_rejected(self):
  e=self.bc.score(self.p,());self.assertIsNone(self.bc.inspect(replace(e,report=e.report+b'x')))
 def test_foreign_benchmark_key_rejected(self):
  e=self.bc.score(self.p,());other=BenchmarkController(b'x'*32,repository_evaluator=self.repo_eval,repair_evaluator=self.repair_eval);self.assertIsNone(other.inspect(e))
 def test_release_authority_absent(self):
  e=self.bc.score(self.p,());self.assertFalse(e.release_authorized);self.assertFalse(self.bc.inspect(e)['release_authorized'])
 def test_completed_rate_excludes_only_blocked(self):
  r=self.bc.inspect(self.bc.score(self.p,(self.ev('foreign.repo.ok','PASS'),self.ev('foreign.ts.unsupported','UNSUPPORTED'))));self.assertEqual(r['completed'],2);self.assertEqual(r['pass_rate_completed'],.5)
 def test_invalid_budget_rejected(self):
  with self.assertRaises(ValueError):BenchmarkCase('foreign.bad','repository','python',0,1)
 def test_empty_protocol_rejected(self):
  with self.assertRaises(ValueError):BenchmarkProtocol('empty.v1',1,1,())
 def test_empty_results_still_scores_all(self):
  r=self.bc.inspect(self.bc.score(self.p,()));self.assertEqual(r['blocked'],3);self.assertEqual(r['pass_rate_all'],0)
if __name__=='__main__':unittest.main()
