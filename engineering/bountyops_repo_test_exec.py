"""Receipt-bound multi-file repository Python function verification.

Trusted plans select modules/functions/JSON arguments. Expected JSON remains
controller-only. Candidate modules are read through verified receipts and
loaded in-memory inside CandidateSandbox: no checkout mount, shell, pytest,
lifecycle command, network, or release authority is introduced.
"""
from dataclasses import dataclass
import base64, hashlib, hmac, json, re, time
from bountyops_authority import canonical
from bountyops_behavior_exec import ExecutionBundle, MAX_AGE, HEX64
from bountyops_check_catalog import TrustedCheckCatalog, digest
from bountyops_repository import Candidate, sha
from bountyops_sandbox import CandidateSandbox, SandboxResult
from bountyops_workspace import CandidateWorkspace, WorkspaceError

SCHEMA=1; VERSION="python-repository-functions-v2"
EXCEPTION_TYPES=frozenset({"ValueError","TypeError","KeyError","IndexError","ZeroDivisionError","RuntimeError","OverflowError"})
MAX_MODULES=8; MAX_CASES=32; MAX_JSON=16384; MAX_WRAPPER=32768
PATH=re.compile(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*\.py$")
NAME=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}$")
MODULE=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}(?:\.[A-Za-z_][A-Za-z0-9_]{0,63})*$")

def _json(data):
    if type(data) is not bytes or not 0<len(data)<=MAX_JSON: raise ValueError("Invalid trusted JSON")
    try: value=json.loads(data.decode("utf-8"))
    except (UnicodeError,json.JSONDecodeError) as exc: raise ValueError("Invalid trusted JSON") from exc
    if canonical(value)!=data: raise ValueError("Trusted JSON must be canonical")
    return value

@dataclass(frozen=True)
class RepositoryModule:
    module:str; path:str
    def __post_init__(self):
        if (type(self.module) is not str or not MODULE.fullmatch(self.module) or type(self.path) is not str
            or not PATH.fullmatch(self.path) or any(x in {".",".."} or x.startswith(".") for x in self.path.split("/"))):
            raise ValueError("Invalid trusted repository module")

@dataclass(frozen=True)
class FunctionCase:
    module:str; function:str; args_json:bytes; expected_json:bytes
    outcome_mode:str="return"
    def __post_init__(self):
        if type(self.module) is not str or not MODULE.fullmatch(self.module) or type(self.function) is not str or not NAME.fullmatch(self.function):
            raise ValueError("Invalid trusted function case")
        if type(_json(self.args_json)) is not list: raise ValueError("Function arguments must be a JSON array")
        expected=_json(self.expected_json)
        if self.outcome_mode not in ("return","exception") or (self.outcome_mode=="exception" and (type(expected) is not str or expected not in EXCEPTION_TYPES)):
            raise ValueError("Invalid trusted outcome contract")

@dataclass(frozen=True)
class RepositoryPythonPlan:
    check_id:str; modules:tuple; cases:tuple
    def __post_init__(self):
        names={x.module for x in self.modules} if type(self.modules) is tuple else set()
        if (self.check_id!="behavior.python.tests" or type(self.modules) is not tuple or not 1<=len(self.modules)<=MAX_MODULES
            or any(type(x) is not RepositoryModule for x in self.modules) or len(names)!=len(self.modules)
            or len({x.path for x in self.modules})!=len(self.modules) or tuple(sorted(self.modules,key=lambda x:x.module))!=self.modules
            or type(self.cases) is not tuple or not 1<=len(self.cases)<=MAX_CASES or any(type(x) is not FunctionCase for x in self.cases)
            or any(x.module not in names for x in self.cases)):
            raise ValueError("Invalid trusted repository Python plan")
    @property
    def sha256(self):
        return digest(canonical({"schema":SCHEMA,"check_id":self.check_id,
            "modules":[{"module":x.module,"path":x.path} for x in self.modules],
            "cases":[{"module":x.module,"function":x.function,"args_sha256":sha(x.args_json),"expected_sha256":sha(x.expected_json),**({"outcome_mode":x.outcome_mode} if x.outcome_mode!="return" else {})} for x in self.cases]}))

