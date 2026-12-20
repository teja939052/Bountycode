import unittest
from dataclasses import replace
from bountyops_multi_agent_authority import MultiAgentAuthority,AgentIdentity
from bountyops_candidate_resolution import TrustedCandidateResolver
from bountyops_artifact_promotion import TrustedArtifactPromoter
from bountyops_release_authorization import ExplicitReleaseAuthority
from bountyops_staging_execution import TrustedStagingExecutor,IndependentStagingVerifier
H=lambda c:c*64
class Base(unittest.TestCase):
 def setUp(self):
  self.a=MultiAgentAuthority(b'a'*32,policy_sha256=H('1')); self.r=TrustedCandidateResolver(b'r'*32,policy_sha256=H('1'),authority=self.a); self.p=TrustedArtifactPromoter(b'p'*32,policy_sha256=H('1'),resolver=self.r); self.x=ExplicitReleaseAuthority(b'x'*32,policy_sha256=H('1'),promoter=self.p,max_ttl=100)
 def bundle(self,env='staging'):
  sub=H('4'); w='workflow.036'; scores=[]
  for n in ('a','b'):
   art=H(n); pl=self.a.issue(AgentIdentity('planner.'+n,'planner'),action='PLAN',workflow_id=w,subject_sha256=sub,artifact_sha256=H('5'),status='READY',issued_at=1); i=self.a.issue(AgentIdentity('impl.'+n,'implementer'),action='IMPLEMENT',workflow_id=w,subject_sha256=sub,artifact_sha256=art,status='CANDIDATE',predecessor_sha256=pl.sha256,issued_at=2); v=self.a.issue(AgentIdentity('verify.'+n,'verifier'),action='VERIFY',workflow_id=w,subject_sha256=sub,artifact_sha256=art,status='PASS',predecessor_sha256=i.sha256,issued_at=3); rv=self.a.issue(AgentIdentity('review.'+n,'reviewer'),action='REVIEW',workflow_id=w,subject_sha256=sub,artifact_sha256=art,status='APPROVE',predecessor_sha256=v.sha256,issued_at=4); scores.append(self.r.score(implementation=i,verification=v,review=rv,baseline_sha256=H('2'),suite_sha256=H('3'),correctness=100,risk=1,cost=2,complexity=3))
  d=self.r.resolve(scores); s=next(z for z in scores if self.r.inspect(z)['candidate_sha256']==d.winner_sha256); rec=self.p.promote(resolution=d,selected_score=s,artifact_sha256=d.winner_sha256,artifact_size=10,created_at=5); plan=self.p.plan(rec,environment=env,artifact_uri='artifact://sha256/'+d.winner_sha256,created_at=6); return rec,plan
 def auth(self,rec,plan,**kw):
  d=dict(approver_id='human:owner',operation='deploy_staging',approved_at=10,expires_at=50,explicit_approval=True); d.update(kw); return self.x.authorize(receipt=rec,plan=plan,**d)

