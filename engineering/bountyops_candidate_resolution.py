"""Trusted competing-candidate resolution (Batch 034).

Candidates are compared only after independent 031 verification/review against
one pinned baseline, suite and policy. Candidate/implementer data cannot choose
the scoring policy or winner. A resolution never grants release authority.
"""
from dataclasses import dataclass
import hashlib,hmac,json,re
from bountyops_authority import canonical
from bountyops_multi_agent_authority import AgentHandoff,MultiAgentAuthority

SCHEMA=1; VERSION="candidate-resolution-v1"; HEX=re.compile(r"^[0-9a-f]{64}$")
@dataclass(frozen=True)
class CandidateScore:
 report:bytes; mac:str; sha256:str; release_authorized:bool=False
@dataclass(frozen=True)
class Resolution:
 status:str; winner_sha256:str|None; ranked:tuple; reasons:tuple; evidence_sha256:tuple; release_authorized:bool=False

class TrustedCandidateResolver:
 def __init__(self,key,*,policy_sha256,authority:MultiAgentAuthority):
  if type(key) is not bytes or len(key)<32: raise ValueError("Resolver key too short")
  if not HEX.fullmatch(policy_sha256): raise ValueError("Invalid policy")
  self._key=key; self.policy_sha256=policy_sha256; self.authority=authority
 def _mac(self,b): return hmac.new(self._key,b,hashlib.sha256).hexdigest()
 def score(self,*,implementation:AgentHandoff,verification:AgentHandoff,review:AgentHandoff,
           baseline_sha256,suite_sha256,correctness,risk,cost,complexity):
  ps=[self.authority.inspect(x) for x in (implementation,verification,review)]
  if any(x is None for x in ps): raise ValueError("Untrusted handoff")
  i,v,r=ps
  if (i["action"],v["action"],r["action"])!=("IMPLEMENT","VERIFY","REVIEW"): raise ValueError("Invalid evidence sequence")
  if len({x["workflow_id"] for x in ps})!=1 or len({x["subject_sha256"] for x in ps})!=1: raise ValueError("Workflow/subject mismatch")
  if v["predecessor_sha256"]!=implementation.sha256 or r["predecessor_sha256"]!=verification.sha256: raise ValueError("Broken evidence chain")
  if i["actor_id"] in (v["actor_id"],r["actor_id"]) or v["actor_id"]==r["actor_id"]: raise ValueError("Separation of duties violated")
  if i["status"]!="CANDIDATE" or v["status"]!="PASS" or r["status"]!="APPROVE": raise ValueError("Candidate not independently accepted")
  if len({i["artifact_sha256"],v["artifact_sha256"],r["artifact_sha256"]})!=1: raise ValueError("Artifact mismatch")
  for x in (baseline_sha256,suite_sha256):
   if type(x) is not str or not HEX.fullmatch(x): raise ValueError("Invalid digest")
  vals=(correctness,risk,cost,complexity)
  if any(type(x) is not int for x in vals) or not 0<=correctness<=100 or any(x<0 or x>100 for x in vals[1:]): raise ValueError("Invalid score")
  p={"schema":SCHEMA,"version":VERSION,"policy_sha256":self.policy_sha256,
     "workflow_id":i["workflow_id"],"subject_sha256":i["subject_sha256"],
     "candidate_sha256":i["artifact_sha256"],"implementer_id":i["actor_id"],
     "verification_sha256":verification.sha256,"review_sha256":review.sha256,
     "baseline_sha256":baseline_sha256,"suite_sha256":suite_sha256,
     "correctness":correctness,"risk":risk,"cost":cost,"complexity":complexity,
     "release_authorized":False}
  b=canonical(p); return CandidateScore(b,self._mac(b),hashlib.sha256(b).hexdigest(),False)
 def inspect(self,s):
  try:
   if type(s) is not CandidateScore or s.release_authorized or hashlib.sha256(s.report).hexdigest()!=s.sha256 or not hmac.compare_digest(self._mac(s.report),s.mac): return None
   p=json.loads(s.report.decode("ascii"))
   if p.get("schema")!=SCHEMA or p.get("version")!=VERSION or p.get("policy_sha256")!=self.policy_sha256 or p.get("release_authorized") is not False:return None
   return p
  except (TypeError,UnicodeError,json.JSONDecodeError): return None
 def resolve(self,scores):
  scores=tuple(scores)
  if len(scores)<2:return Resolution("BLOCKED",None,(),("At least two trusted candidates required",),(),False)
  ps=tuple(self.inspect(x) for x in scores)
  if any(x is None for x in ps):return Resolution("BLOCKED",None,(),("Untrusted candidate score",),tuple(x.sha256 for x in scores if type(x) is CandidateScore),False)
  keys=("workflow_id","subject_sha256","baseline_sha256","suite_sha256","policy_sha256")
  if any(len({p[k] for p in ps})!=1 for k in keys):return Resolution("BLOCKED",None,(),("Candidates were not evaluated against the same trusted baseline/suite/policy",),tuple(x.sha256 for x in scores),False)
  if len({p["candidate_sha256"] for p in ps})!=len(ps):return Resolution("BLOCKED",None,(),("Duplicate candidate",),tuple(x.sha256 for x in scores),False)
  # Correctness dominates. Lower risk, cost, complexity then digest are deterministic tie breakers.
  ranked=tuple(p["candidate_sha256"] for p in sorted(ps,key=lambda p:(-p["correctness"],p["risk"],p["cost"],p["complexity"],p["candidate_sha256"])))
  return Resolution("SELECTED",ranked[0],ranked,(),tuple(x.sha256 for x in scores),False)
