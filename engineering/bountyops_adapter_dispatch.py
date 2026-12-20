"""Trusted adapter dispatch boundary.

Batch 021 turns Batch 020 selections into execution only through controller-owned
implementations. Candidate/repository data never supplies commands, executables,
or adapter implementations. Only the already-trusted Python executor is wired;
web remains explicitly unsupported until a trusted implementation exists.
"""
from dataclasses import dataclass
import hashlib, hmac, json, time

from bountyops_authority import canonical
from bountyops_adapter_registry import CapabilitySnapshot, TrustedAdapterRegistry
from bountyops_behavior_exec import (ExecutionBundle, PythonPlan,
                                     ReceiptBoundPythonExecutor, MAX_AGE)
from bountyops_repo_test_exec import (RepositoryPythonPlan,
                                      ReceiptBoundRepositoryPythonExecutor)
from bountyops_check_catalog import digest
from bountyops_repository import Candidate
from bountyops_workspace import CandidateWorkspace

SCHEMA=1
DISPATCH_VERSION="trusted-adapter-dispatch-v1"

@dataclass(frozen=True)
class DispatchBundle:
    report: bytes
    mac: str
    status: str
    release_authorized: bool=False

class TrustedAdapterDispatcher:
    """Controller-owned selection-to-executor bridge; never release authority."""
    def __init__(self,key,*,registry,capabilities,python_executor=None,repository_python_executor=None):
        if type(key) is not bytes or len(key)<32: raise ValueError("Dispatch key too short")
        if type(registry) is not TrustedAdapterRegistry or type(capabilities) is not CapabilitySnapshot:
            raise ValueError("Trusted registry and capability snapshot required")
        if python_executor is not None and type(python_executor) is not ReceiptBoundPythonExecutor:
            raise ValueError("Trusted Python executor required")
        if repository_python_executor is not None and type(repository_python_executor) is not ReceiptBoundRepositoryPythonExecutor:
            raise ValueError("Trusted repository Python executor required")
        for executor in (python_executor, repository_python_executor):
            if executor is not None and executor._catalog.sha256 != registry.catalog.sha256:
                raise ValueError("Executor/catalog mismatch")
        self._key=key; self._registry=registry; self._capabilities=capabilities
        self._python=python_executor; self._repo_python=repository_python_executor
        self._policy=digest(canonical({
            "schema":SCHEMA,"version":DISPATCH_VERSION,
            "registry_sha256":registry.sha256,"catalog_sha256":registry.catalog.sha256,
            "capability_sha256":capabilities.sha256,
            "implementations":{"isolated-python-tests":{
                "single_file":None if python_executor is None else python_executor._policy,
                "repository_graph":None if repository_python_executor is None else repository_python_executor._policy}},
            "candidate_commands":False,"release_authority":False,
        }))
    def _mac(self,report): return hmac.new(self._key,report,hashlib.sha256).hexdigest()
    @staticmethod
    def _child_digest(bundle):
        return digest(canonical({"report_sha256":hashlib.sha256(bundle.report).hexdigest(),
            "mac":bundle.mac,"status":bundle.status,"release_authorized":bundle.release_authorized}))
    def execute(self,workspace,candidate,check_id,plan,*,issued_at=None):
        if type(workspace) is not CandidateWorkspace or type(candidate) is not Candidate or type(check_id) is not str:
            raise ValueError("Verified workspace, candidate and trusted check required")
        stamp=int(time.time()) if issued_at is None else issued_at
        if type(stamp) is not int or stamp<0: raise ValueError("Invalid evidence time")
        selection=self._registry.select(check_id,self._capabilities)
        status="BLOCKED"; reason="adapter_not_selected"; child_sha=""; child_policy=""
        if selection.status=="UNSUPPORTED": status,reason="UNSUPPORTED","trusted_capability_missing"
        elif selection.status=="BLOCKED": status,reason="BLOCKED","catalog_adapter_disabled"
        elif selection.adapter=="isolated-python-tests":
            executor=None
            if type(plan) is PythonPlan and plan.check_id==check_id:
                executor=self._python
            elif type(plan) is RepositoryPythonPlan and plan.check_id==check_id:
                executor=self._repo_python
            else:
                status,reason="BLOCKED","trusted_plan_kind_mismatch"
            if executor is None and reason!="trusted_plan_kind_mismatch":
                status,reason="UNSUPPORTED","trusted_implementation_missing"
            elif executor is not None:
                child_policy=executor._policy
                try:
                    child=executor.execute(workspace,candidate,plan,issued_at=stamp)
                    authenticated=executor.inspect(workspace,candidate,plan,child,now=stamp)
                    if type(child) is not ExecutionBundle or authenticated is None: raise ValueError("Unauthenticated child")
                    status=authenticated["status"]
                    reason="trusted_child_"+status.lower()
                    child_sha=self._child_digest(child)
                except (ValueError,TypeError,KeyError,AttributeError):
                    status,reason="BLOCKED","invalid_child_evidence"
        else:
            # Registered/selected is not equivalent to implemented/trusted execution.
            status,reason="UNSUPPORTED","trusted_implementation_missing"
        plan_sha=getattr(plan,"sha256","") if plan is not None else ""
        report=canonical({
            "schema":SCHEMA,"version":DISPATCH_VERSION,"policy_sha256":self._policy,
            "registry_sha256":self._registry.sha256,"catalog_sha256":self._registry.catalog.sha256,
            "capability_sha256":self._capabilities.sha256,"commit":workspace.receipt.commit,
            "candidate_sha256":candidate.sha256,"receipt_sha256":workspace.receipt.sha256,
            "check_id":check_id,"adapter":selection.adapter,"adapter_version":selection.adapter_version,
            "plan_kind":selection.plan_kind,"plan_sha256":plan_sha,"child_policy_sha256":child_policy,
            "child_evidence_sha256":child_sha,"issued_at":stamp,"status":status,"reason":reason,
            "release_authorized":False,
        })
        return DispatchBundle(report,self._mac(report),status,False)
    def inspect(self,workspace,candidate,check_id,plan,bundle,*,now=None):
        try:
            if (type(workspace) is not CandidateWorkspace or type(candidate) is not Candidate or type(check_id) is not str
                or type(bundle) is not DispatchBundle or bundle.release_authorized
                or bundle.status not in {"PASS","FAIL","BLOCKED","INFRA_ERROR","UNSUPPORTED"}
                or not hmac.compare_digest(self._mac(bundle.report),bundle.mac)):
                raise ValueError("Invalid dispatch evidence")
            r=json.loads(bundle.report.decode("ascii")); selection=self._registry.select(check_id,self._capabilities)
            fields={"schema","version","policy_sha256","registry_sha256","catalog_sha256","capability_sha256",
                "commit","candidate_sha256","receipt_sha256","check_id","adapter","adapter_version","plan_kind",
                "plan_sha256","child_policy_sha256","child_evidence_sha256","issued_at","status","reason","release_authorized"}
            current=int(time.time()) if now is None else now; plan_sha=getattr(plan,"sha256","") if plan is not None else ""
            if (type(r) is not dict or set(r)!=fields or r["schema"]!=SCHEMA or r["version"]!=DISPATCH_VERSION
                or r["policy_sha256"]!=self._policy or r["registry_sha256"]!=self._registry.sha256
                or r["catalog_sha256"]!=self._registry.catalog.sha256 or r["capability_sha256"]!=self._capabilities.sha256
                or r["commit"]!=workspace.receipt.commit or r["candidate_sha256"]!=candidate.sha256
                or r["receipt_sha256"]!=workspace.receipt.sha256 or r["check_id"]!=check_id
                or r["adapter"]!=selection.adapter or r["adapter_version"]!=selection.adapter_version
                or r["plan_kind"]!=selection.plan_kind or r["plan_sha256"]!=plan_sha or r["status"]!=bundle.status
                or r["release_authorized"] is not False or type(current) is not int or type(r["issued_at"]) is not int
                or not 0<=current-r["issued_at"]<=MAX_AGE or workspace.verify().status!="WORKSPACE_INTACT"):
                raise ValueError("Dispatch evidence identity mismatch")
            reasons={"adapter_not_selected","trusted_capability_missing","catalog_adapter_disabled","trusted_plan_kind_mismatch",
                "trusted_implementation_missing","trusted_child_pass","trusted_child_fail","trusted_child_blocked",
                "trusted_child_infra_error","invalid_child_evidence"}
            if r["reason"] not in reasons: raise ValueError("Invalid dispatch reason")
            if r["status"] in {"PASS","FAIL","INFRA_ERROR"}:
                if not r["child_evidence_sha256"] or not r["child_policy_sha256"]: raise ValueError("Missing child evidence")
            return r
        except (ValueError,TypeError,KeyError,AttributeError,UnicodeError,json.JSONDecodeError): return None
    def evaluate(self,workspace,candidate,check_id,plan,bundle,*,now=None):
        r=self.inspect(workspace,candidate,check_id,plan,bundle,now=now)
        return r["status"] if r is not None else "BLOCKED"
