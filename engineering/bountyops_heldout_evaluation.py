"""Held-out repository generalization evaluation (Batch 041).

Creates authenticated, reproducible evaluation evidence for repositories that
are explicitly outside the development corpus. It does not grant verification,
repair, deployment, or release authority.
"""
from dataclasses import dataclass
import hashlib,hmac,json,re
from bountyops_authority import canonical
from bountyops_repository import Repository,FilePolicy
from bountyops_repository_intelligence import RepositoryIntelligenceEngine

HEX40=re.compile(r"^[0-9a-f]{40}$"); HEX64=re.compile(r"^[0-9a-f]{64}$")
ID=re.compile(r"^[a-z0-9][a-z0-9_.:-]{2,95}$")
SUPPORTED=("python",)
@dataclass(frozen=True)
class HeldoutCase:
 case_id:str; language:str; commit:str; allowed_paths:tuple; expected_symbols:tuple; expected_edges:tuple; corpus:str="heldout"
 def __post_init__(self):
  if (not ID.fullmatch(self.case_id) or self.language not in ("python","typescript","javascript","other") or
      not HEX40.fullmatch(self.commit) or type(self.allowed_paths) is not tuple or not self.allowed_paths or
      type(self.expected_symbols) is not tuple or type(self.expected_edges) is not tuple or self.corpus!="heldout"):
   raise ValueError("Invalid held-out case")
  if any(type(x) is not str for x in self.expected_symbols) or any(type(x) is not tuple or len(x)!=3 or any(type(y) is not str for y in x) for x in self.expected_edges):
   raise ValueError("Invalid held-out oracle")
@dataclass(frozen=True)
class HeldoutEvidence:
 report:bytes; mac:str; sha256:str; release_authorized:bool=False
class HeldoutRepositoryEvaluator:
 def __init__(self,key,*,forbidden_markers=("bountycode","bountyops")):
  if type(key) is not bytes or len(key)<32 or type(forbidden_markers) is not tuple or any(type(x) is not str or not x for x in forbidden_markers):raise ValueError("Invalid evaluator")
  self._key=key;self._markers=tuple(sorted(x.casefold() for x in forbidden_markers))
  self.policy_sha256=hashlib.sha256(canonical({"schema":1,"version":"heldout-repository-eval-v1","supported":SUPPORTED,"forbidden_markers":self._markers,"release_authority":False})).hexdigest()
 def _mac(self,b):return hmac.new(self._key,b,hashlib.sha256).hexdigest()
 def evaluate(self,repository,case):
  if type(repository) is not Repository or type(case) is not HeldoutCase:raise ValueError("Trusted repository and held-out case required")
  identity=(case.case_id+" "+" ".join(case.allowed_paths)).casefold()
  if any(x in identity for x in self._markers):raise ValueError("Development-corpus leakage marker")
  base={"schema":1,"version":"heldout-repository-eval-v1","case_id":case.case_id,"language":case.language,"commit":case.commit,"corpus":"heldout","policy_sha256":self.policy_sha256,"release_authorized":False}
  if case.language not in SUPPORTED:
   payload={**base,"status":"UNSUPPORTED","reason":"NO_TRUSTED_LANGUAGE_INTELLIGENCE_ADAPTER","passed":False,"intelligence_sha256":None,"observed_symbols":[],"observed_edges":[]}
  else:
   policy=FilePolicy(case.allowed_paths); engine=RepositoryIntelligenceEngine(); intel=engine.analyze(repository,case.commit,policy); data=engine.inspect(intel,commit=case.commit,policy=policy)
   symbols=tuple(sorted(f"{x['module']}:{x['name']}" for x in data["symbols"])); edges=tuple(sorted((x["source"],x["target"],x["kind"]) for x in data["edges"]))
   ok=symbols==tuple(sorted(case.expected_symbols)) and edges==tuple(sorted(case.expected_edges))
   payload={**base,"status":"PASS" if ok else "FAIL","reason":None if ok else "ORACLE_MISMATCH","passed":ok,"intelligence_sha256":intel.sha256,"observed_symbols":list(symbols),"observed_edges":[list(x) for x in edges]}
  b=canonical(payload);return HeldoutEvidence(b,self._mac(b),hashlib.sha256(b).hexdigest(),False)
 def inspect(self,evidence):
  try:
   if type(evidence) is not HeldoutEvidence or evidence.release_authorized or hashlib.sha256(evidence.report).hexdigest()!=evidence.sha256 or not hmac.compare_digest(self._mac(evidence.report),evidence.mac):return None
   x=json.loads(evidence.report.decode("ascii"))
   if x.get("policy_sha256")!=self.policy_sha256 or x.get("corpus")!="heldout" or x.get("release_authorized") is not False or x.get("status") not in ("PASS","FAIL","UNSUPPORTED"):return None
   return x
  except (TypeError,UnicodeError,json.JSONDecodeError):return None
 def summarize(self,evidences):
  if type(evidences) is not tuple or not evidences:raise ValueError("Evaluation evidence required")
  rows=[]
  for e in evidences:
   x=self.inspect(e)
   if x is None:raise ValueError("Untrusted evaluation evidence")
   rows.append(x)
  counts={s:sum(x["status"]==s for x in rows) for s in ("PASS","FAIL","UNSUPPORTED")}
  total=len(rows); supported=counts["PASS"]+counts["FAIL"]
  return {"total":total,"supported":supported,"passed":counts["PASS"],"failed":counts["FAIL"],"unsupported":counts["UNSUPPORTED"],"supported_pass_rate":None if not supported else counts["PASS"]/supported,"all_cases_passed":counts["PASS"]==total,"release_authorized":False}
