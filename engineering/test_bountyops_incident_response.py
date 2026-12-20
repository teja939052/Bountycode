import unittest
from dataclasses import replace
from bountyops_incident_response import *
H=lambda c:c*64
class T(unittest.TestCase):
 def setUp(self): self.c=ProductionIncidentController(b"k"*32,policy_sha256=H("1"),error_rate_limit=5,latency_ms_limit=1000)
 def obs(self,**kw):
  d=dict(deployment_id="prod.1",artifact_sha256=H("a"),error_rate_pct=1,p95_latency_ms=100,health_ok=True,behavior_ok=True,observed_at=10);d.update(kw);return self.c.observe(**d)
 def incident(self,**kw): return self.c.declare(self.obs(**kw),rollback_artifact_sha256=H("9"),declared_at=20)
 def test_normal_not_incident(self):
  with self.assertRaises(ValueError): self.c.declare(self.obs(),rollback_artifact_sha256=H("9"),declared_at=20)
 def test_error_anomaly(self): self.assertTrue(self.c.inspect(self.obs(error_rate_pct=6))["anomalous"])
 def test_latency_anomaly(self): self.assertTrue(self.c.inspect(self.obs(p95_latency_ms=1001))["anomalous"])
 def test_health_anomaly(self): self.assertTrue(self.c.inspect(self.obs(health_ok=False))["anomalous"])
 def test_behavior_anomaly(self): self.assertTrue(self.c.inspect(self.obs(behavior_ok=False))["anomalous"])
 def test_signals_ranked_deterministic(self):
  i=self.incident(error_rate_pct=9,p95_latency_ms=2000,health_ok=False,behavior_ok=False); self.assertEqual(self.c.inspect(i)["signals"],["ERROR_RATE","LATENCY","HEALTH","BEHAVIOR"])
 def test_recommend_rollback(self):
  r=self.c.recommend(self.incident(error_rate_pct=9),recommended_at=21); p=self.c.inspect(r); self.assertEqual(p["action"],"ROLLBACK"); self.assertFalse(p["executable"])
 def test_recommendation_no_release(self): self.assertFalse(self.c.recommend(self.incident(error_rate_pct=9),recommended_at=21).release_authorized)
 def test_recovery(self):
  i=self.incident(error_rate_pct=9); o=self.obs(artifact_sha256=H("9"),observed_at=30); self.assertEqual(self.c.inspect(self.c.verify_recovery(i,o,expected_artifact_sha256=H("9"),verified_at=31))["status"],"RECOVERED")
 def test_bad_recovery_health(self):
  i=self.incident(error_rate_pct=9); o=self.obs(artifact_sha256=H("9"),health_ok=False,observed_at=30); self.assertEqual(self.c.inspect(self.c.verify_recovery(i,o,expected_artifact_sha256=H("9"),verified_at=31))["status"],"BLOCKED")
 def test_wrong_recovery_artifact(self):
  i=self.incident(error_rate_pct=9); o=self.obs(artifact_sha256=H("8"),observed_at=30); self.assertEqual(self.c.inspect(self.c.verify_recovery(i,o,expected_artifact_sha256=H("9"),verified_at=31))["status"],"BLOCKED")
 def test_wrong_expected_artifact(self):
  i=self.incident(error_rate_pct=9); o=self.obs(artifact_sha256=H("8"),observed_at=30); self.assertEqual(self.c.inspect(self.c.verify_recovery(i,o,expected_artifact_sha256=H("8"),verified_at=31))["status"],"BLOCKED")
 def test_deployment_swap(self):
  i=self.incident(error_rate_pct=9); o=self.obs(deployment_id="prod.2",artifact_sha256=H("9"),observed_at=30); self.assertEqual(self.c.inspect(self.c.verify_recovery(i,o,expected_artifact_sha256=H("9"),verified_at=31))["status"],"BLOCKED")
 def test_tampered_incident(self):
  i=self.incident(error_rate_pct=9)
  with self.assertRaises(ValueError): self.c.recommend(replace(i,report=i.report+b"x"),recommended_at=21)
 def test_foreign_key(self): self.assertIsNone(ProductionIncidentController(b"x"*32,policy_sha256=H("1")).inspect(self.obs(error_rate_pct=9)))
 def test_bad_rollback_same_artifact(self):
  with self.assertRaises(ValueError): self.c.declare(self.obs(error_rate_pct=9),rollback_artifact_sha256=H("a"),declared_at=20)
 def test_invalid_metrics(self):
  with self.assertRaises(ValueError): self.obs(error_rate_pct=101)
 def test_threshold_boundary_not_anomaly(self): self.assertFalse(self.c.inspect(self.obs(error_rate_pct=5,p95_latency_ms=1000))["anomalous"])
 def test_recovery_no_release(self):
  i=self.incident(error_rate_pct=9); o=self.obs(artifact_sha256=H("9"),observed_at=30); self.assertFalse(self.c.verify_recovery(i,o,expected_artifact_sha256=H("9"),verified_at=31).release_authorized)
 def test_evidence_bound_to_policy(self): self.assertEqual(self.c.inspect(self.obs())["policy_sha256"],H("1"))
if __name__=="__main__":unittest.main()
