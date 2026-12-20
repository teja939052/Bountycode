"""Dependency-aware, lease-bound multi-agent orchestration (Batch 033).

Trusted controller state only. It schedules ready tasks deterministically, acquires
write leases before implementation dispatch, propagates dependency failure, and
uses bounded retries. It does not execute agents or grant release authority.
"""
from dataclasses import dataclass
import hashlib, json, re
from bountyops_authority import canonical
from bountyops_multi_agent_authority import AgentIdentity
from bountyops_task_leases import TaskLeaseAuthority, LeaseEvidence

ID=re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.:-]{2,95}$")
PATH=re.compile(r"^(?!/)(?!.*(?:^|/)\.\.(?:/|$))[A-Za-z0-9_.@+\-/]{1,240}$")
TERMINAL={"VERIFIED","FAILED","BLOCKED"}

@dataclass(frozen=True)
class AgentTask:
 task_id:str; dependencies:tuple; scope:tuple; max_attempts:int=2
 def __post_init__(self):
  if type(self.task_id) is not str or not ID.fullmatch(self.task_id): raise ValueError("Invalid task id")
  if type(self.dependencies) is not tuple or len(set(self.dependencies))!=len(self.dependencies) or any(type(x) is not str or not ID.fullmatch(x) for x in self.dependencies): raise ValueError("Invalid dependencies")
  if type(self.scope) is not tuple or not self.scope or len(self.scope)>64 or any(type(x) is not str or not PATH.fullmatch(x) for x in self.scope): raise ValueError("Invalid scope")
  if type(self.max_attempts) is not int or not 1<=self.max_attempts<=5: raise ValueError("Invalid attempts")

@dataclass(frozen=True)
class Dispatch:
 task_id:str; actor_id:str; attempt:int; lease:LeaseEvidence; dispatch_sha256:str; release_authorized:bool=False

@dataclass(frozen=True)
class OrchestrationSnapshot:
 workflow_id:str; states:tuple; attempts:tuple; active:tuple; sha256:str; release_authorized:bool=False

class AgentOrchestrator:
 def __init__(self,tasks,lease_authority,*,workflow_id):
  if type(tasks) is not tuple or not tasks or len(tasks)>64 or any(type(t) is not AgentTask for t in tasks): raise ValueError("Invalid tasks")
  if type(lease_authority) is not TaskLeaseAuthority or workflow_id!=lease_authority.workflow_id: raise ValueError("Lease authority mismatch")
  ids={t.task_id for t in tasks}
  if len(ids)!=len(tasks) or any(not set(t.dependencies)<=ids or t.task_id in t.dependencies for t in tasks): raise ValueError("Invalid graph")
  resolved=set()
  while len(resolved)<len(ids):
   add={t.task_id for t in tasks if t.task_id not in resolved and set(t.dependencies)<=resolved}
   if not add: raise ValueError("Cyclic graph")
   resolved|=add
  self.tasks={t.task_id:t for t in tasks}; self.leases=lease_authority; self.workflow_id=workflow_id
  self.state={x:"PENDING" for x in ids}; self.attempt={x:0 for x in ids}; self.active={}
 def _propagate(self):
  changed=True
  while changed:
   changed=False
   for tid,t in self.tasks.items():
    if self.state[tid]=="PENDING" and any(self.state[d] in ("FAILED","BLOCKED") for d in t.dependencies):
     self.state[tid]="BLOCKED"; changed=True
 def ready(self):
  self._propagate()
  return tuple(sorted(tid for tid,t in self.tasks.items() if self.state[tid]=="PENDING" and all(self.state[d]=="VERIFIED" for d in t.dependencies)))
 def dispatch(self,task_id,identity,*,issued_at,expires_at):
  if task_id not in self.tasks or type(identity) is not AgentIdentity or identity.role!="implementer": return None
  if task_id not in self.ready(): return None
  t=self.tasks[task_id]
  if self.attempt[task_id]>=t.max_attempts: self.state[task_id]="FAILED"; self._propagate(); return None
  decision=self.leases.acquire(identity,task_id=task_id,scope=t.scope,issued_at=issued_at,expires_at=expires_at)
  if decision.status!="ACQUIRED": return None
  self.attempt[task_id]+=1; self.state[task_id]="RUNNING"; self.active[task_id]=(identity,decision.evidence)
  digest=hashlib.sha256(canonical([self.workflow_id,task_id,identity.actor_id,self.attempt[task_id],decision.evidence.sha256])).hexdigest()
  return Dispatch(task_id,identity.actor_id,self.attempt[task_id],decision.evidence,digest,False)
 def complete(self,dispatch,*,verified,now,retryable=False):
  if type(dispatch) is not Dispatch or dispatch.release_authorized or dispatch.task_id not in self.active: return False
  ident,lease=self.active[dispatch.task_id]
  expected=hashlib.sha256(canonical([self.workflow_id,dispatch.task_id,ident.actor_id,self.attempt[dispatch.task_id],lease.sha256])).hexdigest()
  if dispatch.actor_id!=ident.actor_id or dispatch.attempt!=self.attempt[dispatch.task_id] or dispatch.lease.sha256!=lease.sha256 or dispatch.dispatch_sha256!=expected: return False
  if self.leases.authorize_write(lease,ident,path=self.tasks[dispatch.task_id].scope[0],now=now).status!="AUTHORIZED":
   self.state[dispatch.task_id]="BLOCKED"; self.active.pop(dispatch.task_id,None); self._propagate(); return False
  self.leases.release(lease,ident,now=now); self.active.pop(dispatch.task_id,None)
  if verified: self.state[dispatch.task_id]="VERIFIED"
  elif retryable and self.attempt[dispatch.task_id]<self.tasks[dispatch.task_id].max_attempts: self.state[dispatch.task_id]="PENDING"
  else: self.state[dispatch.task_id]="FAILED"
  self._propagate(); return True
 def expire(self,now):
  expired=set(self.leases.expire(now))
  for tid in tuple(self.active):
   if tid in expired:
    self.active.pop(tid,None)
    self.state[tid]="PENDING" if self.attempt[tid]<self.tasks[tid].max_attempts else "FAILED"
  self._propagate(); return tuple(sorted(expired))
 def snapshot(self):
  states=tuple(sorted(self.state.items())); attempts=tuple(sorted(self.attempt.items())); active=tuple(sorted((k,v[0].actor_id,v[1].sha256) for k,v in self.active.items()))
  b=canonical([self.workflow_id,states,attempts,active]); return OrchestrationSnapshot(self.workflow_id,states,attempts,active,hashlib.sha256(b).hexdigest(),False)
