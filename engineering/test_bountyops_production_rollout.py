import unittest
from dataclasses import replace
from bountyops_production_rollout import *
H=lambda c:c*64
class T(unittest.TestCase):
 def setUp(self): self.g=ProductionRolloutAuthority(b"k"*32,policy_sha256=H("1")); self.st=self.g.attest_staging(artifact_sha256=H("a"),staging_verification_sha256=H("b"),staging_deployment_id="stage.1",status="HEALTHY",verified_at=10)
 def auth(self,**kw):
  d=dict(staging=self.st,human_id="human.release",artifact_sha256=H("a"),rollout=(10,50,100),rollback_artifact_sha256=H("9"),authorized_at=20,expires_at=100); d.update(kw); return self.g.authorize_production(**d)
 def test_01(self): self.assertEqual(self.g.start(self.auth(),now=21).percent,10)
 def test_02(self):
  b=self.g.attest_staging(artifact_sha256=H("a"),staging_verification_sha256=H("b"),staging_deployment_id="stage.1",status="BLOCKED",verified_at=10)
  with self.assertRaises(ValueError): self.auth(staging=b)
 def test_03(self):
  with self.assertRaises(ValueError): self.auth(artifact_sha256=H("c"))
 def test_04(self):
  with self.assertRaises(ValueError): self.auth(human_id="agent.x")
 def test_05(self):
  with self.assertRaises(ValueError): self.auth(rollout=(50,10,100))
 def test_06(self):
  with self.assertRaises(ValueError): self.auth(rollout=(10,50))
 def test_07(self):
  a=self.auth(authorized_at=10,expires_at=20)
  with self.assertRaises(ValueError): self.g.start(a,now=21)
 def test_08(self):
  a=self.auth(); self.g.start(a,now=21)
  with self.assertRaises(ValueError): self.g.start(a,now=22)
 def test_09(self):
  o=self.g.start(self.auth(),now=21); self.assertEqual(self.g.observe(o,healthy=True,behavior_ok=True,observed_at=30).percent,50)
 def test_10(self):
  o=self.g.start(self.auth(),now=21); self.assertEqual(self.g.observe(o,healthy=False,behavior_ok=True,observed_at=30).status,"ROLLBACK_REQUIRED")
 def test_11(self):
  o=self.g.start(self.auth(),now=21); self.assertEqual(self.g.observe(o,healthy=True,behavior_ok=False,observed_at=30).status,"ROLLBACK_REQUIRED")
 def test_12(self):
  o=self.g.start(self.auth(),now=21)
  for t in (30,40,50): o=self.g.observe(o,healthy=True,behavior_ok=True,observed_at=t)
  self.assertEqual((o.status,o.percent),("COMPLETE",100))
 def test_13(self):
  o=self.g.start(self.auth(),now=21); o=self.g.observe(o,healthy=False,behavior_ok=True,observed_at=30); self.assertEqual(self.g.rollback(o,executed_artifact_sha256=H("9"),rolled_back_at=31).status,"ROLLED_BACK")
 def test_14(self):
  o=self.g.start(self.auth(),now=21); o=self.g.observe(o,healthy=False,behavior_ok=True,observed_at=30)
  with self.assertRaises(ValueError): self.g.rollback(o,executed_artifact_sha256=H("8"),rolled_back_at=31)
 def test_15(self):
  o=self.g.start(self.auth(),now=21)
  with self.assertRaises(ValueError): self.g.rollback(o,executed_artifact_sha256=H("9"),rolled_back_at=31)
 def test_16(self):
  a=self.auth()
  with self.assertRaises(ValueError): self.g.start(replace(a,report=a.report+b"x"),now=21)
 def test_17(self): self.assertIsNone(ProductionRolloutAuthority(b"x"*32,policy_sha256=H("1")).inspect(self.auth()))
 def test_18(self):
  a=self.auth(); o=self.g.start(a,now=21); self.assertFalse(a.release_authorized); self.assertFalse(o.release_authorized)
if __name__=="__main__":unittest.main()
