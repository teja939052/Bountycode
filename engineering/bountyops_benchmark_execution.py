"""Measured benchmark execution evidence (Ultimate 044).

Adds controller-owned runtime/attempt accounting to the frozen 043 protocol.
Measurements are bound to exact authenticated result evidence and every declared
case remains in the denominator. This layer never grants release authority.
"""
from dataclasses import dataclass
import hashlib,hmac,json
from bountyops_authority import canonical
from bountyops_benchmark_protocol import BenchmarkController,BenchmarkProtocol,BenchmarkEvidence
from bountyops_heldout_evaluation import HeldoutEvidence
from bountyops_heldout_repair_evaluation import HeldoutRepairEvidence

@dataclass(frozen=True)
class CaseMeasurement:
 case_id:str; result_sha256:str; elapsed_ms:int; attempts_used:int
 def __post_init__(self):
  if (type(self.case_id) is not str or not self.case_id or type(self.result_sha256) is not str or len(self.result_sha256)!=64 or
      type(self.elapsed_ms) is not int or self.elapsed_ms<0 or type(self.attempts_used) is not int or self.attempts_used<1):
   raise ValueError('Invalid case measurement')
@dataclass(frozen=True)
class BenchmarkRunEvidence:
 report:bytes; mac:str; sha256:str; release_authorized:bool=False
class BenchmarkExecutionController:
 def __init__(self,key,*,benchmark_controller):
  if type(key) is not bytes or len(key)<32 or type(benchmark_controller) is not BenchmarkController: raise ValueError('Trusted benchmark controller required')
  self._key=key;self._bc=benchmark_controller
  self.policy_sha256=hashlib.sha256(canonical({'schema':1,'version':'benchmark-execution-v1','benchmark_policy':benchmark_controller.policy_sha256,'release_authority':False})).hexdigest()
 def _mac(self,b):return hmac.new(self._key,b,hashlib.sha256).hexdigest()
 def _result_row(self,e):
  if type(e) is HeldoutEvidence:r=self._bc._repo.inspect(e)
  elif type(e) is HeldoutRepairEvidence:r=self._bc._repair.inspect(e)
  else:raise ValueError('Untrusted benchmark result type')
  if r is None:raise ValueError('Untrusted benchmark result')
  return r,hashlib.sha256(e.report).hexdigest()
 def report(self,protocol,results,measurements):
  if type(protocol) is not BenchmarkProtocol or type(results) is not tuple or type(measurements) is not tuple:raise ValueError('Invalid benchmark run')
  scored=self._bc.score(protocol,results);summary=self._bc.inspect(scored)
  if summary is None:raise ValueError('Untrusted benchmark score')
  result_map={}
  for e in results:
   r,d=self._result_row(e)
   if r['case_id'] in result_map:raise ValueError('Duplicate result')
   result_map[r['case_id']]=(r,d)
  mm={}
  for m in measurements:
   if type(m) is not CaseMeasurement or m.case_id in mm:raise ValueError('Invalid/duplicate measurement')
   mm[m.case_id]=m
  declared={c.case_id:c for c in protocol.cases}
  if set(mm)-set(declared):raise ValueError('Undeclared measurement')
  rows=[]
  for c in protocol.cases:
   result=result_map.get(c.case_id);m=mm.get(c.case_id)
   if result is None:
    if m is not None:raise ValueError('Measurement without result')
    rows.append({'case_id':c.case_id,'status':'BLOCKED','reason':'MISSING_RESULT','elapsed_ms':None,'attempts_used':None,'within_time_budget':False,'within_attempt_budget':False,'result_sha256':None});continue
   _,digest=result
   if m is None:raise ValueError('Result missing measurement')
   if m.result_sha256!=digest:raise ValueError('Measurement/result digest mismatch')
   within_time=m.elapsed_ms<=c.timeout_seconds*1000;within_attempt=m.attempts_used<=c.max_attempts
   status=next(x['status'] for x in summary['rows'] if x['case_id']==c.case_id)
   reason=next(x['reason'] for x in summary['rows'] if x['case_id']==c.case_id)
   if not within_time:status='BLOCKED';reason='TIME_BUDGET_EXCEEDED'
   elif not within_attempt:status='BLOCKED';reason='ATTEMPT_BUDGET_EXCEEDED'
   rows.append({'case_id':c.case_id,'status':status,'reason':reason,'elapsed_ms':m.elapsed_ms,'attempts_used':m.attempts_used,'within_time_budget':within_time,'within_attempt_budget':within_attempt,'result_sha256':digest})
  total=len(rows);counts={s:sum(x['status']==s for x in rows) for s in ('PASS','FAIL','BLOCKED','UNSUPPORTED')};measured=[x for x in rows if x['elapsed_ms'] is not None]
  payload={'schema':1,'version':'benchmark-execution-v1','protocol_id':protocol.protocol_id,'protocol_sha256':self._bc.protocol_sha256(protocol),'benchmark_score_sha256':scored.sha256,'policy_sha256':self.policy_sha256,'total_declared':total,'pass':counts['PASS'],'fail':counts['FAIL'],'blocked':counts['BLOCKED'],'unsupported':counts['UNSUPPORTED'],'pass_rate_all':counts['PASS']/total,'budget_compliance_rate':sum(x['within_time_budget'] and x['within_attempt_budget'] for x in rows)/total,'total_elapsed_ms':sum(x['elapsed_ms'] for x in measured),'max_elapsed_ms':None if not measured else max(x['elapsed_ms'] for x in measured),'total_attempts':sum(x['attempts_used'] for x in measured),'rows':rows,'release_authorized':False}
  b=canonical(payload);return BenchmarkRunEvidence(b,self._mac(b),hashlib.sha256(b).hexdigest(),False)
 def inspect(self,e):
  try:
   if type(e) is not BenchmarkRunEvidence or e.release_authorized or hashlib.sha256(e.report).hexdigest()!=e.sha256 or not hmac.compare_digest(self._mac(e.report),e.mac):return None
   r=json.loads(e.report.decode('ascii'))
   return r if r.get('policy_sha256')==self.policy_sha256 and r.get('release_authorized') is False else None
  except (TypeError,UnicodeError,json.JSONDecodeError):return None
