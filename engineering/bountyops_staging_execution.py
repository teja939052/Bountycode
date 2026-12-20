"""Bounded staging execution and post-deploy verification (Batch 037)."""
from dataclasses import dataclass
import hashlib,hmac,json,re
from bountyops_authority import canonical
from bountyops_release_authorization import AuthorizedOperation,ExplicitReleaseAuthority

SCHEMA=1; VERSION="staging-execution-v1"; HEX=re.compile(r"^[0-9a-f]{64}$"); ID=re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:@/-]{2,159}$")
@dataclass(frozen=True)
class DeploymentReceipt:
 report:bytes; mac:str; sha256:str; release_authorized:bool=False
@dataclass(frozen=True)
class StagingVerification:
 report:bytes; mac:str; sha256:str; release_authorized:bool=False

class TrustedStagingExecutor:
 def __init__(self,key,*,policy_sha256,authority:ExplicitReleaseAuthority,provider_id):
  if type(key) is not bytes or len(key)<32: raise ValueError("Execution key too short")
  if not HEX.fullmatch(policy_sha256) or authority.policy_sha256!=policy_sha256: raise ValueError("Policy mismatch")
  if type(provider_id) is not str or not ID.fullmatch(provider_id): raise ValueError("Invalid provider")
  self._key=key; self.policy_sha256=policy_sha256; self.authority=authority; self.provider_id=provider_id; self._executed=set()
 def _mac(self,b): return hmac.new(self._key,b,hashlib.sha256).hexdigest()
 def execute(self,operation:AuthorizedOperation,*,provider_deployment_id,observed_artifact_sha256,status,executed_at):
  p=self.authority.inspect_operation(operation)
  if p is None or operation.sha256 in self._executed: raise ValueError("Operation unavailable")
  if p.get("environment")!="staging" or p.get("operation")!="deploy_staging": raise ValueError("Not a staging deployment")
  if type(executed_at) is not int or executed_at<0: raise ValueError("Invalid time")
  if status not in ("SUCCEEDED","FAILED","UNKNOWN"): raise ValueError("Invalid provider status")
  if status=="SUCCEEDED":
   if type(provider_deployment_id) is not str or not ID.fullmatch(provider_deployment_id): raise ValueError("Deployment identity required")
   if observed_artifact_sha256!=p["artifact_sha256"]: raise ValueError("Deployed artifact mismatch")
  else:
   provider_deployment_id=provider_deployment_id if type(provider_deployment_id) is str else None
   observed_artifact_sha256=observed_artifact_sha256 if type(observed_artifact_sha256) is str else None
  q={"schema":SCHEMA,"version":VERSION,"policy_sha256":self.policy_sha256,
     "authorized_operation_sha256":operation.sha256,"authorization_sha256":p["authorization_sha256"],
     "deployment_plan_sha256":p["deployment_plan_sha256"],"promotion_receipt_sha256":p["promotion_receipt_sha256"],
     "artifact_sha256":p["artifact_sha256"],"provider_id":self.provider_id,
     "provider_deployment_id":provider_deployment_id,"observed_artifact_sha256":observed_artifact_sha256,
     "environment":"staging","status":status,"executed_at":executed_at,"release_authorized":False}
  b=canonical(q); self._executed.add(operation.sha256); return DeploymentReceipt(b,self._mac(b),hashlib.sha256(b).hexdigest(),False)
 def inspect(self,r):
  try:
   if type(r) is not DeploymentReceipt or r.release_authorized or hashlib.sha256(r.report).hexdigest()!=r.sha256 or not hmac.compare_digest(self._mac(r.report),r.mac): return None
   p=json.loads(r.report.decode("ascii"))
   if p.get("schema")!=SCHEMA or p.get("version")!=VERSION or p.get("policy_sha256")!=self.policy_sha256 or p.get("provider_id")!=self.provider_id or p.get("environment")!="staging" or p.get("release_authorized") is not False:return None
   return p
  except (TypeError,UnicodeError,json.JSONDecodeError): return None

class IndependentStagingVerifier:
 def __init__(self,key,*,policy_sha256,executor:TrustedStagingExecutor,verifier_id):
  if type(key) is not bytes or len(key)<32: raise ValueError("Verification key too short")
  if not HEX.fullmatch(policy_sha256) or executor.policy_sha256!=policy_sha256: raise ValueError("Policy mismatch")
  if type(verifier_id) is not str or not ID.fullmatch(verifier_id): raise ValueError("Invalid verifier")
  self._key=key; self.policy_sha256=policy_sha256; self.executor=executor; self.verifier_id=verifier_id
 def _mac(self,b): return hmac.new(self._key,b,hashlib.sha256).hexdigest()
 def verify(self,receipt:DeploymentReceipt,*,observed_deployment_id,observed_artifact_sha256,health_ok,behavior_ok,verified_at):
  p=self.executor.inspect(receipt)
  if p is None: raise ValueError("Untrusted deployment receipt")
  if type(verified_at) is not int or verified_at<0 or type(health_ok) is not bool or type(behavior_ok) is not bool: raise ValueError("Invalid verification")
  reasons=[]
  if p["status"]!="SUCCEEDED": reasons.append("Provider deployment not proven successful")
  if observed_deployment_id!=p["provider_deployment_id"]: reasons.append("Deployment identity mismatch")
  if observed_artifact_sha256!=p["artifact_sha256"] or p["observed_artifact_sha256"]!=p["artifact_sha256"]: reasons.append("Artifact identity mismatch")
  if not health_ok: reasons.append("Health verification failed")
  if not behavior_ok: reasons.append("Behavioral verification failed")
  status="HEALTHY" if not reasons else "BLOCKED"
  q={"schema":SCHEMA,"version":VERSION,"policy_sha256":self.policy_sha256,"deployment_receipt_sha256":receipt.sha256,
     "artifact_sha256":p["artifact_sha256"],"provider_deployment_id":p["provider_deployment_id"],"verifier_id":self.verifier_id,
     "health_ok":health_ok,"behavior_ok":behavior_ok,"status":status,"reasons":tuple(reasons),"verified_at":verified_at,
     "environment":"staging","release_authorized":False}
  b=canonical(q); return StagingVerification(b,self._mac(b),hashlib.sha256(b).hexdigest(),False)
 def inspect(self,v):
  try:
   if type(v) is not StagingVerification or v.release_authorized or hashlib.sha256(v.report).hexdigest()!=v.sha256 or not hmac.compare_digest(self._mac(v.report),v.mac): return None
   p=json.loads(v.report.decode("ascii")); return p if p.get("policy_sha256")==self.policy_sha256 and p.get("environment")=="staging" and p.get("release_authorized") is False else None
  except (TypeError,UnicodeError,json.JSONDecodeError): return None
