"""Authenticated repository behavioral suites routed through trusted dispatch.

Batch 023 composes Batch 022 receipt-bound repository execution through the
Batch 021 dispatcher. Suite inventory is controller-owned and deterministic;
candidate/repository content cannot choose adapters, commands, or acceptance.
"""
from dataclasses import dataclass
import hashlib, hmac, json, re, time

from bountyops_authority import canonical
from bountyops_adapter_dispatch import DispatchBundle, TrustedAdapterDispatcher
from bountyops_behavior_exec import MAX_AGE
from bountyops_check_catalog import digest
from bountyops_repo_test_exec import RepositoryPythonPlan
from bountyops_repository import Candidate
from bountyops_workspace import CandidateWorkspace

SCHEMA=1
VERSION="trusted-repository-verification-chain-v1"
MAX_PLANS=32
NAME=re.compile(r"^[a-z][a-z0-9_.-]{2,63}$")
HEX64=re.compile(r"^[0-9a-f]{64}$")

@dataclass(frozen=True)
class TrustedRepositorySuite:
    suite_id:str; plans:tuple
    def __post_init__(self):
        if (type(self.suite_id) is not str or not NAME.fullmatch(self.suite_id)
            or type(self.plans) is not tuple or not 1<=len(self.plans)<=MAX_PLANS
            or any(type(x) is not RepositoryPythonPlan for x in self.plans)
            or len({x.sha256 for x in self.plans})!=len(self.plans)):
            raise ValueError("Invalid trusted repository suite")
    @property
    def sha256(self):
        return digest(canonical({"schema":SCHEMA,"version":VERSION,"suite_id":self.suite_id,
            "plans":[{"index":i,"check_id":p.check_id,"plan_sha256":p.sha256} for i,p in enumerate(self.plans)]}))

@dataclass(frozen=True)
class RepositorySuiteBundle:
    report:bytes; mac:str; status:str; release_authorized:bool=False

