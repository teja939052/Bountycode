"""Authenticated end-to-end engineering mission lifecycle (Batch 040).

This controller coordinates evidence boundaries; it never replaces them. Human
approval remains mandatory at release gates and every transition is MAC-bound.
"""
from dataclasses import dataclass
import hashlib,hmac,json,re
from bountyops_authority import canonical
HEX=re.compile(r"^[0-9a-f]{64}$"); ID=re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:@/-]{2,159}$")
STAGES=("REPOSITORY","INTELLIGENCE","PLANNED","IMPLEMENTING","VERIFIED","SELECTED","PROMOTED","WAITING_STAGING_AUTH","STAGING","STAGING_HEALTHY","WAITING_PRODUCTION_AUTH","PRODUCTION","OBSERVING","INCIDENT","RECOVERED","COMPLETE")
HUMAN_GATES={"WAITING_STAGING_AUTH":"STAGING","WAITING_PRODUCTION_AUTH":"PRODUCTION"}
AUTO={("REPOSITORY","INTELLIGENCE"),("INTELLIGENCE","PLANNED"),("PLANNED","IMPLEMENTING"),("IMPLEMENTING","VERIFIED"),("VERIFIED","SELECTED"),("SELECTED","PROMOTED"),("PROMOTED","WAITING_STAGING_AUTH"),("STAGING","STAGING_HEALTHY"),("STAGING_HEALTHY","WAITING_PRODUCTION_AUTH"),("PRODUCTION","OBSERVING"),("OBSERVING","COMPLETE"),("OBSERVING","INCIDENT"),("INCIDENT","RECOVERED"),("RECOVERED","OBSERVING")}
@dataclass(frozen=True)
class MissionEvidence: report:bytes; mac:str; sha256:str; release_authorized:bool=False
class MissionController:
 def __init__(self,key,*,policy_sha256):
  if type(key) is not bytes or len(key)<32 or not HEX.fullmatch(policy_sha256): raise ValueError("Invalid controller")
  self._key=key;self.policy_sha256=policy_sha256
 def _mac(self,b):return hmac.new(self._key,b,hashlib.sha256).hexdigest()
 def _issue(self,p):
  p={**p,"policy_sha256":self.policy_sha256,"release_authorized":False};b=canonical(p);return MissionEvidence(b,self._mac(b),hashlib.sha256(b).hexdigest(),False)
 def inspect(self,e):
  try:
   if type(e) is not MissionEvidence or e.release_authorized or hashlib.sha256(e.report).hexdigest()!=e.sha256 or not hmac.compare_digest(self._mac(e.report),e.mac):return None
   p=json.loads(e.report.decode("ascii"));return p if p.get("policy_sha256")==self.policy_sha256 and p.get("release_authorized") is False else None
  except (TypeError,UnicodeError,json.JSONDecodeError):return None
 def start(self,*,mission_id,repository_sha256,commit_sha256,started_at):
  if not ID.fullmatch(mission_id) or not HEX.fullmatch(repository_sha256) or not HEX.fullmatch(commit_sha256) or type(started_at) is not int:raise ValueError("Invalid mission")
  return self._issue({"kind":"mission","mission_id":mission_id,"stage":"REPOSITORY","repository_sha256":repository_sha256,"commit_sha256":commit_sha256,"evidence":[],"started_at":started_at,"updated_at":started_at,"status":"ACTIVE"})
 def advance(self,current,*,to_stage,evidence_sha256,updated_at,human_id=None):
  p=self.inspect(current)
  if not p or p.get("kind")!="mission" or p["status"]!="ACTIVE" or to_stage not in STAGES or not HEX.fullmatch(evidence_sha256) or type(updated_at) is not int or updated_at<p["updated_at"]:raise ValueError("Invalid transition")
  cur=p["stage"]
  if cur in HUMAN_GATES and HUMAN_GATES[cur]==to_stage:
   if type(human_id) is not str or not ID.fullmatch(human_id) or human_id.lower().startswith(("agent","bot","implementer","verifier","reviewer")):raise ValueError("Explicit human approval required")
  elif (cur,to_stage) not in AUTO:raise ValueError("Transition not allowed")
  ev=list(p["evidence"])
  if evidence_sha256 in ev:raise ValueError("Evidence replay")
  ev.append(evidence_sha256)
  q={**p,"stage":to_stage,"evidence":ev,"updated_at":updated_at}
  if human_id is not None:q["last_human_authorizer"]=human_id
  return self._issue(q)
 def block(self,current,*,reason,evidence_sha256,updated_at):
  p=self.inspect(current)
  if not p or not isinstance(reason,str) or not reason.strip() or not HEX.fullmatch(evidence_sha256) or type(updated_at) is not int:raise ValueError("Invalid block")
  q={**p,"status":"BLOCKED","blocked_reason":reason,"evidence":list(p["evidence"])+[evidence_sha256],"updated_at":updated_at};return self._issue(q)
 def resume(self,current,*,resolution_sha256,updated_at):
  p=self.inspect(current)
  if not p or p.get("status")!="BLOCKED" or not HEX.fullmatch(resolution_sha256) or resolution_sha256 in p["evidence"] or type(updated_at) is not int:raise ValueError("Invalid resume")
  q={**p,"status":"ACTIVE","evidence":list(p["evidence"])+[resolution_sha256],"updated_at":updated_at};q.pop("blocked_reason",None);return self._issue(q)
 def summary(self,current):
  p=self.inspect(current)
  if not p:return {"status":"UNTRUSTED"}
  waiting=p["stage"] in HUMAN_GATES
  return {"mission_id":p["mission_id"],"stage":p["stage"],"status":p["status"],"requires_human":waiting,"next_human_gate":p["stage"] if waiting else None,"evidence_count":len(p["evidence"]),"release_authorized":False}
