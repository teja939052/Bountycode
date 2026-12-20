"""Closed, evidence-bound autonomous repair decision loop (Ultimate 026)."""
from dataclasses import dataclass
import hashlib,hmac,json,time
from bountyops_authority import canonical
from bountyops_check_catalog import digest
from bountyops_repair_proposal import BoundedRepairProposer,RepairProposalBundle
from bountyops_repo_verification_chain import TrustedRepositorySuite,TrustedRepositoryVerificationChain,RepositorySuiteBundle
from bountyops_repository import Candidate,FilePolicy,Repository
from bountyops_workspace import CandidateWorkspace

SCHEMA=1; VERSION="autonomous-repair-loop-v1"; MAX_AGE=900
@dataclass(frozen=True)
class RepairDecisionBundle:
    report:bytes; mac:str; status:str; verification:RepositorySuiteBundle|None; release_authorized:bool=False

class AutonomousRepairLoop:
    def __init__(self,key,*,proposer,chain,max_attempts=2):
        if type(key) is not bytes or len(key)<32: raise ValueError("Repair loop key too short")
        if type(proposer) is not BoundedRepairProposer or type(chain) is not TrustedRepositoryVerificationChain: raise ValueError("Trusted proposer and verifier required")
        if proposer._diagnoser._chain is not chain: raise ValueError("Proposer diagnosis and verifier must share authority chain")
        if type(max_attempts) is not int or not 1<=max_attempts<=4: raise ValueError("Invalid retry bound")
        self._key=key; self._proposer=proposer; self._chain=chain; self.max_attempts=max_attempts
        self._policy=digest(canonical({"schema":SCHEMA,"version":VERSION,"proposal_policy_sha256":proposer._policy,
            "verification_policy_sha256":chain._policy,"max_attempts":max_attempts,"fresh_workspace":True,
            "acceptance":"independent_suite_pass_only","release_authority":False}))
    def _mac(self,r): return hmac.new(self._key,r,hashlib.sha256).hexdigest()
    @staticmethod
    def _proposal_policy(report,diagnosis_report,suite):
        module_paths={}
        for plan in suite.plans:
            for m in plan.modules: module_paths.setdefault(m.module,m.path)
        paths=tuple(sorted({module_paths[h["module"]] for h in diagnosis_report["hypotheses"] if h["symbol"]!="<module>" and h["module"] in module_paths}))
        if not paths: raise ValueError("No diagnosis-bound repair paths")
        return FilePolicy(paths,max_changes=min(4,len(paths)),max_blob_bytes=32768,max_replacement_bytes=65536,max_changed_lines=200)
    def verify_proposal(self,repository,source_workspace,source_candidate,suite,source_suite,diagnosis,proposal,workspace_parent,*,attempt=1,issued_at=None):
        stamp=int(time.time()) if issued_at is None else issued_at
        if (type(repository) is not Repository or type(source_workspace) is not CandidateWorkspace or type(source_candidate) is not Candidate
            or type(suite) is not TrustedRepositorySuite or type(source_suite) is not RepositorySuiteBundle or type(proposal) is not RepairProposalBundle
            or type(attempt) is not int or not 1<=attempt<=self.max_attempts or type(stamp) is not int or stamp<0): raise ValueError("Invalid repair-loop inputs")
        pr=self._proposer.inspect(source_workspace,source_candidate,suite,source_suite,diagnosis,proposal,now=stamp)
        if pr is None: return self._decision("BLOCKED","proposal_evidence_untrusted",proposal,suite,attempt,stamp,None,None)
        dr=self._proposer._diagnoser.inspect(source_workspace,source_candidate,suite,source_suite,diagnosis,now=stamp)
        if dr is None or dr["status"]!="DIAGNOSED": return self._decision("BLOCKED","diagnosis_evidence_untrusted",proposal,suite,attempt,stamp,None,None)
        policy=self._proposal_policy(pr,dr,suite)
        if policy.sha256!=pr["repair_policy_sha256"]: return self._decision("BLOCKED","proposal_policy_mismatch",proposal,suite,attempt,stamp,None,None)
        verification=None; receipt=None
        try:
            with CandidateWorkspace(repository,pr["commit"],policy,proposal.candidate,workspace_parent) as repair_ws:
                receipt=repair_ws.receipt.sha256
                verification=self._chain.execute(repair_ws,proposal.candidate,suite,issued_at=stamp)
                vr=self._chain.inspect(repair_ws,proposal.candidate,suite,verification,now=stamp)
                if vr is None: status,reason="BLOCKED","verification_evidence_untrusted"
                elif vr["status"]=="PASS": status,reason="ACCEPTED","independent_verification_passed"
                elif vr["status"]=="FAIL": status,reason="REJECTED","independent_verification_failed"
                else: status,reason="BLOCKED","independent_verification_"+vr["status"].lower()
        except (ValueError,TypeError,KeyError,AttributeError):
            status,reason="BLOCKED","repair_workspace_or_verification_failed"
        return self._decision(status,reason,proposal,suite,attempt,stamp,receipt,verification)
    def _decision(self,status,reason,proposal,suite,attempt,stamp,receipt,verification):
        vsha=None if verification is None else hashlib.sha256(verification.report).hexdigest()
        vmac=None if verification is None else verification.mac
        report=canonical({"schema":SCHEMA,"version":VERSION,"policy_sha256":self._policy,
            "proposal_policy_sha256":self._proposer._policy,"verification_policy_sha256":self._chain._policy,
            "proposal_report_sha256":hashlib.sha256(proposal.report).hexdigest(),"candidate_sha256":proposal.candidate.sha256,
            "suite_sha256":suite.sha256,"repair_receipt_sha256":receipt,"verification_report_sha256":vsha,
            "verification_mac_sha256":None if vmac is None else hashlib.sha256(vmac.encode()).hexdigest(),
            "attempt":attempt,"max_attempts":self.max_attempts,"retry_allowed":status=="REJECTED" and attempt<self.max_attempts,
            "issued_at":stamp,"status":status,"reason":reason,"release_authorized":False})
        return RepairDecisionBundle(report,self._mac(report),status,verification,False)
    def inspect(self,proposal,suite,bundle,*,now=None):
        try:
            if type(bundle) is not RepairDecisionBundle or bundle.release_authorized or not hmac.compare_digest(self._mac(bundle.report),bundle.mac): raise ValueError
            r=json.loads(bundle.report.decode("ascii")); current=int(time.time()) if now is None else now
            fields={"schema","version","policy_sha256","proposal_policy_sha256","verification_policy_sha256","proposal_report_sha256","candidate_sha256","suite_sha256","repair_receipt_sha256","verification_report_sha256","verification_mac_sha256","attempt","max_attempts","retry_allowed","issued_at","status","reason","release_authorized"}
            if (type(r) is not dict or set(r)!=fields or r["schema"]!=SCHEMA or r["version"]!=VERSION or r["policy_sha256"]!=self._policy
                or r["proposal_policy_sha256"]!=self._proposer._policy or r["verification_policy_sha256"]!=self._chain._policy
                or r["proposal_report_sha256"]!=hashlib.sha256(proposal.report).hexdigest() or r["candidate_sha256"]!=proposal.candidate.sha256
                or r["suite_sha256"]!=suite.sha256 or r["status"]!=bundle.status or r["max_attempts"]!=self.max_attempts
                or r["release_authorized"] is not False or type(current) is not int or type(r["issued_at"]) is not int or not 0<=current-r["issued_at"]<=MAX_AGE): raise ValueError
            if r["status"] not in {"ACCEPTED","REJECTED","BLOCKED"}: raise ValueError
            if r["retry_allowed"] is not (r["status"]=="REJECTED" and r["attempt"]<self.max_attempts): raise ValueError
            if r["status"] in {"ACCEPTED","REJECTED"}:
                if bundle.verification is None or r["repair_receipt_sha256"] is None: raise ValueError
                if r["verification_report_sha256"]!=hashlib.sha256(bundle.verification.report).hexdigest() or r["verification_mac_sha256"]!=hashlib.sha256(bundle.verification.mac.encode()).hexdigest(): raise ValueError
                expected="PASS" if r["status"]=="ACCEPTED" else "FAIL"
                if bundle.verification.status!=expected: raise ValueError
            return r
        except (ValueError,TypeError,KeyError,AttributeError,UnicodeError,json.JSONDecodeError): return None