def _wrapper(sources,case):
    payload={name:base64.b64encode(data).decode("ascii") for name,data in sources.items()}
    args=base64.b64encode(case.args_json).decode("ascii")
    prefix="""import base64,importlib.abc,importlib.util,json,sys\n_S=%r\nclass _F(importlib.abc.MetaPathFinder,importlib.abc.Loader):\n def find_spec(self,fullname,path=None,target=None): return importlib.util.spec_from_loader(fullname,self) if fullname in _S else None\n def create_module(self,spec): return None\n def exec_module(self,module):\n  raw=base64.b64decode(_S[module.__name__]); exec(compile(raw,module.__name__.replace('.','/')+'.py','exec'),module.__dict__)\nsys.meta_path.insert(0,_F())\n_a=json.loads(base64.b64decode(%r).decode('utf-8'))\n_m=__import__(%r,fromlist=['*']); _f=getattr(_m,%r)\n"""%(payload,args,case.module,case.function)
    if case.outcome_mode=="return":return prefix+"_r=_f(*_a)\nsys.stdout.write(json.dumps(_r,sort_keys=True,separators=(',',':'),ensure_ascii=True)+'\\n')\n"
    # Snapshot real builtin exception identities before loading candidate modules.
    # No expected exception identity or value is included in the wrapper.
    prefix=prefix.replace("import base64,importlib.abc,importlib.util,json,sys\n","import base64,importlib.abc,importlib.util,json,sys,builtins\n_E=Exception\n_T=type\n_types={getattr(builtins,n):n for n in "+repr(tuple(sorted(EXCEPTION_TYPES)))+"}\n")
    return prefix+"""try:
 _f(*_a)
except _E as _e:
 _r={'kind':'raised','type':_types.get(_T(_e),'other')}
else:
 _r={'kind':'returned'}
sys.stdout.write(json.dumps(_r,sort_keys=True,separators=(',',':'),ensure_ascii=True)+'\\n')
"""

def _expected_stdout(case):
    if case.outcome_mode=="return":return case.expected_json+b"\n"
    return canonical({"kind":"raised","type":_json(case.expected_json)})+b"\n"


