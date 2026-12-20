"""Explicit, staging-only release authorization boundary (Batch 036).

Consumes an authenticated Batch-035 promotion receipt and deployment plan.
Only an explicitly identified human approver may mint a short-lived, operation-
bound authorization. 036 deliberately refuses production authorization.
"""
from dataclasses import dataclass
import hashlib,hmac,json,re
from bountyops_authority import canonical
from bountyops_artifact_promotion import DeploymentPlan,PromotionReceipt,TrustedArtifactPromoter

SCHEMA=1; VERSION="release-authorization-v1"; HEX=re.compile(r"^[0-9a-f]{64}$"); ID=re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:@-]{2,127}$")
OPERATIONS=("deploy_staging",)
@dataclass(frozen=True)
class AuthorizationReceipt:
 report:bytes; mac:str; sha256:str; release_authorized:bool=False
@dataclass(frozen=True)
class AuthorizedOperation:
 report:bytes; mac:str; sha256:str; executable:bool=True; release_authorized:bool=False

class ExplicitReleaseAuthority:
 def __init__(self,key,*,policy_sha256,promoter:TrustedArtifactPromoter,max_ttl=900):
  if type(key) is not bytes or len(key)<32: raise ValueError("Authorization key too short")
  if type(policy_sha256) is not str or not HEX.fullmatch(policy_sha256): raise ValueError("Invalid policy")
  if not isinstance(promoter,TrustedArtifactPromoter) or promoter.policy_sha256!=policy_sha256: raise ValueError("Promoter policy mismatch")
  if type(max_ttl) is not int or not 1<=max_ttl<=3600: raise ValueError("Invalid max TTL")
  self._key=key; self.policy_sha256=policy_sha256; self.promoter=promoter; self.max_ttl=max_ttl; self._consumed=set()
 def _mac(self,b): return hmac.new(self._key,b,hashlib.sha256).hexdigest()
 def authorize(self,*,receipt:PromotionReceipt,plan:DeploymentPlan,approver_id,operation,approved_at,expires_at,explicit_approval):
  rp=self.promoter.inspect_receipt(receipt); pp=self.promoter.inspect_plan(plan)
  if rp is None or pp is None: raise ValueError("Untrusted promotion evidence")
  if pp.get("promotion_receipt_sha256")!=receipt.sha256 or pp.get("artifact_sha256")!=rp.get("artifact_sha256"): raise ValueError("Plan/receipt mismatch")
  if pp.get("environment")!="staging": raise ValueError("Batch 036 cannot authorize production")
  if operation not in OPERATIONS: raise ValueError("Operation not authorizable")
  if explicit_approval is not True: raise ValueError("Explicit human approval required")
  if type(approver_id) is not str or not ID.fullmatch(approver_id) or not approver_id.startswith("human:"): raise ValueError("Human approver identity required")
  if type(approved_at) is not int or type(expires_at) is not int or approved_at<0 or expires_at<=approved_at or expires_at-approved_at>self.max_ttl: raise ValueError("Invalid authorization lifetime")
  p={"schema":SCHEMA,"version":VERSION,"policy_sha256":self.policy_sha256,"approver_id":approver_id,
     "promotion_receipt_sha256":receipt.sha256,"deployment_plan_sha256":plan.sha256,"workflow_id":rp["workflow_id"],
     "artifact_sha256":rp["artifact_sha256"],"environment":"staging","operation":operation,
     "approved_at":approved_at,"expires_at":expires_at,"explicit_approval":True,"release_authorized":False}
  b=canonical(p); return AuthorizationReceipt(b,self._mac(b),hashlib.sha256(b).hexdigest(),False)
 def inspect(self,a,*,now):
  try:
   if type(a) is not AuthorizationReceipt or a.release_authorized or hashlib.sha256(a.report).hexdigest()!=a.sha256 or not hmac.compare_digest(self._mac(a.report),a.mac): return None
   p=json.loads(a.report.decode("ascii"))
   if p.get("schema")!=SCHEMA or p.get("version")!=VERSION or p.get("policy_sha256")!=self.policy_sha256 or p.get("release_authorized") is not False or p.get("explicit_approval") is not True:return None
   if p.get("environment")!="staging" or p.get("operation") not in OPERATIONS or type(now) is not int or now<p["approved_at"] or now>p["expires_at"]:return None
   return p
  except (TypeError,KeyError,UnicodeError,json.JSONDecodeError): return None
 def consume(self,a,*,receipt,plan,operation,now):
  p=self.inspect(a,now=now); rp=self.promoter.inspect_receipt(receipt); pp=self.promoter.inspect_plan(plan)
  if p is None or rp is None or pp is None: raise ValueError("Authorization unavailable")
  if a.sha256 in self._consumed: raise ValueError("Authorization already consumed")
  if operation!=p["operation"] or receipt.sha256!=p["promotion_receipt_sha256"] or plan.sha256!=p["deployment_plan_sha256"]: raise ValueError("Authorization binding mismatch")
  if rp["artifact_sha256"]!=p["artifact_sha256"] or pp["environment"]!="staging": raise ValueError("Artifact/environment mismatch")
  q={"schema":SCHEMA,"version":VERSION,"policy_sha256":self.policy_sha256,"authorization_sha256":a.sha256,
     "deployment_plan_sha256":plan.sha256,"promotion_receipt_sha256":receipt.sha256,"artifact_sha256":p["artifact_sha256"],
     "environment":"staging","operation":operation,"consumed_at":now,"executable":True,"release_authorized":False}
  b=canonical(q); self._consumed.add(a.sha256); return AuthorizedOperation(b,self._mac(b),hashlib.sha256(b).hexdigest(),True,False)
 def inspect_operation(self,o):
  try:
   if type(o) is not AuthorizedOperation or not o.executable or o.release_authorized or hashlib.sha256(o.report).hexdigest()!=o.sha256 or not hmac.compare_digest(self._mac(o.report),o.mac):return None
   p=json.loads(o.report.decode("ascii")); return p if p.get("environment")=="staging" and p.get("executable") is True and p.get("release_authorized") is False else None
  except (TypeError,UnicodeError,json.JSONDecodeError): return None
