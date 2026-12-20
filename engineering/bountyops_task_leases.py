"""Authenticated conflict-safe multi-agent task leases (Batch 032).

Controller-owned lease state. Agents cannot mint ownership. Exact workflow,
policy, scope, actor, epoch and predecessor state are authenticated. Expired or
superseded leases never regain write authority. No release authority is granted.
"""
from dataclasses import dataclass
import hashlib,hmac,json,re
from bountyops_authority import canonical
from bountyops_multi_agent_authority import AgentIdentity

SCHEMA=1; VERSION="task-lease-v1"
HEX=re.compile(r"^[0-9a-f]{64}$"); ID=re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.:-]{2,95}$")
PATH=re.compile(r"^(?!/)(?!.*(?:^|/)\.\.(?:/|$))[A-Za-z0-9_.@+\-/]{1,240}$")

@dataclass(frozen=True)
class LeaseEvidence:
 report:bytes; mac:str; sha256:str; release_authorized:bool=False

@dataclass(frozen=True)
class LeaseDecision:
 status:str; reason:str; evidence:LeaseEvidence|None; release_authorized:bool=False

class TaskLeaseAuthority:
 def __init__(self,key,*,policy_sha256,workflow_id):
  if type(key) is not bytes or len(key)<32: raise ValueError("Authority key too short")
  if type(policy_sha256) is not str or not HEX.fullmatch(policy_sha256): raise ValueError("Invalid policy digest")
  if type(workflow_id) is not str or not ID.fullmatch(workflow_id): raise ValueError("Invalid workflow")
  self._key=key; self.policy_sha256=policy_sha256; self.workflow_id=workflow_id; self._active={}; self._epoch={}
 def _mac(self,b): return hmac.new(self._key,b,hashlib.sha256).hexdigest()
 def _scope(self,scope):
  if type(scope) not in (tuple,list) or not scope: raise ValueError("Invalid scope")
  s=tuple(sorted(set(scope)))
  if len(s)>64 or any(type(x) is not str or not PATH.fullmatch(x) for x in s): raise ValueError("Invalid scope")
  return s
 @staticmethod
 def _overlap(a,b):
  def hit(x,y): return x==y or x.startswith(y.rstrip("/")+"/") or y.startswith(x.rstrip("/")+"/")
  return any(hit(x,y) for x in a for y in b)
 def inspect(self,e):
  try:
   if type(e) is not LeaseEvidence or e.release_authorized or hashlib.sha256(e.report).hexdigest()!=e.sha256 or not hmac.compare_digest(self._mac(e.report),e.mac): return None
   p=json.loads(e.report.decode("ascii"))
   if p.get("schema")!=SCHEMA or p.get("version")!=VERSION or p.get("policy_sha256")!=self.policy_sha256 or p.get("workflow_id")!=self.workflow_id or p.get("release_authorized") is not False:return None
   if p.get("kind") not in ("ACQUIRE","RENEW","RELEASE","HANDOFF"):return None
   AgentIdentity(p["actor_id"],p["role"]); self._scope(tuple(p["scope"]))
   if type(p.get("epoch")) is not int or p["epoch"]<1 or type(p.get("issued_at")) is not int or type(p.get("expires_at")) is not int:return None
   return p
  except (ValueError,TypeError,KeyError,UnicodeError,json.JSONDecodeError): return None
 def _issue(self,*,kind,task_id,identity,scope,epoch,issued_at,expires_at,predecessor=None,to_actor=None):
  if type(task_id) is not str or not ID.fullmatch(task_id) or type(identity) is not AgentIdentity: raise ValueError("Invalid lease identity")
  if identity.role!="implementer": raise ValueError("Only implementers may own write leases")
  if type(issued_at) is not int or type(expires_at) is not int or issued_at<0 or expires_at<=issued_at: raise ValueError("Invalid lease time")
  p={"schema":SCHEMA,"version":VERSION,"policy_sha256":self.policy_sha256,"workflow_id":self.workflow_id,"kind":kind,"task_id":task_id,"actor_id":identity.actor_id,"role":identity.role,"scope":self._scope(scope),"epoch":epoch,"issued_at":issued_at,"expires_at":expires_at,"predecessor_sha256":predecessor,"to_actor":to_actor,"release_authorized":False}
  b=canonical(p); return LeaseEvidence(b,self._mac(b),hashlib.sha256(b).hexdigest(),False)
 def acquire(self,identity,*,task_id,scope,issued_at,expires_at):
  scope=self._scope(scope)
  self.expire(issued_at)
  for p,e in self._active.values():
   if self._overlap(scope,tuple(p["scope"])): return LeaseDecision("CONFLICT","Overlapping active scope",e,False)
  epoch=self._epoch.get(task_id,0)+1
  e=self._issue(kind="ACQUIRE",task_id=task_id,identity=identity,scope=scope,epoch=epoch,issued_at=issued_at,expires_at=expires_at)
  p=self.inspect(e); self._active[task_id]=(p,e); self._epoch[task_id]=epoch
  return LeaseDecision("ACQUIRED","Lease acquired",e,False)
 def _current(self,e,now):
  p=self.inspect(e)
  if p is None:return None,"Untrusted lease"
  cur=self._active.get(p["task_id"])
  if cur is None or cur[1].sha256!=e.sha256:return None,"Stale or superseded lease"
  if now>=p["expires_at"]:
   self._active.pop(p["task_id"],None); return None,"Lease expired"
  return p,None
 def authorize_write(self,e,identity,*,path,now):
  p,err=self._current(e,now)
  if err:return LeaseDecision("BLOCKED",err,None,False)
  if type(identity) is not AgentIdentity or identity.actor_id!=p["actor_id"] or identity.role!="implementer":return LeaseDecision("BLOCKED","Lease owner mismatch",None,False)
  try: path=self._scope((path,))[0]
  except ValueError:return LeaseDecision("BLOCKED","Invalid write path",None,False)
  if not any(path==s or path.startswith(s.rstrip("/")+"/") for s in p["scope"]):return LeaseDecision("BLOCKED","Write outside leased scope",None,False)
  return LeaseDecision("AUTHORIZED","Current owner and scope verified",e,False)
 def renew(self,e,identity,*,issued_at,expires_at):
  p,err=self._current(e,issued_at)
  if err:return LeaseDecision("BLOCKED",err,None,False)
  if identity.actor_id!=p["actor_id"] or identity.role!="implementer":return LeaseDecision("BLOCKED","Lease owner mismatch",None,False)
  n=self._issue(kind="RENEW",task_id=p["task_id"],identity=identity,scope=tuple(p["scope"]),epoch=p["epoch"],issued_at=issued_at,expires_at=expires_at,predecessor=e.sha256)
  self._active[p["task_id"]]=(self.inspect(n),n); return LeaseDecision("RENEWED","Lease renewed",n,False)
 def release(self,e,identity,*,now):
  p,err=self._current(e,now)
  if err:return LeaseDecision("BLOCKED",err,None,False)
  if identity.actor_id!=p["actor_id"]:return LeaseDecision("BLOCKED","Lease owner mismatch",None,False)
  r=self._issue(kind="RELEASE",task_id=p["task_id"],identity=identity,scope=tuple(p["scope"]),epoch=p["epoch"],issued_at=now,expires_at=max(now+1,p["expires_at"]),predecessor=e.sha256)
  self._active.pop(p["task_id"],None); return LeaseDecision("RELEASED","Lease released",r,False)
 def handoff(self,e,identity,to_identity,*,issued_at,expires_at):
  p,err=self._current(e,issued_at)
  if err:return LeaseDecision("BLOCKED",err,None,False)
  if identity.actor_id!=p["actor_id"] or to_identity.role!="implementer" or to_identity.actor_id==identity.actor_id:return LeaseDecision("BLOCKED","Invalid handoff",None,False)
  epoch=p["epoch"]+1
  n=self._issue(kind="HANDOFF",task_id=p["task_id"],identity=to_identity,scope=tuple(p["scope"]),epoch=epoch,issued_at=issued_at,expires_at=expires_at,predecessor=e.sha256,to_actor=to_identity.actor_id)
  self._active[p["task_id"]]=(self.inspect(n),n); self._epoch[p["task_id"]]=epoch
  return LeaseDecision("HANDED_OFF","Ownership transferred",n,False)
 def expire(self,now):
  if type(now) is not int or now<0: raise ValueError("Invalid time")
  dead=[k for k,(p,_) in self._active.items() if now>=p["expires_at"]]
  for k in dead:self._active.pop(k,None)
  return tuple(sorted(dead))
