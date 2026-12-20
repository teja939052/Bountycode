"""Intelligence-augmented trusted diagnosis.

Composes authenticated Batch 024 replay diagnosis with Batch 027's pinned-commit
repository graph. Direct replay evidence remains authoritative; graph context is
explicitly base-commit structural evidence and never release authority.
"""
from dataclasses import dataclass
import hashlib,hmac,json,time
from bountyops_authority import canonical
from bountyops_check_catalog import digest
from bountyops_failure_diagnosis import TrustedFailureDiagnoser,DiagnosisBundle
from bountyops_repository_intelligence import RepositoryIntelligenceEngine,RepositoryIntelligence
from bountyops_repo_verification_chain import TrustedRepositorySuite,RepositorySuiteBundle
from bountyops_repository import Repository,FilePolicy,Candidate
from bountyops_workspace import CandidateWorkspace

SCHEMA=1; VERSION="intelligence-augmented-diagnosis-v1"

@dataclass(frozen=True)
class AugmentedDiagnosisBundle:
    report:bytes; mac:str; status:str; release_authorized:bool=False

class IntelligenceAugmentedDiagnoser:
    def __init__(self,key,*,diagnoser,intelligence):
        if type(key) is not bytes or len(key)<32: raise ValueError("Augmentation key too short")
        if type(diagnoser) is not TrustedFailureDiagnoser or type(intelligence) is not RepositoryIntelligenceEngine:
            raise ValueError("Trusted diagnoser and intelligence engine required")
        self._key=key; self._diagnoser=diagnoser; self._intelligence=intelligence
        self._policy=digest(canonical({"schema":SCHEMA,"version":VERSION,
          "diagnosis_policy_sha256":diagnoser._policy,"intelligence_policy_sha256":intelligence.policy_sha256,
          "graph_source":"pinned_commit","direct_replay_authority":"higher","edits":False,"release_authority":False}))
    def _mac(self,r): return hmac.new(self._key,r,hashlib.sha256).hexdigest()

    def augment(self,repository,policy,workspace,candidate,suite,suite_bundle,diagnosis,intel,*,issued_at=None):
        if (type(repository) is not Repository or type(policy) is not FilePolicy or type(workspace) is not CandidateWorkspace
            or type(candidate) is not Candidate or type(suite) is not TrustedRepositorySuite or type(suite_bundle) is not RepositorySuiteBundle
            or type(diagnosis) is not DiagnosisBundle or type(intel) is not RepositoryIntelligence):
            raise ValueError("Trusted augmentation inputs required")
        stamp=int(time.time()) if issued_at is None else issued_at
        if type(stamp) is not int or stamp<0: raise ValueError("Invalid augmentation time")
        dr=self._diagnoser.inspect(workspace,candidate,suite,suite_bundle,diagnosis,now=stamp)
        ir=self._intelligence.inspect(intel,commit=workspace.receipt.commit,policy=policy)
        status="BLOCKED"; reason="untrusted_input"; ranked=[]; context=[]; seeds=[]
        if dr is not None and ir is not None:
            if dr["status"]=="NO_FAILURE": status,reason="NO_FAILURE","trusted_diagnosis_has_no_failure"
            elif dr["status"]!="DIAGNOSED": status,reason="BLOCKED","diagnosis_not_augmentable"
            else:
                known={f"{s['module']}:{s['name']}" for s in ir["symbols"]}
                seeds=sorted({f"{h['module']}:{h['symbol']}" for h in dr["hypotheses"] if f"{h['module']}:{h['symbol']}" in known})
                base={(h["module"],h["symbol"]):[h["score"],set(h["reasons"]+["direct authenticated diagnostic replay"])] for h in dr["hypotheses"]}
                if seeds:
                    impact=self._intelligence.impact(intel,commit=workspace.receipt.commit,policy=policy,seeds=tuple(seeds))
                    context=impact["context"]
                    for item in context:
                        sym=item["symbol"]
                        if ":" not in sym or sym.endswith(":<module>"): continue
                        mod,name=sym.split(":",1); d=item["distance"]
                        if d==0: continue
                        score=max(20,65-15*d); k=(mod,name)
                        reason=f"pinned-commit dependency graph distance {d} from authenticated diagnostic seed"
                        if k not in base: base[k]=[score,{reason}]
                        else: base[k][0]=max(base[k][0],score); base[k][1].add(reason)
                    status,reason="AUGMENTED","authenticated_replay_plus_pinned_commit_graph"
                else:
                    status,reason="BASE_ONLY","no_diagnostic_symbol_present_in_pinned_commit_graph"
                ranked=[{"module":m,"symbol":s,"score":min(v[0],999),"reasons":sorted(v[1])}
                    for (m,s),v in sorted(base.items(),key=lambda x:(-x[1][0],x[0][0],x[0][1]))][:24]
        report=canonical({"schema":SCHEMA,"version":VERSION,"policy_sha256":self._policy,
          "diagnosis_policy_sha256":self._diagnoser._policy,"intelligence_policy_sha256":self._intelligence.policy_sha256,
          "commit":workspace.receipt.commit,"candidate_sha256":candidate.sha256,"receipt_sha256":workspace.receipt.sha256,
          "suite_sha256":suite.sha256,"suite_evidence_sha256":hashlib.sha256(suite_bundle.report).hexdigest(),
          "diagnosis_evidence_sha256":hashlib.sha256(diagnosis.report).hexdigest(),"intelligence_sha256":intel.sha256,
          "issued_at":stamp,"graph_source":"pinned_commit","seeds":seeds,"context":context,"hypotheses":ranked,
          "status":status,"reason":reason,"release_authorized":False})
        return AugmentedDiagnosisBundle(report,self._mac(report),status,False)

    def inspect(self,policy,workspace,candidate,suite,suite_bundle,diagnosis,intel,bundle,*,now=None):
        try:
            if type(policy) is not FilePolicy or type(bundle) is not AugmentedDiagnosisBundle or bundle.release_authorized or not hmac.compare_digest(self._mac(bundle.report),bundle.mac): raise ValueError
            r=json.loads(bundle.report.decode("ascii")); current=int(time.time()) if now is None else now
            if (r["schema"]!=SCHEMA or r["version"]!=VERSION or r["policy_sha256"]!=self._policy
              or r["diagnosis_policy_sha256"]!=self._diagnoser._policy or r["intelligence_policy_sha256"]!=self._intelligence.policy_sha256
              or r["commit"]!=workspace.receipt.commit or r["candidate_sha256"]!=candidate.sha256 or r["receipt_sha256"]!=workspace.receipt.sha256
              or r["suite_sha256"]!=suite.sha256 or r["suite_evidence_sha256"]!=hashlib.sha256(suite_bundle.report).hexdigest()
              or r["diagnosis_evidence_sha256"]!=hashlib.sha256(diagnosis.report).hexdigest() or r["intelligence_sha256"]!=intel.sha256
              or r["status"]!=bundle.status or r["graph_source"]!="pinned_commit" or r["release_authorized"] is not False
              or type(current) is not int or type(r["issued_at"]) is not int or not 0<=current-r["issued_at"]<=900
              or workspace.verify().status!="WORKSPACE_INTACT" or self._intelligence.inspect(intel,commit=workspace.receipt.commit,policy=policy) is None):
                raise ValueError
            if r["status"] not in {"AUGMENTED","BASE_ONLY","NO_FAILURE","BLOCKED"}: raise ValueError
            return r
        except (ValueError,TypeError,KeyError,AttributeError,UnicodeError,json.JSONDecodeError): return None
