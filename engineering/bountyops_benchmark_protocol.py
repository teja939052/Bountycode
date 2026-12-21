"""Versioned, authenticated scientific benchmark protocol (Ultimate 043).

The benchmark controller fixes the corpus and budgets before results exist and
scores every declared case. It never executes code or grants release authority.
"""
from dataclasses import dataclass
import hashlib,hmac,json,re
from bountyops_authority import canonical
from bountyops_heldout_evaluation import HeldoutEvidence,HeldoutRepositoryEvaluator
from bountyops_heldout_repair_evaluation import HeldoutRepairEvidence,HeldoutRepairEvaluator
ID=re.compile(r'^[a-z0-9][a-z0-9_.:-]{2,95}$'); HEX64=re.compile(r'^[0-9a-f]{64}$')
KINDS=('repository','repair'); OUTCOMES=('PASS','FAIL','BLOCKED','UNSUPPORTED')
@dataclass(frozen=True)
class BenchmarkCase:
 case_id:str; kind:str; language:str; timeout_seconds:int; max_attempts:int; expected_outcome:str='PASS'
 def __post_init__(self):
  if (not ID.fullmatch(self.case_id) or self.kind not in KINDS or not ID.fullmatch(self.language) or
      type(self.timeout_seconds) is not int or not 1<=self.timeout_seconds<=3600 or type(self.max_attempts) is not int or not 1<=self.max_attempts<=100 or self.expected_outcome not in OUTCOMES): raise ValueError('Invalid benchmark case')
@dataclass(frozen=True)
class BenchmarkProtocol:
 protocol_id:str; version:int; seed:int; cases:tuple
 def __post_init__(self):
  if not ID.fullmatch(self.protocol_id) or type(self.version) is not int or self.version<1 or type(self.seed) is not int or type(self.cases) is not tuple or not self.cases or any(type(x) is not BenchmarkCase for x in self.cases): raise ValueError('Invalid benchmark protocol')
  ids=[x.case_id for x in self.cases]
  if len(ids)!=len(set(ids)): raise ValueError('Duplicate benchmark case')
@dataclass(frozen=True)
class BenchmarkEvidence:
 report:bytes; mac:str; sha256:str; release_authorized:bool=False
class BenchmarkController:
 def __init__(self,key,*,repository_evaluator,repair_evaluator):
  if type(key) is not bytes or len(key)<32 or type(repository_evaluator) is not HeldoutRepositoryEvaluator or type(repair_evaluator) is not HeldoutRepairEvaluator: raise ValueError('Trusted benchmark evaluators required')
  self._key=key;self._repo=repository_evaluator;self._repair=repair_evaluator
  self.policy_sha256=hashlib.sha256(canonical({'schema':1,'version':'benchmark-protocol-v1','repository_policy':repository_evaluator.policy_sha256,'repair_policy':repair_evaluator.policy_sha256,'release_authority':False})).hexdigest()
 def _mac(self,b):return hmac.new(self._key,b,hashlib.sha256).hexdigest()
 def protocol_sha256(self,protocol):
  if type(protocol) is not BenchmarkProtocol: raise ValueError('Benchmark protocol required')
  return hashlib.sha256(canonical({'protocol_id':protocol.protocol_id,'version':protocol.version,'seed':protocol.seed,'cases':[{'case_id':x.case_id,'kind':x.kind,'language':x.language,'timeout_seconds':x.timeout_seconds,'max_attempts':x.max_attempts,'expected_outcome':x.expected_outcome} for x in protocol.cases]})).hexdigest()
 def score(self,protocol,results):
  pd=self.protocol_sha256(protocol)
  if type(results) is not tuple: raise ValueError('Result tuple required')
  by_id={}
  for e in results:
   if type(e) is HeldoutEvidence: row=self._repo.inspect(e);kind='repository'
   elif type(e) is HeldoutRepairEvidence: row=self._repair.inspect(e);kind='repair'
   else: raise ValueError('Untrusted benchmark result type')
   if row is None: raise ValueError('Untrusted benchmark result')
   cid=row['case_id']
   if cid in by_id: raise ValueError('Duplicate benchmark result')
   by_id[cid]=(kind,row)
  declared={x.case_id:x for x in protocol.cases}
  if set(by_id)-set(declared): raise ValueError('Undeclared benchmark result')
  rows=[]
  for case in protocol.cases:
   item=by_id.get(case.case_id)
   if item is None: status='BLOCKED';reason='MISSING_RESULT';result_sha=None
   else:
    kind,row=item
    if kind!=case.kind: status='BLOCKED';reason='RESULT_KIND_MISMATCH'
    else: status=row['status'];reason=row.get('reason')
    result_sha=hashlib.sha256(results[list(by_id).index(case.case_id)].report).hexdigest() if False else None
   matched=status==case.expected_outcome
   rows.append({'case_id':case.case_id,'kind':case.kind,'language':case.language,'timeout_seconds':case.timeout_seconds,'max_attempts':case.max_attempts,'expected_outcome':case.expected_outcome,'status':status,'reason':reason,'matched_expected':matched})
  counts={s:sum(x['status']==s for x in rows) for s in OUTCOMES};total=len(rows);passed=counts['PASS'];completed=total-counts['BLOCKED'];matched=sum(x['matched_expected'] for x in rows)
  payload={'schema':1,'version':'benchmark-protocol-v1','protocol_id':protocol.protocol_id,'protocol_version':protocol.version,'protocol_sha256':pd,'policy_sha256':self.policy_sha256,'seed':protocol.seed,'total_declared':total,'total_results_supplied':len(results),'pass':passed,'fail':counts['FAIL'],'blocked':counts['BLOCKED'],'unsupported':counts['UNSUPPORTED'],'completed':completed,'pass_rate_all':passed/total,'pass_rate_completed':None if not completed else passed/completed,'expected_match_rate':matched/total,'all_declared_passed':passed==total,'rows':rows,'release_authorized':False}
  b=canonical(payload);return BenchmarkEvidence(b,self._mac(b),hashlib.sha256(b).hexdigest(),False)
 def inspect(self,e):
  try:
   if type(e) is not BenchmarkEvidence or e.release_authorized or hashlib.sha256(e.report).hexdigest()!=e.sha256 or not hmac.compare_digest(self._mac(e.report),e.mac):return None
   r=json.loads(e.report.decode('ascii'))
   if r.get('policy_sha256')!=self.policy_sha256 or r.get('release_authorized') is not False or not HEX64.fullmatch(r.get('protocol_sha256','')):return None
   return r
  except (TypeError,UnicodeError,json.JSONDecodeError):return None
