"""Receipt-bound artifact promotion and deployment planning (Batch 035).

Promotion consumes a trusted 034 selection plus the exact selected score and
artifact digest. It emits authenticated promotion evidence and a deterministic,
non-executable deployment plan. Neither object grants release authority.
"""
from dataclasses import dataclass
import hashlib,hmac,json,re
from bountyops_authority import canonical
from bountyops_candidate_resolution import CandidateScore,Resolution,TrustedCandidateResolver

SCHEMA=1; VERSION="artifact-promotion-v1"; HEX=re.compile(r"^[0-9a-f]{64}$")
ENVIRONMENTS=("staging","production")
@dataclass(frozen=True)
class PromotionReceipt:
 report:bytes; mac:str; sha256:str; release_authorized:bool=False
@dataclass(frozen=True)
class DeploymentPlan:
 report:bytes; mac:str; sha256:str; executable:bool=False; release_authorized:bool=False

class TrustedArtifactPromoter:
 def __init__(self,key,*,policy_sha256,resolver:TrustedCandidateResolver):
  if type(key) is not bytes or len(key)<32: raise ValueError("Promotion key too short")
  if type(policy_sha256) is not str or not HEX.fullmatch(policy_sha256): raise ValueError("Invalid policy")
  if not isinstance(resolver,TrustedCandidateResolver) or resolver.policy_sha256!=policy_sha256: raise ValueError("Resolver policy mismatch")
  self._key=key; self.policy_sha256=policy_sha256; self.resolver=resolver
 def _mac(self,b): return hmac.new(self._key,b,hashlib.sha256).hexdigest()
 def promote(self,*,resolution:Resolution,selected_score:CandidateScore,artifact_sha256,artifact_size,created_at):
  if type(resolution) is not Resolution or resolution.status!="SELECTED" or resolution.release_authorized: raise ValueError("Untrusted selection")
  s=self.resolver.inspect(selected_score)
  if s is None or selected_score.sha256 not in resolution.evidence_sha256: raise ValueError("Selected score not bound to resolution")
  if resolution.winner_sha256!=s["candidate_sha256"] or artifact_sha256!=resolution.winner_sha256: raise ValueError("Artifact is not selected winner")
  if type(artifact_sha256) is not str or not HEX.fullmatch(artifact_sha256): raise ValueError("Invalid artifact digest")
  if type(artifact_size) is not int or artifact_size<0 or type(created_at) is not int or created_at<0: raise ValueError("Invalid artifact metadata")
  p={"schema":SCHEMA,"version":VERSION,"policy_sha256":self.policy_sha256,
     "workflow_id":s["workflow_id"],"subject_sha256":s["subject_sha256"],
     "baseline_sha256":s["baseline_sha256"],"suite_sha256":s["suite_sha256"],
     "artifact_sha256":artifact_sha256,"artifact_size":artifact_size,
     "selection_evidence_sha256":tuple(resolution.evidence_sha256),
     "selected_score_sha256":selected_score.sha256,"created_at":created_at,
     "release_authorized":False}
  b=canonical(p); return PromotionReceipt(b,self._mac(b),hashlib.sha256(b).hexdigest(),False)
 def inspect_receipt(self,r):
  try:
   if type(r) is not PromotionReceipt or r.release_authorized or hashlib.sha256(r.report).hexdigest()!=r.sha256 or not hmac.compare_digest(self._mac(r.report),r.mac): return None
   p=json.loads(r.report.decode("ascii"))
   if p.get("schema")!=SCHEMA or p.get("version")!=VERSION or p.get("policy_sha256")!=self.policy_sha256 or p.get("release_authorized") is not False:return None
   return p
  except (TypeError,UnicodeError,json.JSONDecodeError): return None
 def plan(self,receipt,*,environment,artifact_uri,rollback_artifact_sha256=None,created_at):
  p=self.inspect_receipt(receipt)
  if p is None: raise ValueError("Untrusted promotion receipt")
  if environment not in ENVIRONMENTS: raise ValueError("Invalid environment")
  if type(artifact_uri) is not str or not artifact_uri.startswith("artifact://sha256/") or artifact_uri.split("/")[-1]!=p["artifact_sha256"]: raise ValueError("Artifact URI/digest mismatch")
  if rollback_artifact_sha256 is not None and (type(rollback_artifact_sha256) is not str or not HEX.fullmatch(rollback_artifact_sha256)): raise ValueError("Invalid rollback digest")
  if type(created_at) is not int or created_at<0: raise ValueError("Invalid time")
  q={"schema":SCHEMA,"version":VERSION,"policy_sha256":self.policy_sha256,
     "promotion_receipt_sha256":receipt.sha256,"workflow_id":p["workflow_id"],
     "artifact_sha256":p["artifact_sha256"],"environment":environment,
     "artifact_uri":artifact_uri,"rollback_artifact_sha256":rollback_artifact_sha256,
     "steps":("verify_artifact_digest","stage_artifact","run_environment_checks","await_explicit_authorization","deploy","observe","rollback_if_authorized"),
     "created_at":created_at,"executable":False,"release_authorized":False}
  b=canonical(q); return DeploymentPlan(b,self._mac(b),hashlib.sha256(b).hexdigest(),False,False)
 def inspect_plan(self,x):
  try:
   if type(x) is not DeploymentPlan or x.executable or x.release_authorized or hashlib.sha256(x.report).hexdigest()!=x.sha256 or not hmac.compare_digest(self._mac(x.report),x.mac): return None
   p=json.loads(x.report.decode("ascii"))
   if p.get("policy_sha256")!=self.policy_sha256 or p.get("executable") is not False or p.get("release_authorized") is not False:return None
   return p
  except (TypeError,UnicodeError,json.JSONDecodeError): return None
