import unittest
from dataclasses import replace
from bountyops_mission_controller import *
H=lambda c:c*64
class T(unittest.TestCase):
 def setUp(self):self.c=MissionController(b"k"*32,policy_sha256=H("1"));self.m=self.c.start(mission_id="mission.040",repository_sha256=H("a"),commit_sha256=H("b"),started_at=1)
 def adv(self,m,to,n,h=None):return self.c.advance(m,to_stage=to,evidence_sha256=H(n),updated_at=int(n,16)+2,human_id=h)
 def to_gate(self):
  m=self.m
  for st,n in [("INTELLIGENCE","1"),("PLANNED","2"),("IMPLEMENTING","3"),("VERIFIED","4"),("SELECTED","5"),("PROMOTED","6"),("WAITING_STAGING_AUTH","7")]:m=self.adv(m,st,n)
  return m
 def test_start(self):self.assertEqual(self.c.summary(self.m)["stage"],"REPOSITORY")
 def test_normal_chain(self):self.assertEqual(self.to_gate() and self.c.summary(self.to_gate())["stage"],"WAITING_STAGING_AUTH")
 def test_staging_gate_requires_human(self):
  with self.assertRaises(ValueError):self.adv(self.to_gate(),"STAGING","8")
 def test_agent_not_human(self):
  with self.assertRaises(ValueError):self.adv(self.to_gate(),"STAGING","8","agent.release")
 def test_human_staging(self):self.assertEqual(self.c.summary(self.adv(self.to_gate(),"STAGING","8","human.ops"))["stage"],"STAGING")
 def test_production_gate(self):
  m=self.adv(self.to_gate(),"STAGING","8","human.ops");m=self.adv(m,"STAGING_HEALTHY","9");m=self.adv(m,"WAITING_PRODUCTION_AUTH","a")
  with self.assertRaises(ValueError):self.adv(m,"PRODUCTION","b")
  self.assertEqual(self.c.summary(self.adv(m,"PRODUCTION","b","human.release"))["stage"],"PRODUCTION")
 def test_cannot_skip(self):
  with self.assertRaises(ValueError):self.adv(self.m,"VERIFIED","1")
 def test_replay(self):
  m=self.adv(self.m,"INTELLIGENCE","1")
  with self.assertRaises(ValueError):self.c.advance(m,to_stage="PLANNED",evidence_sha256=H("1"),updated_at=4)
 def test_block_resume(self):
  b=self.c.block(self.m,reason="infra uncertain",evidence_sha256=H("1"),updated_at=2);self.assertEqual(self.c.summary(b)["status"],"BLOCKED");r=self.c.resume(b,resolution_sha256=H("2"),updated_at=3);self.assertEqual(self.c.summary(r)["status"],"ACTIVE")
 def test_blocked_cannot_advance(self):
  b=self.c.block(self.m,reason="x",evidence_sha256=H("1"),updated_at=2)
  with self.assertRaises(ValueError):self.adv(b,"INTELLIGENCE","2")
 def test_tamper(self):self.assertEqual(self.c.summary(replace(self.m,report=self.m.report+b"x"))["status"],"UNTRUSTED")
 def test_foreign_key(self):self.assertIsNone(MissionController(b"x"*32,policy_sha256=H("1")).inspect(self.m))
 def test_incident_recovery_path(self):
  m=self.adv(self.to_gate(),"STAGING","8","human.ops");m=self.adv(m,"STAGING_HEALTHY","9");m=self.adv(m,"WAITING_PRODUCTION_AUTH","a");m=self.adv(m,"PRODUCTION","b","human.release");m=self.adv(m,"OBSERVING","c");m=self.adv(m,"INCIDENT","d");m=self.adv(m,"RECOVERED","e");m=self.adv(m,"OBSERVING","f");self.assertEqual(self.c.summary(m)["stage"],"OBSERVING")
 def test_complete(self):
  m=self.adv(self.to_gate(),"STAGING","8","human.ops");m=self.adv(m,"STAGING_HEALTHY","9");m=self.adv(m,"WAITING_PRODUCTION_AUTH","a");m=self.adv(m,"PRODUCTION","b","human.release");m=self.adv(m,"OBSERVING","c");m=self.adv(m,"COMPLETE","d");self.assertEqual(self.c.summary(m)["stage"],"COMPLETE")
 def test_complete_no_more(self):
  m=self.adv(self.to_gate(),"STAGING","8","human.ops");m=self.adv(m,"STAGING_HEALTHY","9");m=self.adv(m,"WAITING_PRODUCTION_AUTH","a");m=self.adv(m,"PRODUCTION","b","human.release");m=self.adv(m,"OBSERVING","c");m=self.adv(m,"COMPLETE","d")
  with self.assertRaises(ValueError):self.adv(m,"INCIDENT","e")
 def test_wait_summary(self):self.assertTrue(self.c.summary(self.to_gate())["requires_human"])
 def test_evidence_count(self):self.assertEqual(self.c.summary(self.to_gate())["evidence_count"],7)
 def test_release_false(self):self.assertFalse(self.m.release_authorized);self.assertFalse(self.c.summary(self.m)["release_authorized"])
 def test_bad_evidence(self):
  with self.assertRaises(ValueError):self.c.advance(self.m,to_stage="INTELLIGENCE",evidence_sha256="bad",updated_at=2)
 def test_time_regression(self):
  with self.assertRaises(ValueError):self.c.advance(self.m,to_stage="INTELLIGENCE",evidence_sha256=H("1"),updated_at=0)
if __name__=="__main__":unittest.main()
