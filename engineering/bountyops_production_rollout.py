"""Production-specific authorization, progressive rollout and rollback (Batch 038)."""
from dataclasses import dataclass
import hashlib,hmac,json,re
from bountyops_authority import canonical
HEX=re.compile(r"^[0-9a-f]{64}$"); ID=re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:@/-]{2,159}$")
@dataclass(frozen=True)
class Evidence: report:bytes; mac:str; sha256:str; release_authorized:bool=False
@dataclass(frozen=True)
class RolloutState:
 status:str; percent:int; artifact_sha256:str; rollback_artifact_sha256:str; authorization_sha256:str; step:int; release_authorized:bool=False
class ProductionRolloutAuthority:
 def __init__(self,key,*,policy_sha256):
  if type(key) is not bytes or len(key)<32 or not HEX.fullmatch(policy_sha256): raise ValueError("Invalid authority")
  self._key=key; self.policy_sha256=policy_sha256; self._used=set()
 def _mac(self,b): return hmac.new(self._key,b,hashlib.sha256).hexdigest()
 def _issue(self,p):
  p={**p,"policy_sha256":self.policy_sha256,"release_authorized":False}; b=canonical(p); return Evidence(b,self._mac(b),hashlib.sha256(b).hexdigest(),False)
 def inspect(self,e):
  try:
   if type(e) is not Evidence or e.release_authorized or hashlib.sha256(e.report).hexdigest()!=e.sha256 or not hmac.compare_digest(self._mac(e.report),e.mac): return None
   p=json.loads(e.report.decode("ascii")); return p if p.get("policy_sha256")==self.policy_sha256 and p.get("release_authorized") is False else None
  except (TypeError,UnicodeError,json.JSONDecodeError): return None
 def attest_staging(self,*,artifact_sha256,staging_verification_sha256,staging_deployment_id,status,verified_at):
  if not HEX.fullmatch(artifact_sha256) or not HEX.fullmatch(staging_verification_sha256) or not ID.fullmatch(staging_deployment_id) or status not in ("HEALTHY","BLOCKED") or type(verified_at) is not int: raise ValueError("Invalid staging evidence")
  return self._issue({"kind":"staging","artifact_sha256":artifact_sha256,"staging_verification_sha256":staging_verification_sha256,"staging_deployment_id":staging_deployment_id,"status":status,"verified_at":verified_at})
 def authorize_production(self,*,staging,human_id,artifact_sha256,rollout,rollback_artifact_sha256,authorized_at,expires_at):
  s=self.inspect(staging)
  if not s or s.get("kind")!="staging" or s["status"]!="HEALTHY" or s["artifact_sha256"]!=artifact_sha256: raise ValueError("Healthy staging evidence required")
  if type(human_id) is not str or not ID.fullmatch(human_id) or human_id.lower().startswith(("agent","bot","implementer","verifier","reviewer")): raise ValueError("Human authorization required")
  if not HEX.fullmatch(rollback_artifact_sha256) or rollback_artifact_sha256==artifact_sha256: raise ValueError("Rollback artifact required")
  if type(rollout) not in (tuple,list) or not rollout or any(type(x) is not int or x<=0 or x>100 for x in rollout) or list(rollout)!=sorted(set(rollout)) or rollout[-1]!=100: raise ValueError("Invalid rollout")
  if type(authorized_at) is not int or type(expires_at) is not int or not authorized_at<expires_at: raise ValueError("Invalid authorization window")
  return self._issue({"kind":"production_authorization","staging_sha256":staging.sha256,"human_id":human_id,"artifact_sha256":artifact_sha256,"rollout":list(rollout),"rollback_artifact_sha256":rollback_artifact_sha256,"authorized_at":authorized_at,"expires_at":expires_at})
 def start(self,a,*,now):
  p=self.inspect(a)
  if not p or p.get("kind")!="production_authorization" or a.sha256 in self._used or not p["authorized_at"]<=now<=p["expires_at"]: raise ValueError("Authorization unavailable")
  self._used.add(a.sha256); return RolloutState("READY",p["rollout"][0],p["artifact_sha256"],p["rollback_artifact_sha256"],a.sha256,0,False)
 def observe(self,state,*,healthy,behavior_ok,observed_at):
  if type(state) is not RolloutState or state.status!="READY" or type(healthy) is not bool or type(behavior_ok) is not bool or type(observed_at) is not int: raise ValueError("Invalid observation")
  p=None
  # recover authorization from caller-owned evidence is intentionally impossible; rollout is embedded via registry-free fixed next percentages
  # state step is advanced only through a policy lookup stored at authorization start below.
  a=self._rollouts.get(state.authorization_sha256) if hasattr(self,"_rollouts") else None
  if not a: raise ValueError("Missing rollout policy")
  if not healthy or not behavior_ok:return RolloutState("ROLLBACK_REQUIRED",state.percent,state.artifact_sha256,state.rollback_artifact_sha256,state.authorization_sha256,state.step,False)
  n=state.step+1
  if n>=len(a): return RolloutState("COMPLETE",100,state.artifact_sha256,state.rollback_artifact_sha256,state.authorization_sha256,n,False)
  return RolloutState("READY",a[n],state.artifact_sha256,state.rollback_artifact_sha256,state.authorization_sha256,n,False)
 def rollback(self,state,*,executed_artifact_sha256,rolled_back_at):
  if type(state) is not RolloutState or state.status!="ROLLBACK_REQUIRED" or executed_artifact_sha256!=state.rollback_artifact_sha256 or type(rolled_back_at) is not int: raise ValueError("Invalid rollback")
  return RolloutState("ROLLED_BACK",0,state.artifact_sha256,state.rollback_artifact_sha256,state.authorization_sha256,state.step,False)
 def start(self,a,*,now):
  p=self.inspect(a)
  if not p or p.get("kind")!="production_authorization" or a.sha256 in self._used or not p["authorized_at"]<=now<=p["expires_at"]: raise ValueError("Authorization unavailable")
  self._used.add(a.sha256)
  if not hasattr(self,"_rollouts"): self._rollouts={}
  self._rollouts[a.sha256]=tuple(p["rollout"])
  return RolloutState("READY",p["rollout"][0],p["artifact_sha256"],p["rollback_artifact_sha256"],a.sha256,0,False)
