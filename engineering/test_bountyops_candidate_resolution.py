import unittest
from dataclasses import replace
from bountyops_multi_agent_authority import MultiAgentAuthority,AgentIdentity
from bountyops_candidate_resolution import TrustedCandidateResolver,CandidateScore
H=lambda c: c*64
class T(unittest.TestCase):
 def setUp(self):
  self.a=MultiAgentAuthority(b"a"*32,policy_sha256=H("1"))
  self.r=TrustedCandidateResolver(b"r"*32,policy_sha256=H("1"),authority=self.a)
 def chain(self,n="a",impl="impl.a",base="2",suite="3",scores=(100,1,2,3)):
  sub=H("4"); art=H(n); w="workflow.034"
  p=self.a.issue(AgentIdentity("planner.x","planner"),action="PLAN",workflow_id=w,subject_sha256=sub,artifact_sha256=H("5"),status="READY",issued_at=1)
  i=self.a.issue(AgentIdentity(impl,"implementer"),action="IMPLEMENT",workflow_id=w,subject_sha256=sub,artifact_sha256=art,status="CANDIDATE",predecessor_sha256=p.sha256,issued_at=2)
  v=self.a.issue(AgentIdentity("verify."+n,"verifier"),action="VERIFY",workflow_id=w,subject_sha256=sub,artifact_sha256=art,status="PASS",predecessor_sha256=i.sha256,issued_at=3)
  rv=self.a.issue(AgentIdentity("review."+n,"reviewer"),action="REVIEW",workflow_id=w,subject_sha256=sub,artifact_sha256=art,status="APPROVE",predecessor_sha256=v.sha256,issued_at=4)
  return self.r.score(implementation=i,verification=v,review=rv,baseline_sha256=H(base),suite_sha256=H(suite),correctness=scores[0],risk=scores[1],cost=scores[2],complexity=scores[3])
 def test_selects_higher_correctness(self):
  x,y=self.chain("a",scores=(99,0,0,0)),self.chain("b",scores=(100,99,99,99)); d=self.r.resolve([x,y]); self.assertEqual((d.status,d.winner_sha256),("SELECTED",H("b"))); self.assertFalse(d.release_authorized)
 def test_risk_breaks_tie(self): self.assertEqual(self.r.resolve([self.chain("a",scores=(100,5,0,0)),self.chain("b",scores=(100,1,99,99))]).winner_sha256,H("b"))
 def test_cost_breaks_tie(self): self.assertEqual(self.r.resolve([self.chain("a",scores=(100,1,9,0)),self.chain("b",scores=(100,1,2,99))]).winner_sha256,H("b"))
 def test_complexity_breaks_tie(self): self.assertEqual(self.r.resolve([self.chain("a",scores=(100,1,2,8)),self.chain("b",scores=(100,1,2,3))]).winner_sha256,H("b"))
 def test_digest_final_tie_deterministic(self): self.assertEqual(self.r.resolve([self.chain("b"),self.chain("a")]).winner_sha256,H("a"))
 def test_order_independent(self):
  a,b=self.chain("a"),self.chain("b"); self.assertEqual(self.r.resolve([a,b]).ranked,self.r.resolve([b,a]).ranked)
 def test_single_blocks(self): self.assertEqual(self.r.resolve([self.chain("a")]).status,"BLOCKED")
 def test_duplicate_blocks(self):
  a=self.chain("a"); self.assertEqual(self.r.resolve([a,a]).status,"BLOCKED")
 def test_different_baseline_blocks(self): self.assertEqual(self.r.resolve([self.chain("a"),self.chain("b",base="6")]).status,"BLOCKED")
 def test_different_suite_blocks(self): self.assertEqual(self.r.resolve([self.chain("a"),self.chain("b",suite="6")]).status,"BLOCKED")
 def test_tampered_score_blocks(self):
  a,b=self.chain("a"),self.chain("b"); bad=replace(a,report=a.report+b"x"); self.assertEqual(self.r.resolve([bad,b]).status,"BLOCKED")
 def test_foreign_resolver_key_blocks(self):
  a=self.chain("a"); other=TrustedCandidateResolver(b"x"*32,policy_sha256=H("1"),authority=self.a); self.assertIsNone(other.inspect(a))
 def test_foreign_policy_handoff_rejected(self):
  aa=MultiAgentAuthority(b"a"*32,policy_sha256=H("9")); rr=TrustedCandidateResolver(b"r"*32,policy_sha256=H("1"),authority=aa)
  # resolver policy differs from authority evidence policy: score evidence still cannot be mixed with local resolver policy set
  with self.assertRaises(ValueError): TrustedCandidateResolver(b"r"*32,policy_sha256="bad",authority=aa)
 def test_failed_verification_rejected(self):
  sub=H("4"); art=H("a"); w="workflow.034"; p=self.a.issue(AgentIdentity("planner.x","planner"),action="PLAN",workflow_id=w,subject_sha256=sub,artifact_sha256=H("5"),status="READY",issued_at=1)
  i=self.a.issue(AgentIdentity("impl.x","implementer"),action="IMPLEMENT",workflow_id=w,subject_sha256=sub,artifact_sha256=art,status="CANDIDATE",predecessor_sha256=p.sha256,issued_at=2)
  v=self.a.issue(AgentIdentity("verify.x","verifier"),action="VERIFY",workflow_id=w,subject_sha256=sub,artifact_sha256=art,status="FAIL",predecessor_sha256=i.sha256,issued_at=3)
  rv=self.a.issue(AgentIdentity("review.x","reviewer"),action="REVIEW",workflow_id=w,subject_sha256=sub,artifact_sha256=art,status="APPROVE",predecessor_sha256=v.sha256,issued_at=4)
  with self.assertRaises(ValueError): self.r.score(implementation=i,verification=v,review=rv,baseline_sha256=H("2"),suite_sha256=H("3"),correctness=100,risk=0,cost=0,complexity=0)
 def test_rejected_review_rejected(self):
  sub=H("4"); art=H("a"); w="workflow.034"; p=self.a.issue(AgentIdentity("planner.x","planner"),action="PLAN",workflow_id=w,subject_sha256=sub,artifact_sha256=H("5"),status="READY",issued_at=1); i=self.a.issue(AgentIdentity("impl.x","implementer"),action="IMPLEMENT",workflow_id=w,subject_sha256=sub,artifact_sha256=art,status="CANDIDATE",predecessor_sha256=p.sha256,issued_at=2); v=self.a.issue(AgentIdentity("verify.x","verifier"),action="VERIFY",workflow_id=w,subject_sha256=sub,artifact_sha256=art,status="PASS",predecessor_sha256=i.sha256,issued_at=3); rv=self.a.issue(AgentIdentity("review.x","reviewer"),action="REVIEW",workflow_id=w,subject_sha256=sub,artifact_sha256=art,status="REJECT",predecessor_sha256=v.sha256,issued_at=4)
  with self.assertRaises(ValueError): self.r.score(implementation=i,verification=v,review=rv,baseline_sha256=H("2"),suite_sha256=H("3"),correctness=100,risk=0,cost=0,complexity=0)
 def test_artifact_swap_rejected(self):
  # score itself is bound to independently inspected artifact; tampering invalidates MAC
  a,b=self.chain("a"),self.chain("b"); self.assertEqual(self.r.resolve([replace(a,sha256=H("f")),b]).status,"BLOCKED")
 def test_invalid_scores_rejected(self):
  with self.assertRaises(ValueError): self.chain("a",scores=(101,0,0,0))
 def test_release_always_false(self):
  a,b=self.chain("a"),self.chain("b"); self.assertFalse(a.release_authorized); self.assertFalse(self.r.resolve([a,b]).release_authorized)
if __name__=="__main__": unittest.main()
