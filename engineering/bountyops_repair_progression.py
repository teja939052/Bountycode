"""Frozen-corpus before/after repair progression evidence (Ultimate 048).

Compares results for the exact Ultimate-046 corpus without changing case
membership or historical expectations.  Improvement is measured from verified
repair outcomes only; expectation matching is reported separately so newly
solved formerly-hard cases cannot be hidden or relabelled.
"""
from dataclasses import dataclass
import hashlib,hmac,json
from bountyops_authority import canonical
from bountyops_repair_generalization import CORPUS,GeneralizationResult,RepairGeneralizationController

@dataclass(frozen=True)
class ProgressionEvidence:
 report:bytes; mac:str; sha256:str; release_authorized:bool=False

class FrozenRepairProgression:
 def __init__(self,key,*,baseline_results):
  if type(key) is not bytes or len(key)<32:raise ValueError('Trusted progression key required')
  if type(baseline_results) is not tuple or any(type(x) is not GeneralizationResult for x in baseline_results):raise ValueError('Baseline result tuple required')
  self._key=key;self._g=RepairGeneralizationController(key,cases=CORPUS)
  self._baseline=self._complete(baseline_results)
  self.baseline_sha256=hashlib.sha256(canonical([self._row(x) for x in self._baseline])).hexdigest()
  self.policy_sha256=hashlib.sha256(canonical({'schema':1,'version':'frozen-repair-progression-v1','corpus_sha256':self._g.corpus_sha256,'baseline_sha256':self.baseline_sha256,'verified_only_improvement':True,'case_dropping':False,'expectations_mutable':False,'release_authority':False})).hexdigest()
 def _complete(self,results):
  ids=[c.case_id for c in CORPUS];got={}
  for r in results:
   if r.case_id in got:raise ValueError('Duplicate result')
   if r.case_id not in ids:raise ValueError('Undeclared result')
   got[r.case_id]=r
  if set(got)!=set(ids):raise ValueError('Complete frozen corpus required')
  return tuple(got[x] for x in ids)
 @staticmethod
 def _row(r):return {'case_id':r.case_id,'status':r.status,'reproduced':r.reproduced,'diagnosed':r.diagnosed,'generated':r.generated,'verified':r.verified,'attempts_used':r.attempts_used,'reason':r.reason}
 def _mac(self,b):return hmac.new(self._key,b,hashlib.sha256).hexdigest()
 def compare(self,current_results):
  current=self._complete(current_results);base={x.case_id:x for x in self._baseline};rows=[]
  for case,cur in zip(CORPUS,current):
   old=base[case.case_id]
   rows.append({'case_id':case.case_id,'defect_family':case.defect_family,'files':list(case.files),'expected_status_046':case.expected_status,'baseline':self._row(old),'current':self._row(cur),'verified_delta':int(cur.verified)-int(old.verified),'newly_verified':cur.verified and not old.verified,'regressed':old.verified and not cur.verified,'current_matches_046_expectation':cur.status==case.expected_status})
  n=len(rows);bv=sum(x['baseline']['verified'] for x in rows);cv=sum(x['current']['verified'] for x in rows)
  payload={'schema':1,'version':'frozen-repair-progression-v1','corpus_sha256':self._g.corpus_sha256,'baseline_sha256':self.baseline_sha256,'policy_sha256':self.policy_sha256,'total_cases':n,'baseline_verified':bv,'current_verified':cv,'baseline_repair_success_rate':bv/n,'current_repair_success_rate':cv/n,'absolute_rate_delta':(cv-bv)/n,'newly_verified':sum(x['newly_verified'] for x in rows),'regressed':sum(x['regressed'] for x in rows),'current_reproduction_rate':sum(x['current']['reproduced'] for x in rows)/n,'current_diagnosis_rate':sum(x['current']['diagnosed'] for x in rows)/n,'current_generation_rate':sum(x['current']['generated'] for x in rows)/n,'current_expected_match_rate':sum(x['current_matches_046_expectation'] for x in rows)/n,'total_attempts':sum(x['current']['attempts_used'] for x in rows),'rows':rows,'release_authorized':False}
  b=canonical(payload);return ProgressionEvidence(b,self._mac(b),hashlib.sha256(b).hexdigest(),False)
 def inspect(self,e):
  try:
   if type(e) is not ProgressionEvidence or e.release_authorized or hashlib.sha256(e.report).hexdigest()!=e.sha256 or not hmac.compare_digest(self._mac(e.report),e.mac):return None
   r=json.loads(e.report.decode('ascii'))
   return r if r.get('policy_sha256')==self.policy_sha256 and r.get('corpus_sha256')==self._g.corpus_sha256 and r.get('baseline_sha256')==self.baseline_sha256 and r.get('release_authorized') is False else None
  except (TypeError,UnicodeError,json.JSONDecodeError):return None