class T(Base):
 def setUp(self):
  super().setUp(); self.e=TrustedStagingExecutor(b'e'*32,policy_sha256=H('1'),authority=self.x,provider_id='provider.staging'); self.v=IndependentStagingVerifier(b'v'*32,policy_sha256=H('1'),executor=self.e,verifier_id='verifier.staging')
 def op(self):
  r,p=self.bundle(); a=self.auth(r,p); return self.x.consume(a,receipt=r,plan=p,operation='deploy_staging',now=20)
 def deploy(self,status='SUCCEEDED',art=None,did='deploy-123'):
  o=self.op(); q=self.x.inspect_operation(o); art=q['artifact_sha256'] if art is None else art
  return o,self.e.execute(o,provider_deployment_id=did,observed_artifact_sha256=art,status=status,executed_at=21)
 def test_success_receipt_bound(self):
  o,r=self.deploy(); p=self.e.inspect(r); self.assertEqual(p['authorized_operation_sha256'],o.sha256); self.assertEqual(p['status'],'SUCCEEDED'); self.assertFalse(r.release_authorized)
 def test_operation_single_execution(self):
  o=self.op(); q=self.x.inspect_operation(o); self.e.execute(o,provider_deployment_id='deploy-1',observed_artifact_sha256=q['artifact_sha256'],status='SUCCEEDED',executed_at=21); self.assertRaises(ValueError,self.e.execute,o,provider_deployment_id='deploy-2',observed_artifact_sha256=q['artifact_sha256'],status='SUCCEEDED',executed_at=22)
 def test_wrong_artifact_rejected(self): self.assertRaises(ValueError,self.deploy,art=H('f'))
 def test_success_requires_deployment_identity(self): self.assertRaises(ValueError,self.deploy,did='')
 def test_failed_provider_never_healthy(self):
  _,r=self.deploy(status='FAILED',did=None,art=None); p=self.e.inspect(r); v=self.v.verify(r,observed_deployment_id=p['provider_deployment_id'],observed_artifact_sha256=p['artifact_sha256'],health_ok=True,behavior_ok=True,verified_at=22); self.assertEqual(self.v.inspect(v)['status'],'BLOCKED')
 def test_unknown_provider_never_healthy(self):
  _,r=self.deploy(status='UNKNOWN',did=None,art=None); p=self.e.inspect(r); v=self.v.verify(r,observed_deployment_id=p['provider_deployment_id'],observed_artifact_sha256=p['artifact_sha256'],health_ok=True,behavior_ok=True,verified_at=22); self.assertEqual(self.v.inspect(v)['status'],'BLOCKED')
 def test_healthy_requires_both_checks(self):
  _,r=self.deploy(); p=self.e.inspect(r); v=self.v.verify(r,observed_deployment_id=p['provider_deployment_id'],observed_artifact_sha256=p['artifact_sha256'],health_ok=True,behavior_ok=True,verified_at=22); self.assertEqual(self.v.inspect(v)['status'],'HEALTHY')
 def test_health_failure_blocks(self):
  _,r=self.deploy(); p=self.e.inspect(r); v=self.v.verify(r,observed_deployment_id=p['provider_deployment_id'],observed_artifact_sha256=p['artifact_sha256'],health_ok=False,behavior_ok=True,verified_at=22); self.assertEqual(self.v.inspect(v)['status'],'BLOCKED')
 def test_behavior_failure_blocks(self):
  _,r=self.deploy(); p=self.e.inspect(r); v=self.v.verify(r,observed_deployment_id=p['provider_deployment_id'],observed_artifact_sha256=p['artifact_sha256'],health_ok=True,behavior_ok=False,verified_at=22); self.assertEqual(self.v.inspect(v)['status'],'BLOCKED')
 def test_observed_deployment_swap_blocks(self):
  _,r=self.deploy(); p=self.e.inspect(r); v=self.v.verify(r,observed_deployment_id='deploy-other',observed_artifact_sha256=p['artifact_sha256'],health_ok=True,behavior_ok=True,verified_at=22); self.assertEqual(self.v.inspect(v)['status'],'BLOCKED')
 def test_observed_artifact_swap_blocks(self):
  _,r=self.deploy(); p=self.e.inspect(r); v=self.v.verify(r,observed_deployment_id=p['provider_deployment_id'],observed_artifact_sha256=H('f'),health_ok=True,behavior_ok=True,verified_at=22); self.assertEqual(self.v.inspect(v)['status'],'BLOCKED')
 def test_tampered_receipt_rejected(self):
  _,r=self.deploy(); self.assertIsNone(self.e.inspect(replace(r,report=r.report+b'x')))
 def test_foreign_executor_key_rejects(self):
  _,r=self.deploy(); z=TrustedStagingExecutor(b'z'*32,policy_sha256=H('1'),authority=self.x,provider_id='provider.staging'); self.assertIsNone(z.inspect(r))
 def test_wrong_provider_rejects_receipt(self):
  _,r=self.deploy(); z=TrustedStagingExecutor(b'e'*32,policy_sha256=H('1'),authority=self.x,provider_id='provider.other'); self.assertIsNone(z.inspect(r))
 def test_tampered_verification_rejected(self):
  _,r=self.deploy(); p=self.e.inspect(r); v=self.v.verify(r,observed_deployment_id=p['provider_deployment_id'],observed_artifact_sha256=p['artifact_sha256'],health_ok=True,behavior_ok=True,verified_at=22); self.assertIsNone(self.v.inspect(replace(v,report=v.report+b'x')))
 def test_foreign_verifier_key_rejects(self):
  _,r=self.deploy(); p=self.e.inspect(r); v=self.v.verify(r,observed_deployment_id=p['provider_deployment_id'],observed_artifact_sha256=p['artifact_sha256'],health_ok=True,behavior_ok=True,verified_at=22); z=IndependentStagingVerifier(b'z'*32,policy_sha256=H('1'),executor=self.e,verifier_id='verifier.staging'); self.assertIsNone(z.inspect(v))
 def test_policy_mismatch_executor_rejected(self): self.assertRaises(ValueError,TrustedStagingExecutor,b'e'*32,policy_sha256=H('9'),authority=self.x,provider_id='provider.staging')
 def test_no_release_authority(self):
  _,r=self.deploy(); p=self.e.inspect(r); v=self.v.verify(r,observed_deployment_id=p['provider_deployment_id'],observed_artifact_sha256=p['artifact_sha256'],health_ok=True,behavior_ok=True,verified_at=22); self.assertFalse(v.release_authorized); self.assertFalse(self.v.inspect(v)['release_authorized'])
if __name__=='__main__': unittest.main()