class ReceiptBoundRepositoryPythonExecutor:
    def __init__(self,key,*,catalog=None,sandbox=None):
        if type(key) is not bytes or len(key)<32: raise ValueError("Execution key too short")
        self._key=key; self._catalog=TrustedCheckCatalog() if catalog is None else catalog; self._sandbox=CandidateSandbox(enabled=False) if sandbox is None else sandbox
        if type(self._catalog) is not TrustedCheckCatalog or type(self._sandbox) is not CandidateSandbox: raise ValueError("Trusted catalog and sandbox required")
        self._policy=digest(canonical({"schema":SCHEMA,"version":VERSION,"catalog_sha256":self._catalog.sha256,"check_id":"behavior.python.tests","adapter":"isolated-python-tests","repository_mode":"receipt_in_memory_modules","assertion_location":"trusted_controller","candidate_commands":False,"filesystem_mount":False,"release_authority":False}))
    def _mac(self,r): return hmac.new(self._key,r,hashlib.sha256).hexdigest()
    def execute(self,workspace,candidate,plan,*,issued_at=None):
        if type(workspace) is not CandidateWorkspace or type(candidate) is not Candidate or type(plan) is not RepositoryPythonPlan: raise ValueError("Verified workspace, candidate and trusted plan required")
        stamp=int(time.time()) if issued_at is None else issued_at
        if type(stamp) is not int or stamp<0: raise ValueError("Invalid evidence time")
        d=self._catalog.definition(plan.check_id)
        if d.scope!="behavioral" or d.adapter!="isolated-python-tests": raise ValueError("Plan/catalog mismatch")
        status,reason="BLOCKED","adapter_disabled"; records=[]; modules=[]
        if d.enabled and workspace.verify().status=="WORKSPACE_INTACT" and workspace.receipt.candidate_sha256==candidate.sha256:
            try:
                sources={}
                for item in plan.modules:
                    data=workspace.read_verified(item.path); data.decode("utf-8")
                    receipt=next((x for x in workspace.receipt.files if x.path==item.path),None)
                    if receipt is None or receipt.sha256!=sha(data): raise WorkspaceError("Module receipt mismatch")
                    sources[item.module]=data; modules.append({"module":item.module,"path":item.path,"sha256":sha(data)})
                status,reason="PASS","all_trusted_function_cases_passed"
                for i,case in enumerate(plan.cases):
                    wrapped=_wrapper(sources,case)
                    if len(wrapped.encode())>MAX_WRAPPER: status,reason="BLOCKED","repository_graph_exceeds_sandbox_budget"; break
                    result=self._sandbox.run(wrapped)
                    if type(result) is not SandboxResult: status,reason="INFRA_ERROR","invalid_sandbox_result"; break
                    detail=digest(canonical({"case":i,"sandbox_status":result.status,"returncode":result.returncode,"stdout_sha256":sha(result.stdout),"stderr_sha256":sha(result.stderr),"wrapper_sha256":sha(wrapped.encode())}))
                    cs="PASS"
                    if result.status in {"BLOCKED","UNAVAILABLE","TIMED_OUT","OUTPUT_LIMIT"}: cs="BLOCKED"
                    elif result.status!="EXECUTED" or result.returncode!=0 or result.stderr or result.stdout!=_expected_stdout(case): cs="FAIL"
                    records.append({"index":i,"status":cs,"detail_sha256":detail})
                    if cs!="PASS": status="BLOCKED" if cs=="BLOCKED" else "FAIL"; reason="sandbox_execution_unavailable" if cs=="BLOCKED" else "trusted_function_case_failed"; break
            except (WorkspaceError,UnicodeError,ValueError,StopIteration): status,reason="BLOCKED","workspace_module_unavailable"
        elif d.enabled: reason="workspace_or_candidate_identity_invalid"
        if workspace.verify().status!="WORKSPACE_INTACT": status,reason="BLOCKED","workspace_integrity_changed"
        report=canonical({"schema":SCHEMA,"version":VERSION,"policy_sha256":self._policy,"catalog_sha256":self._catalog.sha256,"commit":workspace.receipt.commit,"candidate_sha256":candidate.sha256,"receipt_sha256":workspace.receipt.sha256,"plan_sha256":plan.sha256,"modules":modules,"issued_at":stamp,"cases":records,"status":status,"reason":reason,"release_authorized":False})
        return ExecutionBundle(report,self._mac(report),status,False)
    def inspect(self,workspace,candidate,plan,bundle,*,now=None):
        try:
            if type(workspace) is not CandidateWorkspace or type(candidate) is not Candidate or type(plan) is not RepositoryPythonPlan or type(bundle) is not ExecutionBundle or bundle.release_authorized or not hmac.compare_digest(self._mac(bundle.report),bundle.mac): raise ValueError
            r=json.loads(bundle.report.decode("ascii")); current=int(time.time()) if now is None else now
            fields={"schema","version","policy_sha256","catalog_sha256","commit","candidate_sha256","receipt_sha256","plan_sha256","modules","issued_at","cases","status","reason","release_authorized"}
            if type(r) is not dict or set(r)!=fields or r["schema"]!=SCHEMA or r["version"]!=VERSION or r["policy_sha256"]!=self._policy or r["catalog_sha256"]!=self._catalog.sha256 or r["commit"]!=workspace.receipt.commit or r["candidate_sha256"]!=candidate.sha256 or r["receipt_sha256"]!=workspace.receipt.sha256 or r["plan_sha256"]!=plan.sha256 or r["status"]!=bundle.status or r["release_authorized"] is not False or type(current) is not int or type(r["issued_at"]) is not int or not 0<=current-r["issued_at"]<=MAX_AGE or workspace.verify().status!="WORKSPACE_INTACT": raise ValueError
            expected=[]
            for item in plan.modules:
                receipt=next((x for x in workspace.receipt.files if x.path==item.path),None)
                if receipt is None: raise ValueError
                expected.append({"module":item.module,"path":item.path,"sha256":receipt.sha256})
            if r["modules"] not in ([],expected): raise ValueError
            if any(type(x) is not dict or set(x)!={"module","path","sha256"} or not HEX64.fullmatch(x["sha256"] or "") for x in r["modules"]): raise ValueError
            cases=r["cases"]
            if type(cases) is not list or len(cases)>len(plan.cases): raise ValueError
            for i,x in enumerate(cases):
                if type(x) is not dict or set(x)!={"index","status","detail_sha256"} or x["index"]!=i or x["status"] not in {"PASS","FAIL","BLOCKED"} or not HEX64.fullmatch(x["detail_sha256"] or ""): raise ValueError
            if r["status"]=="PASS" and (r["modules"]!=expected or len(cases)!=len(plan.cases) or any(x["status"]!="PASS" for x in cases)): raise ValueError
            if r["reason"] not in {"adapter_disabled","all_trusted_function_cases_passed","repository_graph_exceeds_sandbox_budget","invalid_sandbox_result","sandbox_execution_unavailable","trusted_function_case_failed","workspace_module_unavailable","workspace_or_candidate_identity_invalid","workspace_integrity_changed"}: raise ValueError
            return r
        except (ValueError,TypeError,KeyError,AttributeError,UnicodeError,json.JSONDecodeError): return None
    def evaluate(self,workspace,candidate,plan,bundle,*,now=None):
        r=self.inspect(workspace,candidate,plan,bundle,now=now); return r["status"] if r is not None else "BLOCKED"
