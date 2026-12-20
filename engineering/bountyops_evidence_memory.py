"""Authenticated persistent engineering evidence memory (Batch 030).

Stores only controller-admitted summaries of already authenticated engineering
artifacts. Retrieval is deterministic and provenance-first. Memory is context,
never verification, policy, approval, or release authority.
"""
from dataclasses import dataclass
import hashlib,hmac,json,re,time
from bountyops_authority import canonical
from bountyops_check_catalog import digest

SCHEMA=1; VERSION="trusted-evidence-memory-v1"; MAX_RECORDS=2048; MAX_TAGS=32; MAX_RESULTS=16
HEX=re.compile(r"^[0-9a-f]{64}$")
KINDS={"FAILURE","DIAGNOSIS","REPAIR_PROPOSAL","VERIFICATION","REPAIR_DECISION","TEST_SELECTION"}
OUTCOMES={"PASS","FAIL","DIAGNOSED","ACCEPTED","REJECTED","BLOCKED","CONTEXT"}

@dataclass(frozen=True)
class EvidenceRecord:
 record_id:str; kind:str; commit:str; artifact_sha256:str; policy_sha256:str; outcome:str; tags:tuple; summary:str; issued_at:int
 def __post_init__(self):
  if (type(self.record_id) is not str or not re.fullmatch(r"[a-z0-9][a-z0-9_.:-]{2,95}",self.record_id)
      or self.kind not in KINDS or type(self.commit) is not str or not self.commit
      or type(self.artifact_sha256) is not str or not HEX.fullmatch(self.artifact_sha256)
      or type(self.policy_sha256) is not str or not HEX.fullmatch(self.policy_sha256)
      or self.outcome not in OUTCOMES or type(self.tags) is not tuple or len(self.tags)>MAX_TAGS
      or tuple(sorted(set(self.tags)))!=self.tags or any(type(x) is not str or not 1<=len(x)<=96 for x in self.tags)
      or type(self.summary) is not str or not 1<=len(self.summary)<=512 or type(self.issued_at) is not int or self.issued_at<0): raise ValueError("Invalid evidence record")
 @property
 def sha256(self): return hashlib.sha256(canonical(self.as_dict())).hexdigest()
 def as_dict(self): return {"record_id":self.record_id,"kind":self.kind,"commit":self.commit,"artifact_sha256":self.artifact_sha256,"policy_sha256":self.policy_sha256,"outcome":self.outcome,"tags":list(self.tags),"summary":self.summary,"issued_at":self.issued_at}

@dataclass(frozen=True)
class EvidenceMemory:
 report:bytes; mac:str; sha256:str; release_authorized:bool=False
@dataclass(frozen=True)
class EvidenceContext:
 report:bytes; mac:str; sha256:str; release_authorized:bool=False

