import unittest
from dataclasses import replace
from bountyops_agent_orchestrator import *
from bountyops_task_leases import TaskLeaseAuthority
from bountyops_multi_agent_authority import AgentIdentity

P="a"*64; K=b"k"*32

def make(tasks=None):
 l=TaskLeaseAuthority(K,policy_sha256=P,workflow_id="workflow-033")
 tasks=tasks or (AgentTask("task-a",(),("src/a.py",),2),AgentTask("task-b",(),("src/b.py",),2),AgentTask("task-c",("task-a","task-b"),("src/c.py",),2))
 return AgentOrchestrator(tasks,l,workflow_id="workflow-033"),l
class T(unittest.TestCase):
 def test_ready_roots(self): self.assertEqual(make()[0].ready(),("task-a","task-b"))
 def test_parallel_nonconflicting(self):
  o,_=make(); self.assertIsNotNone(o.dispatch("task-a",AgentIdentity("impl-a","implementer"),issued_at=1,expires_at=10)); self.assertIsNotNone(o.dispatch("task-b",AgentIdentity("impl-b","implementer"),issued_at=1,expires_at=10))
 def test_dependency_waits(self): self.assertIsNone(make()[0].dispatch("task-c",AgentIdentity("impl-c","implementer"),issued_at=1,expires_at=10))
 def test_dependency_unlocks(self):
  o,_=make(); a=o.dispatch("task-a",AgentIdentity("impl-a","implementer"),issued_at=1,expires_at=10); b=o.dispatch("task-b",AgentIdentity("impl-b","implementer"),issued_at=1,expires_at=10); self.assertTrue(o.complete(a,verified=True,now=2)); self.assertTrue(o.complete(b,verified=True,now=2)); self.assertEqual(o.ready(),("task-c",))
 def test_failure_propagates(self):
  o,_=make(); a=o.dispatch("task-a",AgentIdentity("impl-a","implementer"),issued_at=1,expires_at=10); o.complete(a,verified=False,now=2); self.assertEqual(o.state["task-c"],"BLOCKED")
 def test_retry(self):
  o,_=make(); a=o.dispatch("task-a",AgentIdentity("impl-a","implementer"),issued_at=1,expires_at=10); o.complete(a,verified=False,retryable=True,now=2); self.assertIn("task-a",o.ready())
 def test_retry_budget(self):
  o,_=make(); i=AgentIdentity("impl-a","implementer"); a=o.dispatch("task-a",i,issued_at=1,expires_at=10); o.complete(a,verified=False,retryable=True,now=2); a=o.dispatch("task-a",i,issued_at=3,expires_at=10); o.complete(a,verified=False,retryable=True,now=4); self.assertEqual(o.state["task-a"],"FAILED")
 def test_overlap_blocks_parallel(self):
  tasks=(AgentTask("task-a",(),("src",),2),AgentTask("task-b",(),("src/b.py",),2)); o,_=make(tasks); self.assertIsNotNone(o.dispatch("task-a",AgentIdentity("impl-a","implementer"),issued_at=1,expires_at=10)); self.assertIsNone(o.dispatch("task-b",AgentIdentity("impl-b","implementer"),issued_at=1,expires_at=10))
 def test_nonimplementer_blocked(self): self.assertIsNone(make()[0].dispatch("task-a",AgentIdentity("plan-a","planner"),issued_at=1,expires_at=10))
 def test_duplicate_dispatch_blocked(self):
  o,_=make(); i=AgentIdentity("impl-a","implementer"); self.assertIsNotNone(o.dispatch("task-a",i,issued_at=1,expires_at=10)); self.assertIsNone(o.dispatch("task-a",i,issued_at=2,expires_at=10))
 def test_tampered_dispatch(self):
  o,_=make(); d=o.dispatch("task-a",AgentIdentity("impl-a","implementer"),issued_at=1,expires_at=10); self.assertFalse(o.complete(replace(d,dispatch_sha256="0"*64),verified=True,now=2))
 def test_wrong_actor_dispatch(self):
  o,_=make(); d=o.dispatch("task-a",AgentIdentity("impl-a","implementer"),issued_at=1,expires_at=10); self.assertFalse(o.complete(replace(d,actor_id="impl-x"),verified=True,now=2))
 def test_expiry_requeues(self):
  o,_=make(); o.dispatch("task-a",AgentIdentity("impl-a","implementer"),issued_at=1,expires_at=3); self.assertEqual(o.expire(3),("task-a",)); self.assertIn("task-a",o.ready())
 def test_expiry_exhausts(self):
  o,_=make(); i=AgentIdentity("impl-a","implementer"); o.dispatch("task-a",i,issued_at=1,expires_at=2); o.expire(2); o.dispatch("task-a",i,issued_at=3,expires_at=4); o.expire(4); self.assertEqual(o.state["task-a"],"FAILED")
 def test_stale_completion_after_expiry(self):
  o,_=make(); d=o.dispatch("task-a",AgentIdentity("impl-a","implementer"),issued_at=1,expires_at=2); o.expire(2); self.assertFalse(o.complete(d,verified=True,now=3))
 def test_snapshot_deterministic(self):
  o,_=make(); self.assertEqual(o.snapshot().sha256,o.snapshot().sha256)
 def test_snapshot_no_release(self): self.assertFalse(make()[0].snapshot().release_authorized)
 def test_dispatch_no_release(self): self.assertFalse(make()[0].dispatch("task-a",AgentIdentity("impl-a","implementer"),issued_at=1,expires_at=10).release_authorized)
 def test_cycle_rejected(self):
  with self.assertRaises(ValueError): make((AgentTask("task-a",("task-b",),("a",)),AgentTask("task-b",("task-a",),("b",))))
 def test_unknown_dependency_rejected(self):
  with self.assertRaises(ValueError): make((AgentTask("task-a",("task-z",),("a",)),))
if __name__=='__main__': unittest.main()
