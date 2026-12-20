"""BountyOps bounded repair proposals.

Batch 025 converts trusted Batch 024 diagnosis evidence plus untrusted replacement
text into a signed, diagnosis-scoped repair proposal and ordinary Candidate.
It never executes, verifies, accepts, retries, or authorizes a repair.
"""
from dataclasses import dataclass
import ast, hashlib, hmac, json, time

from bountyops_authority import canonical
from bountyops_check_catalog import digest
from bountyops_failure_diagnosis import DiagnosisBundle, TrustedFailureDiagnoser
from bountyops_repository import Candidate, FilePolicy, Repository
from bountyops_repo_verification_chain import RepositorySuiteBundle, TrustedRepositorySuite
from bountyops_workspace import CandidateWorkspace

SCHEMA=1
VERSION="bounded-repair-proposal-v1"
MAX_AGE=900

@dataclass(frozen=True)
class RepairProposalBundle:
    report:bytes
    mac:str
    candidate:Candidate
    status:str
    release_authorized:bool=False

class BoundedRepairProposer:
    def __init__(self,key,*,diagnoser):
        if type(key) is not bytes or len(key)<32: raise ValueError("Repair proposal key too short")
        if type(diagnoser) is not TrustedFailureDiagnoser: raise ValueError("Trusted diagnoser required")
        self._key=key; self._diagnoser=diagnoser
        self._policy=digest(canonical({"schema":SCHEMA,"version":VERSION,
            "diagnosis_policy_sha256":diagnoser._policy,"replacement_source":"untrusted",
            "scope":"diagnosis_supported_symbols","candidate_builder":"repository-v1",
            "verification":False,"acceptance":False,"retry":False,"release_authority":False}))
    def _mac(self,r): return hmac.new(self._key,r,hashlib.sha256).hexdigest()

    @staticmethod
    def _symbol_span(text,symbol):
        try: tree=ast.parse(text)
        except SyntaxError: return None
        matches=[n for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) and n.name==symbol]
        if len(matches)!=1: return None
        n=matches[0]
        if not hasattr(n,"end_lineno"): return None
        return (n.lineno,n.end_lineno)

    def propose(self,repository,workspace,candidate,suite,suite_bundle,diagnosis,replacement_draft,*,issued_at=None):
        stamp=int(time.time()) if issued_at is None else issued_at
        if (type(repository) is not Repository or type(workspace) is not CandidateWorkspace or type(candidate) is not Candidate
            or type(suite) is not TrustedRepositorySuite or type(suite_bundle) is not RepositorySuiteBundle
            or type(diagnosis) is not DiagnosisBundle or type(replacement_draft) is not bytes or type(stamp) is not int or stamp<0):
            raise ValueError("Trusted repair inputs required")
        dr=self._diagnoser.inspect(workspace,candidate,suite,suite_bundle,diagnosis,now=stamp)
        if dr is None or dr["status"]!="DIAGNOSED":
            raise ValueError("Current trusted diagnosis required")
        try: raw=json.loads(replacement_draft.decode("utf-8"))
        except (UnicodeError,json.JSONDecodeError) as e: raise ValueError("Invalid repair draft") from e
        if type(raw) is not dict or set(raw)!={"schema","changes"} or raw["schema"]!=1 or type(raw["changes"]) is not list or not raw["changes"]:
            raise ValueError("Invalid repair draft")
        allowed={}
        for h in dr["hypotheses"]:
            if type(h) is not dict or set(h)!={"module","symbol","score","reasons"}: raise ValueError("Malformed diagnosis")
            if h["symbol"]!="<module>": allowed.setdefault(h["module"],set()).add(h["symbol"])
        module_paths={}
        for plan in suite.plans:
            for m in plan.modules: module_paths.setdefault(m.module,m.path)
        diagnosed_paths={module_paths[m] for m in allowed if m in module_paths}
        if not diagnosed_paths: raise ValueError("Diagnosis has no bounded repairable symbol")
        policy=FilePolicy(tuple(sorted(diagnosed_paths)),max_changes=min(4,len(diagnosed_paths)),
            max_blob_bytes=32768,max_replacement_bytes=65536,max_changed_lines=200)
        snapshot=repository.inspect(workspace.receipt.commit,policy)
        files={f.path:f for f in snapshot.files}
        bounded=[]
        for item in raw["changes"]:
            if type(item) is not dict or set(item)!={"path","before_sha256","replacement"}: raise ValueError("Invalid repair change")
            path=item["path"]
            if path not in diagnosed_paths or path not in files or item["before_sha256"]!=files[path].sha256 or type(item["replacement"]) is not str:
                raise ValueError("Repair escapes diagnosed file or stale base")
            module=next((m for m,p in module_paths.items() if p==path and m in allowed),None)
            if module is None: raise ValueError("Repair path is not diagnosis-bound")
            old=files[path].content.decode("utf-8"); new=item["replacement"]
            if old==new: raise ValueError("No-op repair")
            old_tree=ast.parse(old); new_tree=ast.parse(new)
            changed_symbols=[]
            for sym in sorted(allowed[module]):
                a=self._symbol_span(old,sym); b=self._symbol_span(new,sym)
                if a is None or b is None: continue
                old_seg="\n".join(old.splitlines()[a[0]-1:a[1]])
                new_seg="\n".join(new.splitlines()[b[0]-1:b[1]])
                if old_seg!=new_seg: changed_symbols.append(sym)
            if not changed_symbols: raise ValueError("Repair does not modify a diagnosed symbol")
            # Outside diagnosed top-level symbols must remain AST-identical.
            def outside(tree):
                vals=[]
                for n in tree.body:
                    name=getattr(n,"name",None)
                    if name in allowed[module]: continue
                    vals.append(ast.dump(n,include_attributes=False))
                return vals
            if outside(old_tree)!=outside(new_tree): raise ValueError("Repair modifies code outside diagnosed symbols")
            bounded.append({"path":path,"before_sha256":item["before_sha256"],"replacement":new,
                "diagnosed_symbols":changed_symbols})
        if len({x["path"] for x in bounded})!=len(bounded): raise ValueError("Duplicate repair path")
        candidate_draft=canonical({"schema":1,"changes":[{"path":x["path"],"before_sha256":x["before_sha256"],"replacement":x["replacement"]} for x in bounded]})
        proposed=repository.create(workspace.receipt.commit,policy,candidate_draft)
        report=canonical({"schema":SCHEMA,"version":VERSION,"policy_sha256":self._policy,
            "diagnosis_policy_sha256":self._diagnoser._policy,"diagnosis_report_sha256":hashlib.sha256(diagnosis.report).hexdigest(),
            "commit":workspace.receipt.commit,"source_candidate_sha256":candidate.sha256,"source_receipt_sha256":workspace.receipt.sha256,
            "suite_sha256":suite.sha256,"suite_evidence_sha256":hashlib.sha256(suite_bundle.report).hexdigest(),
            "repair_policy_sha256":policy.sha256,"proposed_candidate_sha256":proposed.sha256,
            "changes":[{"path":x["path"],"diagnosed_symbols":x["diagnosed_symbols"],
                        "replacement_sha256":hashlib.sha256(x["replacement"].encode()).hexdigest()} for x in bounded],
            "issued_at":stamp,"status":"PROPOSED","verified":False,"accepted":False,"release_authorized":False})
        return RepairProposalBundle(report,self._mac(report),proposed,"PROPOSED",False)

    def inspect(self,workspace,source_candidate,suite,suite_bundle,diagnosis,bundle,*,now=None):
        try:
            if type(bundle) is not RepairProposalBundle or bundle.release_authorized or bundle.status!="PROPOSED" or not hmac.compare_digest(self._mac(bundle.report),bundle.mac): raise ValueError
            current=int(time.time()) if now is None else now
            dr=self._diagnoser.inspect(workspace,source_candidate,suite,suite_bundle,diagnosis,now=current)
            r=json.loads(bundle.report.decode("ascii"))
            fields={"schema","version","policy_sha256","diagnosis_policy_sha256","diagnosis_report_sha256","commit","source_candidate_sha256","source_receipt_sha256","suite_sha256","suite_evidence_sha256","repair_policy_sha256","proposed_candidate_sha256","changes","issued_at","status","verified","accepted","release_authorized"}
            if (dr is None or dr["status"]!="DIAGNOSED" or type(r) is not dict or set(r)!=fields or r["schema"]!=SCHEMA or r["version"]!=VERSION
                or r["policy_sha256"]!=self._policy or r["diagnosis_policy_sha256"]!=self._diagnoser._policy
                or r["diagnosis_report_sha256"]!=hashlib.sha256(diagnosis.report).hexdigest() or r["commit"]!=workspace.receipt.commit
                or r["source_candidate_sha256"]!=source_candidate.sha256 or r["source_receipt_sha256"]!=workspace.receipt.sha256
                or r["suite_sha256"]!=suite.sha256 or r["suite_evidence_sha256"]!=hashlib.sha256(suite_bundle.report).hexdigest()
                or r["proposed_candidate_sha256"]!=bundle.candidate.sha256 or r["status"]!="PROPOSED" or r["verified"] is not False
                or r["accepted"] is not False or r["release_authorized"] is not False or type(current) is not int or type(r["issued_at"]) is not int
                or not 0<=current-r["issued_at"]<=MAX_AGE or workspace.verify().status!="WORKSPACE_INTACT"): raise ValueError
            return r
        except (ValueError,TypeError,KeyError,AttributeError,UnicodeError,json.JSONDecodeError): return None
