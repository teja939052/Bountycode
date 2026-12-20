"""Authenticated production observation and incident recovery (Batch 039)."""
from dataclasses import dataclass
import hashlib,hmac,json,re
from bountyops_authority import canonical
HEX=re.compile(r"^[0-9a-f]{64}$"); ID=re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:@/-]{2,159}$")
@dataclass(frozen=True)
class Evidence: report:bytes; mac:str; sha256:str; release_authorized:bool=False
class ProductionIncidentController:
 def __init__(self,key,*,policy_sha256,error_rate_limit=5,latency_ms_limit=1500):
  if type(key) is not bytes or len(key)<32 or not HEX.fullmatch(policy_sha256): raise ValueError("Invalid authority")
  if type(error_rate_limit) is not int or type(latency_ms_limit) is not int or error_rate_limit<0 or latency_ms_limit<=0: raise ValueError("Invalid thresholds")
  self._key=key; self.policy_sha256=policy_sha256; self.error_limit=error_rate_limit; self.latency_limit=latency_ms_limit
 def _mac(self,b):return hmac.new(self._key,b,hashlib.sha256).hexdigest()
 def _issue(self,p):
  p={**p,"policy_sha256":self.policy_sha256,"release_authorized":False}; b=canonical(p); return Evidence(b,self._mac(b),hashlib.sha256(b).hexdigest(),False)
 def inspect(self,e):
  try:
   if type(e) is not Evidence or e.release_authorized or hashlib.sha256(e.report).hexdigest()!=e.sha256 or not hmac.compare_digest(self._mac(e.report),e.mac):return None
   p=json.loads(e.report.decode("ascii")); return p if p.get("policy_sha256")==self.policy_sha256 and p.get("release_authorized") is False else None
  except (TypeError,UnicodeError,json.JSONDecodeError):return None
 def observe(self,*,deployment_id,artifact_sha256,error_rate_pct,p95_latency_ms,health_ok,behavior_ok,observed_at):
  if not ID.fullmatch(deployment_id) or not HEX.fullmatch(artifact_sha256) or type(error_rate_pct) is not int or not 0<=error_rate_pct<=100 or type(p95_latency_ms) is not int or p95_latency_ms<0 or type(health_ok) is not bool or type(behavior_ok) is not bool or type(observed_at) is not int: raise ValueError("Invalid observation")
  anomalous=error_rate_pct>self.error_limit or p95_latency_ms>self.latency_limit or not health_ok or not behavior_ok
  return self._issue({"kind":"observation","deployment_id":deployment_id,"artifact_sha256":artifact_sha256,"error_rate_pct":error_rate_pct,"p95_latency_ms":p95_latency_ms,"health_ok":health_ok,"behavior_ok":behavior_ok,"anomalous":anomalous,"observed_at":observed_at})
 def declare(self,observation,*,rollback_artifact_sha256,declared_at):
  p=self.inspect(observation)
  if not p or p.get("kind")!="observation" or not p["anomalous"]: raise ValueError("Authenticated anomaly required")
  if not HEX.fullmatch(rollback_artifact_sha256) or rollback_artifact_sha256==p["artifact_sha256"] or type(declared_at) is not int: raise ValueError("Invalid incident")
  causes=[]
  if p["error_rate_pct"]>self.error_limit: causes.append("ERROR_RATE")
  if p["p95_latency_ms"]>self.latency_limit: causes.append("LATENCY")
  if not p["health_ok"]: causes.append("HEALTH")
  if not p["behavior_ok"]: causes.append("BEHAVIOR")
  return self._issue({"kind":"incident","observation_sha256":observation.sha256,"deployment_id":p["deployment_id"],"artifact_sha256":p["artifact_sha256"],"rollback_artifact_sha256":rollback_artifact_sha256,"signals":causes,"status":"OPEN","declared_at":declared_at})
 def recommend(self,incident,*,recommended_at):
  p=self.inspect(incident)
  if not p or p.get("kind")!="incident" or p["status"]!="OPEN" or type(recommended_at) is not int: raise ValueError("Open incident required")
  # Safety-first deterministic recommendation; it is evidence, never execution authority.
  return self._issue({"kind":"mitigation","incident_sha256":incident.sha256,"action":"ROLLBACK","target_artifact_sha256":p["rollback_artifact_sha256"],"executable":False,"recommended_at":recommended_at})
 def verify_recovery(self,incident,recovery_observation,*,expected_artifact_sha256,verified_at):
  i=self.inspect(incident); o=self.inspect(recovery_observation)
  if not i or i.get("kind")!="incident" or not o or o.get("kind")!="observation" or type(verified_at) is not int: raise ValueError("Trusted evidence required")
  reasons=[]
  if expected_artifact_sha256!=i["rollback_artifact_sha256"]: reasons.append("Unexpected recovery artifact")
  if o["artifact_sha256"]!=expected_artifact_sha256: reasons.append("Observed artifact mismatch")
  if o["deployment_id"]!=i["deployment_id"]: reasons.append("Deployment identity mismatch")
  if o["anomalous"] or not o["health_ok"] or not o["behavior_ok"]: reasons.append("Recovery not healthy")
  status="RECOVERED" if not reasons else "BLOCKED"
  return self._issue({"kind":"recovery","incident_sha256":incident.sha256,"recovery_observation_sha256":recovery_observation.sha256,"artifact_sha256":expected_artifact_sha256,"status":status,"reasons":reasons,"verified_at":verified_at})
