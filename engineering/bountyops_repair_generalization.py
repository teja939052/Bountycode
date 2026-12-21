"""Repair generalization benchmark accounting (Ultimate 046).

Freezes a broader defect taxonomy and records stage-separated outcomes.  Hard
cases remain in the denominator; unsupported/unrepaired work is never promoted
to success.  This layer is measurement/benchmark policy, not release authority.
"""
from dataclasses import dataclass
import hashlib,hmac,json
from bountyops_authority import canonical

STATUSES=('PASS','FAIL','BLOCKED','UNSUPPORTED')
STAGES=('reproduced','diagnosed','generated','verified')

@dataclass(frozen=True)
class GeneralizationCase:
 case_id:str; defect_family:str; files:tuple; max_attempts:int; expected_status:str='PASS'
 def __post_init__(self):
  if (type(self.case_id) is not str or not self.case_id or type(self.defect_family) is not str or not self.defect_family or
      type(self.files) is not tuple or not self.files or any(type(x) is not str or not x for x in self.files) or
      len(self.files)!=len(set(self.files)) or type(self.max_attempts) is not int or not 1<=self.max_attempts<=32 or self.expected_status not in STATUSES):
   raise ValueError('Invalid generalization case')

@dataclass(frozen=True)
class GeneralizationResult:
 case_id:str; status:str; reproduced:bool; diagnosed:bool; generated:bool; verified:bool; attempts_used:int; reason:str|None=None
 def __post_init__(self):
  if (type(self.case_id) is not str or not self.case_id or self.status not in STATUSES or
      any(type(x) is not bool for x in (self.reproduced,self.diagnosed,self.generated,self.verified)) or
      type(self.attempts_used) is not int or self.attempts_used<0 or (self.reason is not None and type(self.reason) is not str)):
   raise ValueError('Invalid generalization result')
  # Later stages cannot exist without predecessors; PASS requires the complete chain.
  vals=(self.reproduced,self.diagnosed,self.generated,self.verified)
  if any(vals[i] and not all(vals[:i]) for i in range(1,len(vals))):raise ValueError('Impossible stage progression')
  if self.status=='PASS' and not all(vals):raise ValueError('PASS requires independent verification')
  if self.verified and self.status!='PASS':raise ValueError('Verified result must PASS')

@dataclass(frozen=True)
class GeneralizationEvidence:
 report:bytes; mac:str; sha256:str; release_authorized:bool=False

# Deliberately includes multi-file and expected hard/unrepairable cases.  These
# declarations contain no repository answers or trusted expected outputs.
CORPUS=(
 GeneralizationCase('arith.offbyone','integer-boundary',('calc.py',),8),
 GeneralizationCase('arith.multiplier','wrong-constant',('pricing.py',),8),
 GeneralizationCase('compare.boundary','comparison-boundary',('boundary.py',),8),
 GeneralizationCase('ops.wrong-operator','binary-operator',('ops.py',),8),
 GeneralizationCase('dependency.helper-constant','cross-module-dependency',('api.py','helper.py'),8),
 GeneralizationCase('dependency.helper-boundary','cross-module-boundary',('service.py','rules.py'),8),
 GeneralizationCase('exception.contract','exception-behavior',('parser.py',),8,'FAIL'),
 GeneralizationCase('algorithm.structural','structural-algorithm',('search.py',),8,'FAIL'),
)

class RepairGeneralizationController:
 def __init__(self,key,*,cases=CORPUS):
  if type(key) is not bytes or len(key)<32 or type(cases) is not tuple or not cases or any(type(x) is not GeneralizationCase for x in cases):raise ValueError('Trusted generalization inputs required')
  ids=[x.case_id for x in cases]
  if len(ids)!=len(set(ids)):raise ValueError('Duplicate case')
  self._key=key;self.cases=cases
  self.corpus_sha256=hashlib.sha256(canonical([{'case_id':x.case_id,'defect_family':x.defect_family,'files':list(x.files),'max_attempts':x.max_attempts,'expected_status':x.expected_status} for x in cases])).hexdigest()
  self.policy_sha256=hashlib.sha256(canonical({'schema':1,'version':'repair-generalization-v1','corpus_sha256':self.corpus_sha256,'stage_order':list(STAGES),'failures_in_denominator':True,'release_authority':False})).hexdigest()
 def _mac(self,b):return hmac.new(self._key,b,hashlib.sha256).hexdigest()
 def report(self,results):
  if type(results) is not tuple or any(type(x) is not GeneralizationResult for x in results):raise ValueError('Result tuple required')
  supplied={}
  for r in results:
   if r.case_id in supplied:raise ValueError('Duplicate result')
   supplied[r.case_id]=r
  declared={x.case_id:x for x in self.cases}
  if set(supplied)-set(declared):raise ValueError('Undeclared result')
  rows=[]
  for c in self.cases:
   r=supplied.get(c.case_id)
   if r is None:
    row={'case_id':c.case_id,'defect_family':c.defect_family,'file_count':len(c.files),'max_attempts':c.max_attempts,'expected_status':c.expected_status,'status':'BLOCKED','reason':'MISSING_RESULT','reproduced':False,'diagnosed':False,'generated':False,'verified':False,'attempts_used':0}
   else:
    status=r.status;reason=r.reason
    if r.attempts_used>c.max_attempts:status='BLOCKED';reason='ATTEMPT_BUDGET_EXCEEDED'
    row={'case_id':c.case_id,'defect_family':c.defect_family,'file_count':len(c.files),'max_attempts':c.max_attempts,'expected_status':c.expected_status,'status':status,'reason':reason,'reproduced':r.reproduced,'diagnosed':r.diagnosed,'generated':r.generated,'verified':r.verified if status=='PASS' else False,'attempts_used':r.attempts_used}
   row['matched_expected']=row['status']==c.expected_status;rows.append(row)
  n=len(rows);den=lambda k:sum(bool(x[k]) for x in rows)/n
  payload={'schema':1,'version':'repair-generalization-v1','corpus_sha256':self.corpus_sha256,'policy_sha256':self.policy_sha256,'total_declared':n,'total_supplied':len(results),'pass':sum(x['status']=='PASS' for x in rows),'fail':sum(x['status']=='FAIL' for x in rows),'blocked':sum(x['status']=='BLOCKED' for x in rows),'unsupported':sum(x['status']=='UNSUPPORTED' for x in rows),'reproduction_rate':den('reproduced'),'diagnosis_rate':den('diagnosed'),'generation_rate':den('generated'),'repair_success_rate':den('verified'),'expected_match_rate':sum(x['matched_expected'] for x in rows)/n,'multi_file_cases':sum(x['file_count']>1 for x in rows),'total_attempts':sum(x['attempts_used'] for x in rows),'rows':rows,'release_authorized':False}
  b=canonical(payload);return GeneralizationEvidence(b,self._mac(b),hashlib.sha256(b).hexdigest(),False)
 def inspect(self,e):
  try:
   if type(e) is not GeneralizationEvidence or e.release_authorized or hashlib.sha256(e.report).hexdigest()!=e.sha256 or not hmac.compare_digest(self._mac(e.report),e.mac):return None
   r=json.loads(e.report.decode('ascii'))
   return r if r.get('policy_sha256')==self.policy_sha256 and r.get('corpus_sha256')==self.corpus_sha256 and r.get('release_authorized') is False else None
  except (TypeError,UnicodeError,json.JSONDecodeError):return None