class TrustedRepositoryVerificationChain:
    def __init__(self,key,*,dispatcher):
        if type(key) is not bytes or len(key)<32: raise ValueError("Repository suite key too short")
        if type(dispatcher) is not TrustedAdapterDispatcher: raise ValueError("Trusted dispatcher required")
        self._key=key; self._dispatcher=dispatcher
        self._policy=digest(canonical({"schema":SCHEMA,"version":VERSION,
            "dispatch_policy_sha256":dispatcher._policy,"registry_sha256":dispatcher._registry.sha256,
            "catalog_sha256":dispatcher._registry.catalog.sha256,"selection":"controller_defined_exact_order",
            "candidate_commands":False,"release_authority":False}))
    def _mac(self,report): return hmac.new(self._key,report,hashlib.sha256).hexdigest()
    @staticmethod
    def _child_digest(bundle):
        return digest(canonical({"report_sha256":hashlib.sha256(bundle.report).hexdigest(),"mac":bundle.mac,
            "status":bundle.status,"release_authorized":bundle.release_authorized}))
    def execute(self,workspace,candidate,suite,*,issued_at=None):
        if type(workspace) is not CandidateWorkspace or type(candidate) is not Candidate or type(suite) is not TrustedRepositorySuite:
            raise ValueError("Verified workspace, candidate and trusted repository suite required")
        stamp=int(time.time()) if issued_at is None else issued_at
        if type(stamp) is not int or stamp<0: raise ValueError("Invalid evidence time")
        intact=workspace.verify().status=="WORKSPACE_INTACT" and workspace.receipt.candidate_sha256==candidate.sha256
        status="PASS" if intact else "BLOCKED"; reason="all_trusted_repository_plans_passed" if intact else "workspace_or_candidate_identity_invalid"; results=[]
        if intact:
            for i,plan in enumerate(suite.plans):
                try:
                    child=self._dispatcher.execute(workspace,candidate,plan.check_id,plan,issued_at=stamp)
                    auth=self._dispatcher.inspect(workspace,candidate,plan.check_id,plan,child,now=stamp)
                    if type(child) is not DispatchBundle or auth is None: raise ValueError
                    cs=auth["status"]
                    results.append({"index":i,"check_id":plan.check_id,"plan_sha256":plan.sha256,"status":cs,"dispatch_evidence_sha256":self._child_digest(child)})
                    if cs!="PASS":
                        status=cs if cs in {"FAIL","BLOCKED","INFRA_ERROR","UNSUPPORTED"} else "BLOCKED"
                        reason="trusted_repository_plan_"+status.lower(); break
                except (ValueError,TypeError,KeyError,AttributeError):
                    status,reason="BLOCKED","invalid_dispatch_evidence"; break
        if workspace.verify().status!="WORKSPACE_INTACT": status,reason="BLOCKED","workspace_integrity_changed"
        report=canonical({"schema":SCHEMA,"version":VERSION,"policy_sha256":self._policy,
            "dispatch_policy_sha256":self._dispatcher._policy,"registry_sha256":self._dispatcher._registry.sha256,
            "catalog_sha256":self._dispatcher._registry.catalog.sha256,"capability_sha256":self._dispatcher._capabilities.sha256,
            "commit":workspace.receipt.commit,"candidate_sha256":candidate.sha256,"receipt_sha256":workspace.receipt.sha256,
            "suite_id":suite.suite_id,"suite_sha256":suite.sha256,"issued_at":stamp,"results":results,
            "status":status,"reason":reason,"release_authorized":False})
        return RepositorySuiteBundle(report,self._mac(report),status,False)
    def inspect(self,workspace,candidate,suite,bundle,*,now=None):
        try:
            if (type(workspace) is not CandidateWorkspace or type(candidate) is not Candidate or type(suite) is not TrustedRepositorySuite
                or type(bundle) is not RepositorySuiteBundle or bundle.release_authorized
                or bundle.status not in {"PASS","FAIL","BLOCKED","INFRA_ERROR","UNSUPPORTED"}
                or not hmac.compare_digest(self._mac(bundle.report),bundle.mac)): raise ValueError
            r=json.loads(bundle.report.decode("ascii")); current=int(time.time()) if now is None else now
            fields={"schema","version","policy_sha256","dispatch_policy_sha256","registry_sha256","catalog_sha256","capability_sha256","commit","candidate_sha256","receipt_sha256","suite_id","suite_sha256","issued_at","results","status","reason","release_authorized"}
            if (type(r) is not dict or set(r)!=fields or r["schema"]!=SCHEMA or r["version"]!=VERSION or r["policy_sha256"]!=self._policy
                or r["dispatch_policy_sha256"]!=self._dispatcher._policy or r["registry_sha256"]!=self._dispatcher._registry.sha256
                or r["catalog_sha256"]!=self._dispatcher._registry.catalog.sha256 or r["capability_sha256"]!=self._dispatcher._capabilities.sha256
                or r["commit"]!=workspace.receipt.commit or r["candidate_sha256"]!=candidate.sha256 or r["receipt_sha256"]!=workspace.receipt.sha256
                or r["suite_id"]!=suite.suite_id or r["suite_sha256"]!=suite.sha256 or r["status"]!=bundle.status or r["release_authorized"] is not False
                or type(current) is not int or type(r["issued_at"]) is not int or not 0<=current-r["issued_at"]<=MAX_AGE or workspace.verify().status!="WORKSPACE_INTACT"): raise ValueError
            results=r["results"]
            if type(results) is not list or len(results)>len(suite.plans): raise ValueError
            for i,x in enumerate(results):
                p=suite.plans[i]
                if (type(x) is not dict or set(x)!={"index","check_id","plan_sha256","status","dispatch_evidence_sha256"}
                    or x["index"]!=i or x["check_id"]!=p.check_id or x["plan_sha256"]!=p.sha256
                    or x["status"] not in {"PASS","FAIL","BLOCKED","INFRA_ERROR","UNSUPPORTED"} or not HEX64.fullmatch(x["dispatch_evidence_sha256"] or "")): raise ValueError
            reasons={"all_trusted_repository_plans_passed","workspace_or_candidate_identity_invalid","trusted_repository_plan_fail","trusted_repository_plan_blocked","trusted_repository_plan_infra_error","trusted_repository_plan_unsupported","invalid_dispatch_evidence","workspace_integrity_changed"}
            if r["reason"] not in reasons: raise ValueError
            if r["status"]=="PASS" and (len(results)!=len(suite.plans) or any(x["status"]!="PASS" for x in results) or r["reason"]!="all_trusted_repository_plans_passed"): raise ValueError
            if r["status"]!="PASS" and results and r["reason"].startswith("trusted_repository_plan_") and results[-1]["status"]!=r["status"]: raise ValueError
            return r
        except (ValueError,TypeError,KeyError,AttributeError,UnicodeError,json.JSONDecodeError): return None
    def evaluate(self,workspace,candidate,suite,bundle,*,now=None):
        r=self.inspect(workspace,candidate,suite,bundle,now=now); return r["status"] if r is not None else "BLOCKED"
