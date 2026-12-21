import unittest
from unittest.mock import patch
import test_bountyops_repair_loop as rf
from bountyops_autonomous_repair import DiagnosisBoundRepairGenerator
from bountyops_repair_benchmark_corpus import *
from bountyops_heldout_repair_evaluation import HeldoutRepairEvaluator
from bountyops_sandbox import SandboxResult
class T(unittest.TestCase):
 def setUp(self):
  rf.RepairLoopTests.setUp(self);self.g=DiagnosisBoundRepairGenerator(b'a'*32,diagnoser=self.diag,max_candidates=8);self.ev=HeldoutRepairEvaluator(b'e'*32,diagnoser=self.diag,proposer=self.prop,loop=self.loop)
 def tearDown(self):rf.RepairLoopTests.tearDown(self)
 def test_multiple_independent_cases(self):self.assertGreaterEqual(len(CORPUS),3)
 def test_no_development_markers(self):self.assertFalse(any('bounty' in repr(x).lower() for x in CORPUS))
 def test_protocol_all_repair_python(self):self.assertTrue(all(x.kind=='repair' and x.language=='python' for x in protocol().cases))
 def test_protocol_denominator_frozen(self):self.assertEqual(len(protocol().cases),len(CORPUS))
 def test_materialize_pins_clean_git_repo(self):
  import tempfile,subprocess
  with tempfile.TemporaryDirectory() as td:
   p=materialize(CORPUS[0],td);self.assertTrue((p/'.git').exists());self.assertEqual(subprocess.check_output(['git','-C',str(p),'show','HEAD:mathops.py'],text=True),CORPUS[0].clean)
 def test_real_pipeline_accepts_generated_offbyone(self):
  f=CORPUS[0]
  # baseline FAIL, diagnostic replay FAIL, first generated candidate PASS
  seq=[SandboxResult('EXECUTED',b'7\n',returncode=0),SandboxResult('EXECUTED',b'7\n',returncode=0),SandboxResult('EXECUTED',b'6\n',returncode=0)]
  with patch.object(self.sb,'run',side_effect=seq):e,m,d=run_case(f,chain=self.chain,diagnoser=self.diag,proposer=self.prop,loop=self.loop,generator=self.g,evaluator=self.ev)
  self.assertEqual(d['status'],'PASS');self.assertIsNotNone(e);self.assertEqual(m.attempts_used,1)
 def test_real_pipeline_accepts_generated_multiplier(self):
  f=CORPUS[1];seq=[SandboxResult('EXECUTED',b'12\n',returncode=0),SandboxResult('EXECUTED',b'12\n',returncode=0),SandboxResult('EXECUTED',b'8\n',returncode=0)]
  with patch.object(self.sb,'run',side_effect=seq):e,m,d=run_case(f,chain=self.chain,diagnoser=self.diag,proposer=self.prop,loop=self.loop,generator=self.g,evaluator=self.ev)
  self.assertEqual(d['status'],'PASS')
 def test_real_pipeline_accepts_generated_comparator(self):
  f=CORPUS[2];seq=[SandboxResult('EXECUTED',b'true\n',returncode=0),SandboxResult('EXECUTED',b'true\n',returncode=0),SandboxResult('EXECUTED',b'false\n',returncode=0)]
  with patch.object(self.sb,'run',side_effect=seq):e,m,d=run_case(f,chain=self.chain,diagnoser=self.diag,proposer=self.prop,loop=self.loop,generator=self.g,evaluator=self.ev)
  self.assertEqual(d['status'],'PASS')
 def test_isolation_unavailable_blocks_not_passes(self):
  f=CORPUS[0]
  with patch.object(self.sb,'run',return_value=SandboxResult('BLOCKED')):e,m,d=run_case(f,chain=self.chain,diagnoser=self.diag,proposer=self.prop,loop=self.loop,generator=self.g,evaluator=self.ev)
  self.assertIsNone(e);self.assertEqual(d['status'],'BLOCKED')
 def test_failure_is_not_silently_passed(self):
  f=CORPUS[0];seq=[SandboxResult('EXECUTED',b'7\n',returncode=0),SandboxResult('EXECUTED',b'7\n',returncode=0)]+[SandboxResult('EXECUTED',b'99\n',returncode=0)]*2
  with patch.object(self.sb,'run',side_effect=seq):e,m,d=run_case(f,chain=self.chain,diagnoser=self.diag,proposer=self.prop,loop=self.loop,generator=self.g,evaluator=self.ev)
  self.assertIsNone(e);self.assertIn(d['status'],('FAIL','BLOCKED'))
 def test_expected_outputs_not_in_generator(self):
  import inspect,bountyops_autonomous_repair
  self.assertNotIn('expected_json',inspect.getsource(bountyops_autonomous_repair.DiagnosisBoundRepairGenerator))
 def test_measurement_bound_to_evidence(self):
  f=CORPUS[0];seq=[SandboxResult('EXECUTED',b'7\n',returncode=0),SandboxResult('EXECUTED',b'7\n',returncode=0),SandboxResult('EXECUTED',b'6\n',returncode=0)]
  with patch.object(self.sb,'run',side_effect=seq):e,m,d=run_case(f,chain=self.chain,diagnoser=self.diag,proposer=self.prop,loop=self.loop,generator=self.g,evaluator=self.ev)
  import hashlib;self.assertEqual(m.result_sha256,hashlib.sha256(e.report).hexdigest())
 def test_case_ids_unique(self):self.assertEqual(len(CORPUS),len({x.case_id for x in CORPUS}))
 def test_release_authority_absent(self):
  f=CORPUS[0];seq=[SandboxResult('EXECUTED',b'7\n',returncode=0),SandboxResult('EXECUTED',b'7\n',returncode=0),SandboxResult('EXECUTED',b'6\n',returncode=0)]
  with patch.object(self.sb,'run',side_effect=seq):e,m,d=run_case(f,chain=self.chain,diagnoser=self.diag,proposer=self.prop,loop=self.loop,generator=self.g,evaluator=self.ev)
  self.assertFalse(e.release_authorized)
if __name__=='__main__':unittest.main()
