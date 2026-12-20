import json,unittest
from dataclasses import replace
from unittest.mock import patch
import test_bountyops_failure_diagnosis as base
from bountyops_sandbox import SandboxResult
from bountyops_repository_intelligence import RepositoryIntelligenceEngine
from bountyops_intelligent_diagnosis import IntelligenceAugmentedDiagnoser

AUG=b'a'*32
class IntelligentDiagnosisTests(unittest.TestCase):
 def setUp(self):
  self._workspaces=[]; self.h=base.DiagnosisTests("test_failed_suite_replayed_and_diagnosed"); self.h.setUp()
  self.ie=RepositoryIntelligenceEngine(); self.aug=IntelligenceAugmentedDiagnoser(AUG,diagnoser=self.h.diag,intelligence=self.ie)
  self.intel=self.ie.analyze(self.h.repo,self.h.commit,self.h.policy)
 def tearDown(self):
  for ws in reversed(self._workspaces): ws.__exit__(None,None,None)
  self.h.tearDown()
 def inputs(self):
  ws=self.h.ws(); ws.__enter__(); self._workspaces.append(ws)
  sb=self.h.fail_suite(ws)
  with patch.object(self.h.sandbox,'run',return_value=SandboxResult('EXECUTED',b'18\n',returncode=0)):
   d=self.h.diag.diagnose(ws,self.h.candidate,self.h.suite,sb,issued_at=100)
  return ws,sb,d
 def test_augments_dependency_graph(self):
  ws,sb,d=self.inputs(); b=self.aug.augment(self.h.repo,self.h.policy,ws,self.h.candidate,self.h.suite,sb,d,self.intel,issued_at=100)
  self.assertEqual(b.status,"AUGMENTED"); r=self.aug.inspect(self.h.policy,ws,self.h.candidate,self.h.suite,sb,d,self.intel,b,now=100); self.assertIsNotNone(r)
  self.assertTrue(any(x["module"]=="helper" and x["symbol"]=="inc" for x in r["hypotheses"]))
 def test_direct_replay_remains_top_authority(self):
  ws,sb,d=self.inputs(); b=self.aug.augment(self.h.repo,self.h.policy,ws,self.h.candidate,self.h.suite,sb,d,self.intel,issued_at=100); r=json.loads(b.report)
  calc=next(x for x in r["hypotheses"] if x["module"]=="app" and x["symbol"]=="calc"); self.assertGreaterEqual(calc["score"],100);self.assertIn("direct authenticated diagnostic replay",calc["reasons"])
 def test_graph_source_explicit(self):
  ws,sb,d=self.inputs();b=self.aug.augment(self.h.repo,self.h.policy,ws,self.h.candidate,self.h.suite,sb,d,self.intel,issued_at=100);self.assertEqual(json.loads(b.report)["graph_source"],"pinned_commit")
 def test_evidence_bindings(self):
  ws,sb,d=self.inputs();b=self.aug.augment(self.h.repo,self.h.policy,ws,self.h.candidate,self.h.suite,sb,d,self.intel,issued_at=100);r=json.loads(b.report);self.assertEqual(r["intelligence_sha256"],self.intel.sha256);self.assertEqual(r["candidate_sha256"],self.h.candidate.sha256)
 def test_tampered_bundle_rejected(self):
  ws,sb,d=self.inputs();b=self.aug.augment(self.h.repo,self.h.policy,ws,self.h.candidate,self.h.suite,sb,d,self.intel,issued_at=100);self.assertIsNone(self.aug.inspect(self.h.policy,ws,self.h.candidate,self.h.suite,sb,d,self.intel,replace(b,mac="0"*64),now=100))
 def test_tampered_intelligence_rejected(self):
  ws,sb,d=self.inputs();bad=replace(self.intel,sha256="0"*64);b=self.aug.augment(self.h.repo,self.h.policy,ws,self.h.candidate,self.h.suite,sb,d,bad,issued_at=100);self.assertEqual(b.status,"BLOCKED")
 def test_foreign_intelligence_rejected_on_inspect(self):
  ws,sb,d=self.inputs();b=self.aug.augment(self.h.repo,self.h.policy,ws,self.h.candidate,self.h.suite,sb,d,self.intel,issued_at=100);bad=replace(self.intel,sha256="0"*64);self.assertIsNone(self.aug.inspect(self.h.policy,ws,self.h.candidate,self.h.suite,sb,d,bad,b,now=100))
 def test_tampered_diagnosis_blocks(self):
  ws,sb,d=self.inputs();bad=replace(d,mac="0"*64);b=self.aug.augment(self.h.repo,self.h.policy,ws,self.h.candidate,self.h.suite,sb,bad,self.intel,issued_at=100);self.assertEqual(b.status,"BLOCKED")
 def test_stale_augmentation_rejected(self):
  ws,sb,d=self.inputs();b=self.aug.augment(self.h.repo,self.h.policy,ws,self.h.candidate,self.h.suite,sb,d,self.intel,issued_at=100);self.assertIsNone(self.aug.inspect(self.h.policy,ws,self.h.candidate,self.h.suite,sb,d,self.intel,b,now=1001))
 def test_workspace_mutation_rejected(self):
  ws,sb,d=self.inputs();b=self.aug.augment(self.h.repo,self.h.policy,ws,self.h.candidate,self.h.suite,sb,d,self.intel,issued_at=100)
  from bountyops_workspace import Check
  with patch.object(ws,"verify",return_value=Check("WORKSPACE_MUTATED",ws.receipt.sha256,False)):
   self.assertIsNone(self.aug.inspect(self.h.policy,ws,self.h.candidate,self.h.suite,sb,d,self.intel,b,now=100))
 def test_no_failure_preserved(self):
  ws=self.h.ws()
  with ws:
   sb=self.h.pass_suite(ws)
   d=self.h.diag.diagnose(ws,self.h.candidate,self.h.suite,sb,issued_at=100)
   b=self.aug.augment(self.h.repo,self.h.policy,ws,self.h.candidate,self.h.suite,sb,d,self.intel,issued_at=100)
   self.assertEqual(b.status,"NO_FAILURE");self.assertEqual(json.loads(b.report)["hypotheses"],[])
 def test_context_is_bounded(self):
  ws,sb,d=self.inputs();b=self.aug.augment(self.h.repo,self.h.policy,ws,self.h.candidate,self.h.suite,sb,d,self.intel,issued_at=100);self.assertLessEqual(len(json.loads(b.report)["context"]),self.ie.max_context_symbols)
 def test_release_authority_false(self):
  ws,sb,d=self.inputs();b=self.aug.augment(self.h.repo,self.h.policy,ws,self.h.candidate,self.h.suite,sb,d,self.intel,issued_at=100);self.assertFalse(b.release_authorized);self.assertFalse(json.loads(b.report)["release_authorized"])
 def test_no_edit_or_command_surface(self):
  names=self.aug.augment.__code__.co_varnames
  for x in ("replacement","patch","command","argv","executable","release_authorized"):self.assertNotIn(x,names)
if __name__=="__main__":unittest.main()