class TrustedEvidenceMemory:
 def __init__(self,key,*,max_records=MAX_RECORDS,max_results=MAX_RESULTS):
  if type(key) is not bytes or len(key)<32: raise ValueError("Memory key too short")
  if type(max_records) is not int or not 1<=max_records<=MAX_RECORDS or type(max_results) is not int or not 1<=max_results<=MAX_RESULTS: raise ValueError("Invalid memory policy")
  self._key=key; self._max_records=max_records; self._max_results=max_results
  self.policy_sha256=digest(canonical({"schema":SCHEMA,"version":VERSION,"max_records":max_records,"max_results":max_results,"trusted_admission_only":True,"historical_context_only":True,"may_verify":False,"may_change_policy":False,"release_authority":False}))
 def _mac(self,b): return hmac.new(self._key,b,hashlib.sha256).hexdigest()
 def build(self,records):
  if type(records) is not tuple or len(records)>self._max_records or any(type(x) is not EvidenceRecord for x in records): raise ValueError("Invalid memory records")
  ordered=tuple(sorted(records,key=lambda x:(x.issued_at,x.record_id,x.sha256)))
  if len({x.record_id for x in ordered})!=len(ordered): raise ValueError("Duplicate evidence record")
  body=canonical({"schema":SCHEMA,"version":VERSION,"policy_sha256":self.policy_sha256,"records":[x.as_dict()|{"record_sha256":x.sha256} for x in ordered],"historical_context_only":True,"release_authorized":False})
  return EvidenceMemory(body,self._mac(body),hashlib.sha256(body).hexdigest(),False)
 def inspect(self,memory):
  try:
   if type(memory) is not EvidenceMemory or memory.release_authorized or hashlib.sha256(memory.report).hexdigest()!=memory.sha256 or not hmac.compare_digest(self._mac(memory.report),memory.mac): return None
   r=json.loads(memory.report.decode("ascii"))
   if set(r)!={"schema","version","policy_sha256","records","historical_context_only","release_authorized"} or r["schema"]!=SCHEMA or r["version"]!=VERSION or r["policy_sha256"]!=self.policy_sha256 or r["historical_context_only"] is not True or r["release_authorized"] is not False or type(r["records"]) is not list or len(r["records"])>self._max_records:return None
   seen=set()
   for x in r["records"]:
    y=dict(x); sha=y.pop("record_sha256",None); rec=EvidenceRecord(y["record_id"],y["kind"],y["commit"],y["artifact_sha256"],y["policy_sha256"],y["outcome"],tuple(y["tags"]),y["summary"],y["issued_at"])
    if sha!=rec.sha256 or rec.record_id in seen:return None
    seen.add(rec.record_id)
   return r
  except (ValueError,TypeError,KeyError,UnicodeError,json.JSONDecodeError): return None
 def retrieve(self,memory,*,tags=(),kinds=(),outcomes=(),current_commit=None,limit=None,issued_at=None):
  r=self.inspect(memory)
  if r is None: raise ValueError("Untrusted evidence memory")
  if type(tags) is not tuple or any(type(x) is not str for x in tags) or type(kinds) is not tuple or any(x not in KINDS for x in kinds) or type(outcomes) is not tuple or any(x not in OUTCOMES for x in outcomes): raise ValueError("Invalid retrieval query")
  lim=self._max_results if limit is None else limit
  if type(lim) is not int or not 1<=lim<=self._max_results: raise ValueError("Invalid retrieval limit")
  stamp=int(time.time()) if issued_at is None else issued_at
  if type(stamp) is not int or stamp<0: raise ValueError("Invalid retrieval time")
  qtags=set(tags); scored=[]
  for x in r["records"]:
   xtags=set(x["tags"]); overlap=len(qtags & xtags)
   if qtags and not overlap: continue
   if kinds and x["kind"] not in kinds: continue
   if outcomes and x["outcome"] not in outcomes: continue
   commit_match=bool(current_commit is not None and x["commit"]==current_commit)
   score=overlap*100+(25 if commit_match else 0)
   scored.append((score,x["issued_at"],x["record_id"],x,commit_match))
  scored.sort(key=lambda z:(-z[0],-z[1],z[2]))
  selected=scored[:lim]
  payload={"schema":SCHEMA,"version":VERSION,"policy_sha256":self.policy_sha256,"memory_sha256":memory.sha256,"query":{"tags":sorted(set(tags)),"kinds":sorted(set(kinds)),"outcomes":sorted(set(outcomes)),"current_commit":current_commit,"limit":lim},"results":[{"record_id":x[3]["record_id"],"kind":x[3]["kind"],"commit":x[3]["commit"],"artifact_sha256":x[3]["artifact_sha256"],"policy_sha256":x[3]["policy_sha256"],"outcome":x[3]["outcome"],"tags":x[3]["tags"],"summary":x[3]["summary"],"record_sha256":x[3]["record_sha256"],"same_commit":x[4],"historical_only":True} for x in selected],"issued_at":stamp,"may_verify":False,"may_change_policy":False,"release_authorized":False}
  body=canonical(payload); return EvidenceContext(body,self._mac(body),hashlib.sha256(body).hexdigest(),False)
 def inspect_context(self,memory,context,**query):
  try:
   if type(context) is not EvidenceContext or context.release_authorized or hashlib.sha256(context.report).hexdigest()!=context.sha256 or not hmac.compare_digest(self._mac(context.report),context.mac):return None
   expected=self.retrieve(memory,**query)
   if context.report!=expected.report:return None
   return json.loads(context.report.decode("ascii"))
  except (ValueError,TypeError,KeyError,UnicodeError,json.JSONDecodeError):return None
