import unittest
from dataclasses import replace
from bountyops_multi_agent_authority import MultiAgentAuthority,AgentIdentity
from bountyops_candidate_resolution import TrustedCandidateResolver
from bountyops_artifact_promotion import TrustedArtifactPromoter
H=lambda c:c*64
class T(unittest.TestCase):
 def setUp(self):
  self.a=MultiAgentAuthority(b"a"*32,policy_sha256=H("1")); self.r=TrustedCandidateResolver(b"r"*32,policy_sha256=H("1"),authority=self.a); self.p=TrustedArtifactPromoter(b"p"*32,policy_sha256=H("1"),resolver=self.r)
 def score(self,n):
  sub=H("4"); art=H(n); w="workflow.035"; p=self.a.issue(AgentIdentity("planner.x","planner"),action="PLAN",workflow_id=w,subject_sha256=sub,artifact_sha256=H("5"),status="READY",issued_at=1); i=self.a.issue(AgentIdentity("impl."+n,"implementer"),action="IMPLEMENT",workflow_id=w,subject_sha256=sub,artifact_sha256=art,status="CANDIDATE",predecessor_sha256=p.sha256,issued_at=2); v=self.a.issue(AgentIdentity("verify."+n,"verifier"),action="VERIFY",workflow_id=w,subject_sha256=sub,artifact_sha256=art,status="PASS",predecessor_sha256=i.sha256,issued_at=3); rv=self.a.issue(AgentIdentity("review."+n,"reviewer"),action="REVIEW",workflow_id=w,subject_sha256=sub,artifact_sha256=art,status="APPROVE",predecessor_sha256=v.sha256,issued_at=4)
  return self.r.score(implementation=i,verification=v,review=rv,baseline_sha256=H("2"),suite_sha256=H("3"),correctness=100,risk=1,cost=2,complexity=3)
 def bundle(self):
  a,b=self.score("a"),self.score("b"); d=self.r.resolve([a,b]); s=a if d.winner_sha256==H("a") else b; rec=self.p.promote(resolution=d,selected_score=s,artifact_sha256=d.winner_sha256,artifact_size=123,created_at=9); return a,b,d,s,rec
 def test_promotes_exact_winner(self): self.assertEqual(self.p.inspect_receipt(self.bundle()[-1])["artifact_sha256"],H("a"))
 def test_non_winner_rejected(self):
  a,b,d,s,_=self.bundle()
  with self.assertRaises(ValueError): self.p.promote(resolution=d,selected_score=b,artifact_sha256=H("b"),artifact_size=1,created_at=1)
 def test_swapped_artifact_rejected(self):
  *_,d,s,_=self.bundle()
  with self.assertRaises(ValueError): self.p.promote(resolution=d,selected_score=s,artifact_sha256=H("f"),artifact_size=1,created_at=1)
 def test_tampered_score_rejected(self):
  a,b,d,s,_=self.bundle()
  with self.assertRaises(ValueError): self.p.promote(resolution=d,selected_score=replace(s,report=s.report+b"x"),artifact_sha256=d.winner_sha256,artifact_size=1,created_at=1)
 def test_tampered_receipt_invalid(self):
  rec=self.bundle()[-1]; self.assertIsNone(self.p.inspect_receipt(replace(rec,report=rec.report+b"x")))
 def test_foreign_key_receipt_invalid(self):
  rec=self.bundle()[-1]; q=TrustedArtifactPromoter(b"q"*32,policy_sha256=H("1"),resolver=self.r); self.assertIsNone(q.inspect_receipt(rec))
 def test_policy_mismatch_constructor(self):
  with self.assertRaises(ValueError): TrustedArtifactPromoter(b"p"*32,policy_sha256=H("9"),resolver=self.r)
 def test_production_plan_non_executable(self):
  rec=self.bundle()[-1]; x=self.p.plan(rec,environment="production",artifact_uri="artifact://sha256/"+H("a"),created_at=10); self.assertFalse(x.executable); self.assertFalse(x.release_authorized); self.assertIn("await_explicit_authorization",self.p.inspect_plan(x)["steps"])
 def test_staging_plan_non_authorizing(self):
  rec=self.bundle()[-1]; x=self.p.plan(rec,environment="staging",artifact_uri="artifact://sha256/"+H("a"),created_at=10); self.assertFalse(x.release_authorized)
 def test_uri_swap_rejected(self):
  rec=self.bundle()[-1]
  with self.assertRaises(ValueError): self.p.plan(rec,environment="staging",artifact_uri="artifact://sha256/"+H("f"),created_at=10)
 def test_http_uri_rejected(self):
  rec=self.bundle()[-1]
  with self.assertRaises(ValueError): self.p.plan(rec,environment="staging",artifact_uri="https://x/"+H("a"),created_at=10)
 def test_bad_environment_rejected(self):
  rec=self.bundle()[-1]
  with self.assertRaises(ValueError): self.p.plan(rec,environment="dev",artifact_uri="artifact://sha256/"+H("a"),created_at=10)
 def test_rollback_digest_bound(self):
  rec=self.bundle()[-1]; x=self.p.plan(rec,environment="production",artifact_uri="artifact://sha256/"+H("a"),rollback_artifact_sha256=H("c"),created_at=10); self.assertEqual(self.p.inspect_plan(x)["rollback_artifact_sha256"],H("c"))
 def test_bad_rollback_rejected(self):
  rec=self.bundle()[-1]
  with self.assertRaises(ValueError): self.p.plan(rec,environment="production",artifact_uri="artifact://sha256/"+H("a"),rollback_artifact_sha256="bad",created_at=10)
 def test_tampered_plan_invalid(self):
  rec=self.bundle()[-1]; x=self.p.plan(rec,environment="staging",artifact_uri="artifact://sha256/"+H("a"),created_at=10); self.assertIsNone(self.p.inspect_plan(replace(x,report=x.report+b"x")))
 def test_plan_deterministic(self):
  rec=self.bundle()[-1]; kw=dict(environment="staging",artifact_uri="artifact://sha256/"+H("a"),created_at=10); self.assertEqual(self.p.plan(rec,**kw).sha256,self.p.plan(rec,**kw).sha256)
 def test_negative_size_rejected(self):
  a,b,d,s,_=self.bundle()
  with self.assertRaises(ValueError): self.p.promote(resolution=d,selected_score=s,artifact_sha256=d.winner_sha256,artifact_size=-1,created_at=1)
 def test_release_authority_never_in_receipt(self): self.assertFalse(self.bundle()[-1].release_authorized)
if __name__=="__main__": unittest.main()
