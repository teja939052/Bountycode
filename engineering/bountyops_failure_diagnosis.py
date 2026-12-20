"""Trusted failure intelligence and root-cause hypothesis generation.

Batch 024 authenticates a failed Batch 023 suite, performs a trusted diagnostic
replay through the exact bound repository executor, then analyzes only
receipt-bound Python source. It is read-only and never release authority.
"""
from dataclasses import dataclass, asdict
import ast, hashlib, hmac, json, time

from bountyops_authority import canonical
from bountyops_check_catalog import digest
from bountyops_repo_test_exec import RepositoryPythonPlan, ReceiptBoundRepositoryPythonExecutor
from bountyops_repo_verification_chain import TrustedRepositorySuite, RepositorySuiteBundle, TrustedRepositoryVerificationChain
from bountyops_repository import Candidate
from bountyops_workspace import CandidateWorkspace

SCHEMA=1
VERSION="trusted-failure-diagnosis-v1"
MAX_AGE=900

@dataclass(frozen=True)
class RootCauseHypothesis:
    module:str
    symbol:str
    score:int
    reasons:tuple

@dataclass(frozen=True)
class DiagnosisBundle:
    report:bytes
    mac:str
    status:str
    release_authorized:bool=False

class TrustedFailureDiagnoser:
    def __init__(self,key,*,chain,executor):
        if type(key) is not bytes or len(key)<32: raise ValueError("Diagnosis key too short")
        if type(chain) is not TrustedRepositoryVerificationChain or type(executor) is not ReceiptBoundRepositoryPythonExecutor:
            raise ValueError("Trusted chain and repository executor required")
        bound=chain._dispatcher._repo_python
        if bound is not executor or executor._catalog.sha256!=chain._dispatcher._registry.catalog.sha256:
            raise ValueError("Diagnosis executor must be the dispatcher-bound implementation")
        self._key=key; self._chain=chain; self._executor=executor
        self._policy=digest(canonical({"schema":SCHEMA,"version":VERSION,
            "chain_policy_sha256":chain._policy,"executor_policy_sha256":executor._policy,
            "source":"receipt_bound","diagnostic_replay":True,"edits":False,
            "candidate_commands":False,"release_authority":False}))
    def _mac(self,r): return hmac.new(self._key,r,hashlib.sha256).hexdigest()

    def diagnose(self,workspace,candidate,suite,suite_bundle,*,issued_at=None):
        if type(workspace) is not CandidateWorkspace or type(candidate) is not Candidate or type(suite) is not TrustedRepositorySuite or type(suite_bundle) is not RepositorySuiteBundle:
            raise ValueError("Verified failure inputs required")
        stamp=int(time.time()) if issued_at is None else issued_at
        if type(stamp) is not int or stamp<0: raise ValueError("Invalid diagnosis time")
        trusted=self._chain.inspect(workspace,candidate,suite,suite_bundle,now=stamp)
        status="BLOCKED"; reason="suite_evidence_untrusted"; failures=[]; hypotheses=[]
        if trusted is not None:
            if trusted["status"]=="PASS":
                status,reason="NO_FAILURE","trusted_suite_passed"
            elif trusted["status"]!="FAIL":
                status,reason="BLOCKED","suite_status_not_diagnosable"
            else:
                status,reason="INSUFFICIENT_EVIDENCE","no_authenticated_case_failure"
                for pi,plan in enumerate(suite.plans):
                    child=self._executor.execute(workspace,candidate,plan,issued_at=stamp)
                    cr=self._executor.inspect(workspace,candidate,plan,child,now=stamp)
                    if cr is None:
                        status,reason="BLOCKED","diagnostic_replay_untrusted"; break
                    if cr["status"]=="FAIL":
                        failed=[x["index"] for x in cr["cases"] if x["status"]=="FAIL"]
                        if not failed and cr["cases"]: failed=[len(cr["cases"])-1]
                        for ci in failed:
                            case=plan.cases[ci]
                            failures.append({"plan_index":pi,"case_index":ci,"module":case.module,
                                "function":case.function,"args_sha256":hashlib.sha256(case.args_json).hexdigest(),
                                "expected_sha256":hashlib.sha256(case.expected_json).hexdigest(),
                                "replay_report_sha256":hashlib.sha256(child.report).hexdigest()})
                            self._rank(workspace,plan,case,hypotheses)
                if status!="BLOCKED" and failures:
                    status,reason="DIAGNOSED","source_supported_hypotheses_ranked"
        merged={}
        for h in hypotheses:
            k=(h.module,h.symbol)
            if k not in merged: merged[k]=[0,set()]
            merged[k][0]+=h.score; merged[k][1].update(h.reasons)
        ranked=tuple(RootCauseHypothesis(m,s,min(score,999),tuple(sorted(reasons)))
            for (m,s),(score,reasons) in sorted(merged.items(),key=lambda x:(-x[1][0],x[0][0],x[0][1])))[:12]
        confidence="none"
        if ranked: confidence="high" if ranked[0].score>=100 else "medium" if ranked[0].score>=70 else "low"
        report=canonical({"schema":SCHEMA,"version":VERSION,"policy_sha256":self._policy,
            "chain_policy_sha256":self._chain._policy,"executor_policy_sha256":self._executor._policy,
            "commit":workspace.receipt.commit,"candidate_sha256":candidate.sha256,"receipt_sha256":workspace.receipt.sha256,
            "suite_sha256":suite.sha256,"suite_evidence_sha256":hashlib.sha256(suite_bundle.report).hexdigest(),
            "issued_at":stamp,"failures":failures,"hypotheses":[asdict(x) for x in ranked],
            "confidence":confidence,"status":status,"reason":reason,"release_authorized":False})
        return DiagnosisBundle(report,self._mac(report),status,False)

    def _rank(self,workspace,plan,case,out):
        sources={}
        for item in plan.modules:
            try: sources[item.module]=workspace.read_verified(item.path).decode("utf-8")
            except (UnicodeError,ValueError): continue
        src=sources.get(case.module)
        if src is None: return
        try: tree=ast.parse(src)
        except SyntaxError:
            out.append(RootCauseHypothesis(case.module,"<module>",120,("receipt-bound module has syntax failure",))); return
        target=None
        for n in ast.walk(tree):
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==case.function:
                target=n; break
        if target is None:
            out.append(RootCauseHypothesis(case.module,"<module>",110,(f"failed trusted case targets missing symbol {case.function}",))); return
        out.append(RootCauseHypothesis(case.module,case.function,100,(f"failed trusted case directly exercises {case.module}.{case.function}",)))
        local={n.name:n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
        called={n.func.id for n in ast.walk(target) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)}
        for name in sorted(called & set(local)):
            out.append(RootCauseHypothesis(case.module,name,60,(f"{case.module}.{case.function} calls local symbol {name}",)))
        imports={}
        for n in tree.body:
            if isinstance(n,ast.Import):
                for a in n.names:
                    if a.name in sources: imports[a.asname or a.name.split(".")[0]]=a.name
            elif isinstance(n,ast.ImportFrom) and n.module in sources:
                for a in n.names: imports[a.asname or a.name]=n.module
        attrs={(n.value.id,n.attr) for n in ast.walk(target) if isinstance(n,ast.Attribute) and isinstance(n.value,ast.Name)}
        names={n.id for n in ast.walk(target) if isinstance(n,ast.Name)}
        for alias,mod in sorted(imports.items()):
            if alias in names or any(a==alias for a,_ in attrs):
                symbols=sorted({b for a,b in attrs if a==alias})
                if symbols:
                    for sym in symbols:
                        out.append(RootCauseHypothesis(mod,sym,75,(f"{case.module}.{case.function} calls dependency {mod}.{sym}",)))
                else:
                    out.append(RootCauseHypothesis(mod,"<module>",70,(f"{case.module}.{case.function} references dependency {mod}",)))

    def inspect(self,workspace,candidate,suite,suite_bundle,bundle,*,now=None):
        try:
            if type(bundle) is not DiagnosisBundle or bundle.release_authorized or not hmac.compare_digest(self._mac(bundle.report),bundle.mac):
                raise ValueError
            r=json.loads(bundle.report.decode("ascii")); current=int(time.time()) if now is None else now
            fields={"schema","version","policy_sha256","chain_policy_sha256","executor_policy_sha256","commit","candidate_sha256","receipt_sha256","suite_sha256","suite_evidence_sha256","issued_at","failures","hypotheses","confidence","status","reason","release_authorized"}
            if (type(r) is not dict or set(r)!=fields or r["schema"]!=SCHEMA or r["version"]!=VERSION or r["policy_sha256"]!=self._policy
                or r["chain_policy_sha256"]!=self._chain._policy or r["executor_policy_sha256"]!=self._executor._policy
                or r["commit"]!=workspace.receipt.commit or r["candidate_sha256"]!=candidate.sha256 or r["receipt_sha256"]!=workspace.receipt.sha256
                or r["suite_sha256"]!=suite.sha256 or r["suite_evidence_sha256"]!=hashlib.sha256(suite_bundle.report).hexdigest()
                or r["status"]!=bundle.status or r["release_authorized"] is not False or type(current) is not int or type(r["issued_at"]) is not int
                or not 0<=current-r["issued_at"]<=MAX_AGE or workspace.verify().status!="WORKSPACE_INTACT"):
                raise ValueError
            if r["status"] not in {"DIAGNOSED","NO_FAILURE","INSUFFICIENT_EVIDENCE","BLOCKED"}: raise ValueError
            if r["confidence"] not in {"none","low","medium","high"}: raise ValueError
            if type(r["failures"]) is not list or type(r["hypotheses"]) is not list: raise ValueError
            if r["status"]=="DIAGNOSED" and (not r["failures"] or not r["hypotheses"]): raise ValueError
            if r["status"]!="DIAGNOSED" and r["hypotheses"]: raise ValueError
            return r
        except (ValueError,TypeError,KeyError,AttributeError,UnicodeError,json.JSONDecodeError): return None
    def evaluate(self,workspace,candidate,suite,suite_bundle,bundle,*,now=None):
        r=self.inspect(workspace,candidate,suite,suite_bundle,bundle,now=now)
        return r["status"] if r is not None else "BLOCKED"
