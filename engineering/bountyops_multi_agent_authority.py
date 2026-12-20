"""Authenticated multi-agent separation of duties (Batch 031).

This is a controller-owned coordination boundary. Agent statements are not
self-authenticating: every handoff is MAC-bound to a workflow, subject, role,
actor, artifact and predecessor. Implementers can never approve their work.
Nothing in this module grants release or production authority.
"""
from dataclasses import dataclass
import hashlib,hmac,json,re
from bountyops_authority import canonical

SCHEMA=1; VERSION="multi-agent-authority-v1"
ROLES=("planner","implementer","verifier","reviewer")
ACTIONS={"planner":{"PLAN"},"implementer":{"IMPLEMENT"},"verifier":{"VERIFY"},"reviewer":{"REVIEW"}}
HEX=re.compile(r"^[0-9a-f]{64}$"); ID=re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.:-]{2,95}$")

@dataclass(frozen=True)
class AgentIdentity:
 actor_id:str; role:str
 def __post_init__(self):
  if type(self.actor_id) is not str or not ID.fullmatch(self.actor_id) or self.role not in ROLES: raise ValueError("Invalid agent identity")

@dataclass(frozen=True)
class AgentHandoff:
 report:bytes; mac:str; sha256:str; release_authorized:bool=False

@dataclass(frozen=True)
class CoordinationDecision:
 status:str; reasons:tuple; evidence_sha256:tuple; release_authorized:bool=False

class MultiAgentAuthority:
 def __init__(self,key,*,policy_sha256):
  if type(key) is not bytes or len(key)<32: raise ValueError("Authority key too short")
  if type(policy_sha256) is not str or not HEX.fullmatch(policy_sha256): raise ValueError("Invalid policy digest")
  self._key=key; self.policy_sha256=policy_sha256
 def _mac(self,b): return hmac.new(self._key,b,hashlib.sha256).hexdigest()
 def issue(self,identity,*,action,workflow_id,subject_sha256,artifact_sha256,status,predecessor_sha256=None,issued_at):
  if type(identity) is not AgentIdentity or action not in ACTIONS[identity.role]: raise ValueError("Role cannot perform action")
  if type(workflow_id) is not str or not ID.fullmatch(workflow_id): raise ValueError("Invalid workflow")
  for x in (subject_sha256,artifact_sha256):
   if type(x) is not str or not HEX.fullmatch(x): raise ValueError("Invalid digest")
  if predecessor_sha256 is not None and (type(predecessor_sha256) is not str or not HEX.fullmatch(predecessor_sha256)): raise ValueError("Invalid predecessor")
  allowed={"PLAN":{"READY","BLOCKED"},"IMPLEMENT":{"CANDIDATE","BLOCKED"},"VERIFY":{"PASS","FAIL","BLOCKED"},"REVIEW":{"APPROVE","REJECT","BLOCKED"}}
  if status not in allowed[action] or type(issued_at) is not int or issued_at<0: raise ValueError("Invalid handoff status")
  p={"schema":SCHEMA,"version":VERSION,"policy_sha256":self.policy_sha256,"workflow_id":workflow_id,"actor_id":identity.actor_id,"role":identity.role,"action":action,"subject_sha256":subject_sha256,"artifact_sha256":artifact_sha256,"status":status,"predecessor_sha256":predecessor_sha256,"issued_at":issued_at,"release_authorized":False}
  b=canonical(p); return AgentHandoff(b,self._mac(b),hashlib.sha256(b).hexdigest(),False)
 def inspect(self,h):
  try:
   if type(h) is not AgentHandoff or h.release_authorized or hashlib.sha256(h.report).hexdigest()!=h.sha256 or not hmac.compare_digest(self._mac(h.report),h.mac): return None
   p=json.loads(h.report.decode("ascii"))
   if p.get("schema")!=SCHEMA or p.get("version")!=VERSION or p.get("policy_sha256")!=self.policy_sha256 or p.get("release_authorized") is not False:return None
   ident=AgentIdentity(p["actor_id"],p["role"])
   if p["action"] not in ACTIONS[ident.role]:return None
   return p
  except (ValueError,TypeError,KeyError,UnicodeError,json.JSONDecodeError): return None
 def decide(self,plan,implementation,verification,review):
  hs=(plan,implementation,verification,review); ps=tuple(self.inspect(x) for x in hs)
  if any(x is None for x in ps): return CoordinationDecision("BLOCKED",("Untrusted handoff",),tuple(x.sha256 for x in hs if type(x) is AgentHandoff),False)
  p,i,v,r=ps; reasons=[]
  if tuple(x["action"] for x in ps)!=("PLAN","IMPLEMENT","VERIFY","REVIEW"): reasons.append("Invalid handoff sequence")
  if len({x["workflow_id"] for x in ps})!=1 or len({x["subject_sha256"] for x in ps})!=1: reasons.append("Workflow or subject mismatch")
  if i["predecessor_sha256"]!=plan.sha256 or v["predecessor_sha256"]!=implementation.sha256 or r["predecessor_sha256"]!=verification.sha256: reasons.append("Broken evidence chain")
  if i["actor_id"] in (v["actor_id"],r["actor_id"]) or v["actor_id"]==r["actor_id"]: reasons.append("Separation of duties violated")
  if p["status"]!="READY" or i["status"]!="CANDIDATE" or v["status"]!="PASS" or r["status"]!="APPROVE": reasons.append("Required independent approvals absent")
  if i["artifact_sha256"]!=v["artifact_sha256"] or i["artifact_sha256"]!=r["artifact_sha256"]: reasons.append("Candidate artifact mismatch")
  return CoordinationDecision("ACCEPTED" if not reasons else "BLOCKED",tuple(reasons),tuple(x.sha256 for x in hs),False)
