import unittest
from dataclasses import replace
from bountyops_multi_agent_authority import MultiAgentAuthority,AgentIdentity
from bountyops_candidate_resolution import TrustedCandidateResolver
from bountyops_artifact_promotion import TrustedArtifactPromoter
from bountyops_release_authorization import ExplicitReleaseAuthority
H=lambda c:c*64
class T(unittest.TestCase):
 def setUp(self):
  self.a=MultiAgentAuthority(b'a'*32,policy_sha256=H('1')); self.r=TrustedCandidateResolver(b'r'*32,policy_sha256=H('1'),authority=self.a); self.p=TrustedArtifactPromoter(b'p'*32,policy_sha256=H('1'),resolver=self.r); self.x=ExplicitReleaseAuthority(b'x'*32,policy_sha256=H('1'),promoter=self.p,max_ttl=100)
 def bundle(self,env='staging'):
  sub=H('4'); w='workflow.036'; scores=[]
  for n in ('a','b'):
   art=H(n); pl=self.a.issue(AgentIdentity('planner.'+n,'planner'),action='PLAN',workflow_id=w,subject_sha256=sub,artifact_sha256=H('5'),status='READY',issued_at=1); i=self.a.issue(AgentIdentity('impl.'+n,'implementer'),action='IMPLEMENT',workflow_id=w,subject_sha256=sub,artifact_sha256=art,status='CANDIDATE',predecessor_sha256=pl.sha256,issued_at=2); v=self.a.issue(AgentIdentity('verify.'+n,'verifier'),action='VERIFY',workflow_id=w,subject_sha256=sub,artifact_sha256=art,status='PASS',predecessor_sha256=i.sha256,issued_at=3); rv=self.a.issue(AgentIdentity('review.'+n,'reviewer'),action='REVIEW',workflow_id=w,subject_sha256=sub,artifact_sha256=art,status='APPROVE',predecessor_sha256=v.sha256,issued_at=4); scores.append(self.r.score(implementation=i,verification=v,review=rv,baseline_sha256=H('2'),suite_sha256=H('3'),correctness=100,risk=1,cost=2,complexity=3))
  d=self.r.resolve(scores); s=next(z for z in scores if self.r.inspect(z)['candidate_sha256']==d.winner_sha256); rec=self.p.promote(resolution=d,selected_score=s,artifact_sha256=d.winner_sha256,artifact_size=10,created_at=5); plan=self.p.plan(rec,environment=env,artifact_uri='artifact://sha256/'+d.winner_sha256,created_at=6); return rec,plan
 def auth(self,rec,plan,**kw):
  d=dict(approver_id='human:owner',operation='deploy_staging',approved_at=10,expires_at=50,explicit_approval=True); d.update(kw); return self.x.authorize(receipt=rec,plan=plan,**d)
 def test_explicit_human_approval_mints_receipt(self):
  r,p=self.bundle(); a=self.auth(r,p); self.assertIsNotNone(self.x.inspect(a,now=20)); self.assertFalse(a.release_authorized)
 def test_missing_explicit_approval_rejected(self):
  r,p=self.bundle(); self.assertRaises(ValueError,self.auth,r,p,explicit_approval=False)
 def test_agent_identity_cannot_approve(self):
  r,p=self.bundle(); self.assertRaises(ValueError,self.auth,r,p,approver_id='agent:verifier')
 def test_production_deliberately_blocked(self):
  r,p=self.bundle('production'); self.assertRaises(ValueError,self.auth,r,p)
 def test_expired_authorization_invalid(self):
  r,p=self.bundle(); a=self.auth(r,p); self.assertIsNone(self.x.inspect(a,now=51))
 def test_not_yet_valid_invalid(self):
  r,p=self.bundle(); a=self.auth(r,p); self.assertIsNone(self.x.inspect(a,now=9))
 def test_ttl_bounded(self):
  r,p=self.bundle(); self.assertRaises(ValueError,self.auth,r,p,expires_at=111)
 def test_tampered_auth_invalid(self):
  r,p=self.bundle(); a=self.auth(r,p); self.assertIsNone(self.x.inspect(replace(a,report=a.report+b'x'),now=20))
 def test_foreign_key_invalid(self):
  r,p=self.bundle(); a=self.auth(r,p); y=ExplicitReleaseAuthority(b'y'*32,policy_sha256=H('1'),promoter=self.p); self.assertIsNone(y.inspect(a,now=20))
 def test_plan_swap_rejected_on_consume(self):
  r,p=self.bundle(); a=self.auth(r,p); r2,p2=self.bundle(); p2=replace(p2,sha256=H('f')); self.assertRaises(ValueError,self.x.consume,a,receipt=r,plan=p2,operation='deploy_staging',now=20)
 def test_receipt_swap_rejected_on_consume(self):
  r,p=self.bundle(); a=self.auth(r,p); self.assertRaises(ValueError,self.x.consume,a,receipt=replace(r,sha256=H('f')),plan=p,operation='deploy_staging',now=20)
 def test_operation_swap_rejected(self):
  r,p=self.bundle(); a=self.auth(r,p); self.assertRaises(ValueError,self.x.consume,a,receipt=r,plan=p,operation='rollback',now=20)
 def test_consume_makes_staging_executable(self):
  r,p=self.bundle(); a=self.auth(r,p); o=self.x.consume(a,receipt=r,plan=p,operation='deploy_staging',now=20); q=self.x.inspect_operation(o); self.assertTrue(o.executable); self.assertEqual(q['environment'],'staging'); self.assertFalse(o.release_authorized)
 def test_authorization_single_use(self):
  r,p=self.bundle(); a=self.auth(r,p); self.x.consume(a,receipt=r,plan=p,operation='deploy_staging',now=20); self.assertRaises(ValueError,self.x.consume,a,receipt=r,plan=p,operation='deploy_staging',now=21)
 def test_tampered_operation_invalid(self):
  r,p=self.bundle(); a=self.auth(r,p); o=self.x.consume(a,receipt=r,plan=p,operation='deploy_staging',now=20); self.assertIsNone(self.x.inspect_operation(replace(o,report=o.report+b'x')))
 def test_policy_mismatch_constructor(self): self.assertRaises(ValueError,ExplicitReleaseAuthority,b'x'*32,policy_sha256=H('9'),promoter=self.p)
 def test_invalid_operation_not_authorizable(self):
  r,p=self.bundle(); self.assertRaises(ValueError,self.auth,r,p,operation='deploy_production')
 def test_receipt_plan_binding_checked_at_authorize(self):
  r,p=self.bundle(); self.assertRaises(ValueError,self.x.authorize,receipt=replace(r,sha256=H('f')),plan=p,approver_id='human:owner',operation='deploy_staging',approved_at=10,expires_at=20,explicit_approval=True)
if __name__=='__main__': unittest.main()
