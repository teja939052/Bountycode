"""Held-out defect/repair mission evaluation (Ultimate 042).

Scores evidence emitted by the existing trusted diagnosis/proposal/repair loop.
It deliberately does not execute candidate code, invent a repair, or authorize release.
"""
from dataclasses import dataclass
import hashlib,hmac,json,re
from bountyops_authority import canonical
from bountyops_failure_diagnosis import DiagnosisBundle
from bountyops_repair_proposal import RepairProposalBundle
from bountyops_repair_loop import RepairDecisionBundle
from bountyops_repo_verification_chain import RepositorySuiteBundle,TrustedRepositorySuite
HEX64=re.compile(r'^[0-9a-f]{64}$'); ID=re.compile(r'^[a-z0-9][a-z0-9_.:-]{2,95}$')
@dataclass(frozen=True)
class HeldoutRepairCase:
 case_id:str; corpus:str='heldout'
 def __post_init__(self):
  if not ID.fullmatch(self.case_id) or self.corpus!='heldout': raise ValueError('Invalid held-out repair case')
@dataclass(frozen=True)
class HeldoutRepairEvidence:
 report:bytes; mac:str; sha256:str; release_authorized:bool=False
class HeldoutRepairEvaluator:
 def __init__(self,key,*,diagnoser,proposer,loop,forbidden_markers=('bountycode','bountyops')):
  if (type(key) is not bytes or len(key)<32 or getattr(proposer,'_diagnoser',None) is not diagnoser or getattr(loop,'_proposer',None) is not proposer): raise ValueError('Trusted repair chain required')
  self._key=key;self._diagnoser=diagnoser;self._proposer=proposer;self._loop=loop;self._markers=tuple(sorted(x.casefold() for x in forbidden_markers))
  self.policy_sha256=hashlib.sha256(canonical({'schema':1,'version':'heldout-repair-eval-v1','diagnosis_policy':diagnoser._policy,'proposal_policy':proposer._policy,'loop_policy':loop._policy,'forbidden_markers':self._markers,'release_authority':False})).hexdigest()
 def _mac(self,b):return hmac.new(self._key,b,hashlib.sha256).hexdigest()
 def evaluate(self,case,workspace,source_candidate,suite,failed_suite,diagnosis,proposal,decision,*,now):
  if type(case) is not HeldoutRepairCase or any(x in case.case_id.casefold() for x in self._markers): raise ValueError('Development-corpus leakage marker')
  if type(suite) is not TrustedRepositorySuite or type(failed_suite) is not RepositorySuiteBundle or type(diagnosis) is not DiagnosisBundle or type(proposal) is not RepairProposalBundle or type(decision) is not RepairDecisionBundle: raise ValueError('Trusted mission evidence required')
  fr=self._loop._chain.inspect(workspace,source_candidate,suite,failed_suite,now=now)
  dr=self._diagnoser.inspect(workspace,source_candidate,suite,failed_suite,diagnosis,now=now)
  pr=self._proposer.inspect(workspace,source_candidate,suite,failed_suite,diagnosis,proposal,now=now)
  rr=self._loop.inspect(proposal,suite,decision,now=now)
  trusted=fr is not None and dr is not None and pr is not None and rr is not None
  if not trusted: status='BLOCKED';reason='UNTRUSTED_MISSION_EVIDENCE';passed=False
  elif fr['status']!='FAIL': status='FAIL';reason='BASELINE_FAILURE_NOT_REPRODUCED';passed=False
  elif dr['status']!='DIAGNOSED': status='FAIL';reason='DIAGNOSIS_NOT_ESTABLISHED';passed=False
  elif pr['status']!='PROPOSED': status='FAIL';reason='REPAIR_NOT_PROPOSED';passed=False
  elif rr['status']!='ACCEPTED': status='FAIL';reason='REPAIR_NOT_INDEPENDENTLY_ACCEPTED';passed=False
  elif decision.verification is None or decision.verification.status!='PASS': status='BLOCKED';reason='ACCEPTANCE_WITHOUT_PASS';passed=False
  else: status='PASS';reason=None;passed=True
  payload={'schema':1,'version':'heldout-repair-eval-v1','case_id':case.case_id,'corpus':'heldout','policy_sha256':self.policy_sha256,'status':status,'reason':reason,'passed':passed,'source_suite_sha256':hashlib.sha256(failed_suite.report).hexdigest(),'diagnosis_sha256':hashlib.sha256(diagnosis.report).hexdigest(),'proposal_sha256':hashlib.sha256(proposal.report).hexdigest(),'decision_sha256':hashlib.sha256(decision.report).hexdigest(),'verification_sha256':None if decision.verification is None else hashlib.sha256(decision.verification.report).hexdigest(),'release_authorized':False}
  b=canonical(payload);return HeldoutRepairEvidence(b,self._mac(b),hashlib.sha256(b).hexdigest(),False)
 def inspect(self,e):
  try:
   if type(e) is not HeldoutRepairEvidence or e.release_authorized or hashlib.sha256(e.report).hexdigest()!=e.sha256 or not hmac.compare_digest(self._mac(e.report),e.mac):return None
   r=json.loads(e.report.decode('ascii'))
   if r.get('policy_sha256')!=self.policy_sha256 or r.get('corpus')!='heldout' or r.get('status') not in ('PASS','FAIL','BLOCKED') or r.get('release_authorized') is not False:return None
   return r
  except (TypeError,UnicodeError,json.JSONDecodeError):return None
