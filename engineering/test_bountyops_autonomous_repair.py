import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import test_bountyops_repair_loop as rf
from bountyops_autonomous_repair import DiagnosisBoundRepairGenerator
from bountyops_workspace import CandidateWorkspace
from bountyops_sandbox import SandboxResult
class T(unittest.TestCase):
 evidence=rf.RepairLoopTests.evidence
 def setUp(self):
  rf.RepairLoopTests.setUp(self);self.g=DiagnosisBoundRepairGenerator(b'a'*32,diagnoser=self.diag,max_candidates=8)
 def tearDown(self):rf.RepairLoopTests.tearDown(self)
 def generated(self):
  ws=CandidateWorkspace(self.repo,self.commit,self.policy,self.source,self.parent);ws.__enter__();se,de=self.evidence(ws);return ws,se,de,self.g.generate(self.repo,ws,self.source,self.suite,se,de,now=100)
 def test_generates_candidates_from_diagnosis(self):
  ws,se,de,g=self.generated();self.assertGreater(len(g),0);ws.__exit__(None,None,None)
 def test_candidates_are_bounded_drafts(self):
  ws,se,de,g=self.generated();r=json.loads(g[0].draft);self.assertEqual(set(r),{'schema','changes'});self.assertEqual(len(r['changes']),1);ws.__exit__(None,None,None)
 def test_does_not_embed_expected_output(self):
  ws,se,de,g=self.generated();self.assertFalse(any(b'expected' in x.draft.lower() for x in g));ws.__exit__(None,None,None)
 def test_no_release_authority(self):
  ws,se,de,g=self.generated();self.assertTrue(all(not x.release_authorized for x in g));ws.__exit__(None,None,None)
 def test_unique_candidates(self):
  ws,se,de,g=self.generated();self.assertEqual(len(g),len({x.sha256 for x in g}));ws.__exit__(None,None,None)
 def test_limit_enforced(self):
  ws,se,de,g=self.generated();self.assertLessEqual(len(g),8);ws.__exit__(None,None,None)
 def test_untrusted_diagnosis_yields_none(self):
  ws,se,de,g=self.generated();from dataclasses import replace
  self.assertEqual(self.g.generate(self.repo,ws,self.source,self.suite,se,replace(de,mac='0'*64),now=100),());ws.__exit__(None,None,None)
 def test_policy_bound(self):self.assertEqual(len(self.g.policy_sha256),64)
 def test_bad_key_rejected(self):
  with self.assertRaises(ValueError):DiagnosisBoundRepairGenerator(b'x',diagnoser=self.diag)
 def test_bad_diagnoser_rejected(self):
  with self.assertRaises(ValueError):DiagnosisBoundRepairGenerator(b'x'*32,diagnoser=object())
 def test_generated_draft_is_accepted_by_proposer(self):
  ws,se,de,g=self.generated();pr=self.prop.propose(self.repo,ws,self.source,self.suite,se,de,g[0].draft,issued_at=100);self.assertEqual(pr.status,'PROPOSED');ws.__exit__(None,None,None)
 def test_generator_does_not_verify(self):
  from pathlib import Path
  self.assertNotIn('suite.expected',Path(__file__.replace('test_bountyops_autonomous_repair.py','bountyops_autonomous_repair.py')).read_text())
if __name__=='__main__':unittest.main()
