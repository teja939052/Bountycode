import unittest
from dataclasses import replace
from bountyops_multi_agent_authority import *

H=lambda c: c*64
class T(unittest.TestCase):
 def setUp(self):
  self.a=MultiAgentAuthority(b'k'*32,policy_sha256=H('a')); self.s=H('b'); self.c=H('c'); self.w='workflow-031'
  self.p=AgentIdentity('planner-1','planner'); self.i=AgentIdentity('impl-1','implementer'); self.v=AgentIdentity('verify-1','verifier'); self.r=AgentIdentity('review-1','reviewer')
 def chain(self,vs='PASS',rs='APPROVE',v=None,r=None):
  p=self.a.issue(self.p,action='PLAN',workflow_id=self.w,subject_sha256=self.s,artifact_sha256=self.s,status='READY',issued_at=1)
  i=self.a.issue(self.i,action='IMPLEMENT',workflow_id=self.w,subject_sha256=self.s,artifact_sha256=self.c,status='CANDIDATE',predecessor_sha256=p.sha256,issued_at=2)
  v=self.a.issue(v or self.v,action='VERIFY',workflow_id=self.w,subject_sha256=self.s,artifact_sha256=self.c,status=vs,predecessor_sha256=i.sha256,issued_at=3)
  r=self.a.issue(r or self.r,action='REVIEW',workflow_id=self.w,subject_sha256=self.s,artifact_sha256=self.c,status=rs,predecessor_sha256=v.sha256,issued_at=4)
  return p,i,v,r
 def test_accept(self): self.assertEqual(self.a.decide(*self.chain()).status,'ACCEPTED')
 def test_no_release(self): self.assertFalse(self.a.decide(*self.chain()).release_authorized)
 def test_impl_cannot_verify(self):
  with self.assertRaises(ValueError): self.a.issue(self.i,action='VERIFY',workflow_id=self.w,subject_sha256=self.s,artifact_sha256=self.c,status='PASS',issued_at=1)
 def test_impl_identity_cannot_be_verifier(self): self.assertEqual(self.a.decide(*self.chain(v=AgentIdentity('impl-1','verifier'))).status,'BLOCKED')
 def test_impl_identity_cannot_review(self): self.assertEqual(self.a.decide(*self.chain(r=AgentIdentity('impl-1','reviewer'))).status,'BLOCKED')
 def test_verifier_and_reviewer_distinct(self): self.assertEqual(self.a.decide(*self.chain(r=AgentIdentity('verify-1','reviewer'))).status,'BLOCKED')
 def test_failed_verify_blocks(self): self.assertEqual(self.a.decide(*self.chain(vs='FAIL')).status,'BLOCKED')
 def test_reject_review_blocks(self): self.assertEqual(self.a.decide(*self.chain(rs='REJECT')).status,'BLOCKED')
 def test_tamper_blocks(self):
  q=list(self.chain()); q[2]=replace(q[2],report=q[2].report+b'x'); self.assertEqual(self.a.decide(*q).status,'BLOCKED')
 def test_foreign_key_blocks(self):
  q=list(self.chain()); other=MultiAgentAuthority(b'z'*32,policy_sha256=H('a')); p=other.issue(self.v,action='VERIFY',workflow_id=self.w,subject_sha256=self.s,artifact_sha256=self.c,status='PASS',predecessor_sha256=q[1].sha256,issued_at=3); q[2]=p; self.assertEqual(self.a.decide(*q).status,'BLOCKED')
 def test_foreign_policy_blocks(self):
  q=list(self.chain()); other=MultiAgentAuthority(b'k'*32,policy_sha256=H('d')); p=other.issue(self.v,action='VERIFY',workflow_id=self.w,subject_sha256=self.s,artifact_sha256=self.c,status='PASS',predecessor_sha256=q[1].sha256,issued_at=3); q[2]=p; self.assertEqual(self.a.decide(*q).status,'BLOCKED')
 def test_broken_chain_blocks(self):
  p,i,v,r=self.chain(); v=self.a.issue(self.v,action='VERIFY',workflow_id=self.w,subject_sha256=self.s,artifact_sha256=self.c,status='PASS',predecessor_sha256=H('e'),issued_at=3); self.assertEqual(self.a.decide(p,i,v,r).status,'BLOCKED')
 def test_artifact_swap_blocks(self):
  p,i,v,r=self.chain(); v=self.a.issue(self.v,action='VERIFY',workflow_id=self.w,subject_sha256=self.s,artifact_sha256=H('f'),status='PASS',predecessor_sha256=i.sha256,issued_at=3); r=self.a.issue(self.r,action='REVIEW',workflow_id=self.w,subject_sha256=self.s,artifact_sha256=H('f'),status='APPROVE',predecessor_sha256=v.sha256,issued_at=4); self.assertEqual(self.a.decide(p,i,v,r).status,'BLOCKED')
 def test_subject_mismatch_blocks(self):
  p,i,v,r=self.chain(); r=self.a.issue(self.r,action='REVIEW',workflow_id=self.w,subject_sha256=H('e'),artifact_sha256=self.c,status='APPROVE',predecessor_sha256=v.sha256,issued_at=4); self.assertEqual(self.a.decide(p,i,v,r).status,'BLOCKED')
 def test_workflow_mismatch_blocks(self):
  p,i,v,r=self.chain(); r=self.a.issue(self.r,action='REVIEW',workflow_id='workflow-other',subject_sha256=self.s,artifact_sha256=self.c,status='APPROVE',predecessor_sha256=v.sha256,issued_at=4); self.assertEqual(self.a.decide(p,i,v,r).status,'BLOCKED')
 def test_deterministic_evidence(self): self.assertEqual(self.chain()[0],self.chain()[0])
if __name__=='__main__': unittest.main()
