import dataclasses,hashlib,json,unittest
from bountyops_multi_agent_authority import AgentIdentity
from bountyops_task_leases import TaskLeaseAuthority,LeaseEvidence

H=lambda x:hashlib.sha256(x.encode()).hexdigest()
class T(unittest.TestCase):
 def setUp(self): self.a=TaskLeaseAuthority(b'k'*32,policy_sha256=H('p'),workflow_id='workflow-032'); self.i=AgentIdentity('impl-a','implementer'); self.j=AgentIdentity('impl-b','implementer')
 def acq(self,who=None,task='task-a',scope=('engineering/a.py',),start=10,end=20): return self.a.acquire(who or self.i,task_id=task,scope=scope,issued_at=start,expires_at=end)
 def test_acquire_and_write(self):
  d=self.acq(); self.assertEqual(d.status,'ACQUIRED'); self.assertEqual(self.a.authorize_write(d.evidence,self.i,path='engineering/a.py',now=11).status,'AUTHORIZED'); self.assertFalse(d.release_authorized)
 def test_overlap_exact_conflicts(self): self.assertEqual((self.acq(),self.acq(self.j,'task-b'))[1].status,'CONFLICT')
 def test_parent_child_conflicts(self): self.acq(scope=('engineering',)); self.assertEqual(self.acq(self.j,'task-b',('engineering/x.py',)).status,'CONFLICT')
 def test_unrelated_scope_allowed(self): self.acq(); self.assertEqual(self.acq(self.j,'task-b',('docs/x.md',)).status,'ACQUIRED')
 def test_outside_scope_blocked(self): d=self.acq(); self.assertEqual(self.a.authorize_write(d.evidence,self.i,path='engineering/b.py',now=11).status,'BLOCKED')
 def test_wrong_owner_blocked(self): d=self.acq(); self.assertEqual(self.a.authorize_write(d.evidence,self.j,path='engineering/a.py',now=11).status,'BLOCKED')
 def test_expired_blocked_and_recoverable(self):
  d=self.acq(); self.assertEqual(self.a.authorize_write(d.evidence,self.i,path='engineering/a.py',now=20).status,'BLOCKED'); self.assertEqual(self.acq(self.j,'task-b',start=20,end=30).status,'ACQUIRED')
 def test_renew_supersedes_old_token(self):
  d=self.acq(); n=self.a.renew(d.evidence,self.i,issued_at=12,expires_at=30); self.assertEqual(n.status,'RENEWED'); self.assertEqual(self.a.authorize_write(d.evidence,self.i,path='engineering/a.py',now=13).status,'BLOCKED'); self.assertEqual(self.a.authorize_write(n.evidence,self.i,path='engineering/a.py',now=13).status,'AUTHORIZED')
 def test_release_frees_scope(self):
  d=self.acq(); self.assertEqual(self.a.release(d.evidence,self.i,now=12).status,'RELEASED'); self.assertEqual(self.acq(self.j,'task-b',start=12,end=22).status,'ACQUIRED')
 def test_old_token_after_release_blocked(self): d=self.acq(); self.a.release(d.evidence,self.i,now=12); self.assertEqual(self.a.authorize_write(d.evidence,self.i,path='engineering/a.py',now=13).status,'BLOCKED')
 def test_handoff_transfers_ownership(self):
  d=self.acq(); h=self.a.handoff(d.evidence,self.i,self.j,issued_at=12,expires_at=30); self.assertEqual(h.status,'HANDED_OFF'); self.assertEqual(self.a.authorize_write(d.evidence,self.i,path='engineering/a.py',now=13).status,'BLOCKED'); self.assertEqual(self.a.authorize_write(h.evidence,self.j,path='engineering/a.py',now=13).status,'AUTHORIZED')
 def test_handoff_epoch_increases(self): d=self.acq(); h=self.a.handoff(d.evidence,self.i,self.j,issued_at=12,expires_at=30); self.assertEqual(self.a.inspect(h.evidence)['epoch'],2)
 def test_tamper_rejected(self):
  d=self.acq(); p=json.loads(d.evidence.report); p['actor_id']='impl-b'; b=json.dumps(p,separators=(',',':'),sort_keys=True).encode(); bad=dataclasses.replace(d.evidence,report=b,sha256=hashlib.sha256(b).hexdigest()); self.assertIsNone(self.a.inspect(bad))
 def test_foreign_policy_rejected(self):
  d=self.acq(); other=TaskLeaseAuthority(b'k'*32,policy_sha256=H('q'),workflow_id='workflow-032'); self.assertIsNone(other.inspect(d.evidence))
 def test_foreign_key_rejected(self): d=self.acq(); other=TaskLeaseAuthority(b'z'*32,policy_sha256=H('p'),workflow_id='workflow-032'); self.assertIsNone(other.inspect(d.evidence))
 def test_non_implementer_cannot_acquire(self):
  with self.assertRaises(ValueError): self.acq(AgentIdentity('planner-a','planner'))
 def test_scope_normalized_deterministically(self):
  d=self.acq(scope=('z.py','a.py','z.py')); self.assertEqual(tuple(self.a.inspect(d.evidence)['scope']),('a.py','z.py'))
 def test_path_traversal_rejected(self):
  with self.assertRaises(ValueError): self.acq(scope=('../x.py',))
 def test_release_has_no_release_authority(self): d=self.acq(); r=self.a.release(d.evidence,self.i,now=12); self.assertFalse(r.release_authorized); self.assertFalse(r.evidence.release_authorized)
 def test_expire_is_deterministic(self): self.acq(); self.assertEqual(self.a.expire(20),('task-a',)); self.assertEqual(self.a.expire(21),())
if __name__=='__main__':unittest.main()
