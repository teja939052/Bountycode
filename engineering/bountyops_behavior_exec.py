"""Receipt-bound black-box Python behavioral execution.

Trusted cases are controller-owned. Candidate source is read only through the
verified workspace and executed only by CandidateSandbox. Assertions are made
outside the sandbox, so candidate output or exit status cannot directly mint
trusted evidence. This adapter intentionally supports one Python entry file and
exact stdin/stdout cases only; pytest, imports from a checkout, web tests and
candidate-selected commands remain unsupported.
"""
from dataclasses import dataclass
import base64
import hashlib
import hmac
import json
import re
import time

from bountyops_authority import canonical
from bountyops_check_catalog import TrustedCheckCatalog, digest
from bountyops_repository import Candidate, sha
from bountyops_sandbox import CandidateSandbox, SandboxResult
from bountyops_workspace import CandidateWorkspace, WorkspaceError

SCHEMA = 1
EXECUTOR_VERSION = "python-blackbox-v1"
MAX_AGE = 900
MAX_CASES = 32
MAX_INPUT = 16 * 1024
MAX_EXPECTED = 64 * 1024
HEX64 = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class PythonCase:
    stdin: bytes
    stdout: bytes

    def __post_init__(self):
        if type(self.stdin) is not bytes or type(self.stdout) is not bytes:
            raise ValueError("Behavioral case data must be bytes")
        if len(self.stdin) > MAX_INPUT or len(self.stdout) > MAX_EXPECTED:
            raise ValueError("Behavioral case exceeds trusted limits")


@dataclass(frozen=True)
class PythonPlan:
    check_id: str
    path: str
    cases: tuple

    def __post_init__(self):
        if (type(self.check_id) is not str or self.check_id != "behavior.python.tests"
                or type(self.path) is not str or not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\.py", self.path)
                or any(part in {".", ".."} or part.startswith(".") for part in self.path.split("/"))
                or type(self.cases) is not tuple or not self.cases
                or len(self.cases) > MAX_CASES
                or any(type(x) is not PythonCase for x in self.cases)):
            raise ValueError("Invalid trusted Python behavioral plan")

    @property
    def sha256(self):
        return digest(canonical({
            "schema": SCHEMA, "check_id": self.check_id, "path": self.path,
            "cases": [{"stdin_sha256": sha(x.stdin), "stdout_sha256": sha(x.stdout)} for x in self.cases],
        }))


@dataclass(frozen=True)
class ExecutionBundle:
    report: bytes
    mac: str
    status: str
    release_authorized: bool = False


def _wrapper(source, path, stdin):
    # Expected output is deliberately absent. Assertions stay in the controller.
    encoded_source = base64.b64encode(source).decode("ascii")
    encoded_input = base64.b64encode(stdin).decode("ascii")
    return (
        "import base64,io,sys\n"
        f"sys.stdin=io.TextIOWrapper(io.BytesIO(base64.b64decode({encoded_input!r})),encoding='utf-8')\n"
        f"_s=base64.b64decode({encoded_source!r})\n"
        f"exec(compile(_s,{path!r},'exec'),{{'__name__':'__main__','__file__':{path!r}}})\n"
    )


class ReceiptBoundPythonExecutor:
    """Narrow behavioral executor and evidence signer; never release authority."""
    def __init__(self, key, *, catalog=None, sandbox=None):
        if type(key) is not bytes or len(key) < 32:
            raise ValueError("Behavioral execution key too short")
        self._key = key
        self._catalog = TrustedCheckCatalog() if catalog is None else catalog
        self._sandbox = CandidateSandbox(enabled=False) if sandbox is None else sandbox
        if type(self._catalog) is not TrustedCheckCatalog or type(self._sandbox) is not CandidateSandbox:
            raise ValueError("Trusted catalog and sandbox required")
        self._policy = digest(canonical({
            "schema": SCHEMA, "version": EXECUTOR_VERSION,
            "catalog_sha256": self._catalog.sha256,
            "check_id": "behavior.python.tests", "adapter": "isolated-python-tests",
            "assertion_location": "trusted_controller", "candidate_commands": False,
        }))

    def _mac(self, report):
        return hmac.new(self._key, report, hashlib.sha256).hexdigest()

    def execute(self, workspace, candidate, plan, *, issued_at=None):
        if (type(workspace) is not CandidateWorkspace or type(candidate) is not Candidate
                or type(plan) is not PythonPlan):
            raise ValueError("Verified workspace, candidate and trusted plan required")
        stamp = int(time.time()) if issued_at is None else issued_at
        if type(stamp) is not int or stamp < 0:
            raise ValueError("Invalid evidence time")
        definition = self._catalog.definition(plan.check_id)
        if (definition.scope != "behavioral" or definition.adapter != "isolated-python-tests"):
            raise ValueError("Plan does not match trusted catalog adapter")

        status = "BLOCKED"
        reason = "adapter_disabled"
        case_records = []
        source_sha = ""
        before = workspace.verify().status == "WORKSPACE_INTACT"
        identity = workspace.receipt.candidate_sha256 == candidate.sha256
        if definition.enabled and before and identity:
            try:
                source = workspace.read_verified(plan.path)
                source_sha = sha(source)
                # The receipt must contain this exact path/hash; read_verified already
                # checks it, but retain an explicit evidence-side identity check.
                receipt_file = next((x for x in workspace.receipt.files if x.path == plan.path), None)
                if receipt_file is None or receipt_file.sha256 != source_sha:
                    raise WorkspaceError("Receipt source mismatch")
                source.decode("utf-8")
                status, reason = "PASS", "all_trusted_cases_passed"
                for index, case in enumerate(plan.cases):
                    wrapped = _wrapper(source, plan.path, case.stdin)
                    if len(wrapped.encode("utf-8")) > 32768:
                        status, reason = "BLOCKED", "candidate_exceeds_sandbox_source_budget"
                        break
                    result = self._sandbox.run(wrapped)
                    if type(result) is not SandboxResult:
                        status, reason = "INFRA_ERROR", "invalid_sandbox_result"
                        break
                    observed = digest(canonical({
                        "case": index, "sandbox_status": result.status,
                        "returncode": result.returncode,
                        "stdout_sha256": sha(result.stdout), "stderr_sha256": sha(result.stderr),
                        "wrapper_sha256": sha(wrapped.encode("utf-8")),
                    }))
                    case_status = "PASS"
                    if result.status in {"BLOCKED", "UNAVAILABLE", "TIMED_OUT", "OUTPUT_LIMIT"}:
                        case_status = "BLOCKED"
                    elif result.status != "EXECUTED" or result.returncode != 0:
                        case_status = "FAIL"
                    elif result.stderr or result.stdout != case.stdout:
                        case_status = "FAIL"
                    case_records.append({"index": index, "status": case_status, "detail_sha256": observed})
                    if case_status != "PASS":
                        status = "BLOCKED" if case_status == "BLOCKED" else "FAIL"
                        reason = "sandbox_execution_unavailable" if case_status == "BLOCKED" else "trusted_case_failed"
                        break
            except (WorkspaceError, UnicodeError, ValueError, StopIteration):
                status, reason = "BLOCKED", "workspace_source_unavailable"
        elif definition.enabled:
            reason = "workspace_or_candidate_identity_invalid"

        after = workspace.verify().status == "WORKSPACE_INTACT"
        if not after:
            status, reason = "BLOCKED", "workspace_integrity_changed"
        report = canonical({
            "schema": SCHEMA, "version": EXECUTOR_VERSION,
            "policy_sha256": self._policy, "catalog_sha256": self._catalog.sha256,
            "commit": workspace.receipt.commit, "candidate_sha256": candidate.sha256,
            "receipt_sha256": workspace.receipt.sha256, "plan_sha256": plan.sha256,
            "source_path": plan.path, "source_sha256": source_sha, "issued_at": stamp,
            "cases": case_records, "status": status, "reason": reason,
            "release_authorized": False,
        })
        return ExecutionBundle(report, self._mac(report), status, False)

    def inspect(self, workspace, candidate, plan, bundle, *, now=None):
        try:
            if (type(workspace) is not CandidateWorkspace or type(candidate) is not Candidate
                    or type(plan) is not PythonPlan or type(bundle) is not ExecutionBundle
                    or bundle.release_authorized or bundle.status not in {"PASS","FAIL","BLOCKED","INFRA_ERROR"}
                    or not hmac.compare_digest(self._mac(bundle.report), bundle.mac)):
                raise ValueError("Invalid execution evidence")
            report = json.loads(bundle.report.decode("ascii"))
            fields = {"schema","version","policy_sha256","catalog_sha256","commit","candidate_sha256",
                      "receipt_sha256","plan_sha256","source_path","source_sha256","issued_at","cases",
                      "status","reason","release_authorized"}
            current = int(time.time()) if now is None else now
            if (type(report) is not dict or set(report) != fields or report["schema"] != SCHEMA
                    or report["version"] != EXECUTOR_VERSION or report["policy_sha256"] != self._policy
                    or report["catalog_sha256"] != self._catalog.sha256
                    or report["commit"] != workspace.receipt.commit
                    or report["candidate_sha256"] != candidate.sha256
                    or report["receipt_sha256"] != workspace.receipt.sha256
                    or report["plan_sha256"] != plan.sha256 or report["source_path"] != plan.path
                    or report["status"] != bundle.status or report["release_authorized"] is not False
                    or type(current) is not int or type(report["issued_at"]) is not int
                    or not 0 <= current-report["issued_at"] <= MAX_AGE
                    or workspace.verify().status != "WORKSPACE_INTACT"):
                raise ValueError("Execution evidence identity mismatch")
            if report["source_sha256"]:
                receipt_file = next((x for x in workspace.receipt.files if x.path == plan.path), None)
                if (not HEX64.fullmatch(report["source_sha256"]) or receipt_file is None
                        or report["source_sha256"] != receipt_file.sha256):
                    raise ValueError("Invalid source digest")
            if report["reason"] not in {"adapter_disabled","all_trusted_cases_passed",
                    "workspace_or_candidate_identity_invalid","workspace_source_unavailable",
                    "sandbox_execution_unavailable","trusted_case_failed",
                    "workspace_integrity_changed","invalid_sandbox_result",
                    "candidate_exceeds_sandbox_source_budget"}:
                raise ValueError("Invalid execution reason")
            cases = report["cases"]
            if type(cases) is not list or len(cases) > len(plan.cases):
                raise ValueError("Invalid case inventory")
            for i,item in enumerate(cases):
                if (type(item) is not dict or set(item) != {"index","status","detail_sha256"}
                        or item["index"] != i or item["status"] not in {"PASS","FAIL","BLOCKED"}
                        or not HEX64.fullmatch(item["detail_sha256"] or "")):
                    raise ValueError("Invalid case evidence")
            if report["status"] == "PASS" and (len(cases) != len(plan.cases)
                    or any(x["status"] != "PASS" for x in cases)):
                raise ValueError("Incomplete PASS evidence")
            return report
        except (ValueError,TypeError,KeyError,AttributeError,UnicodeError,json.JSONDecodeError):
            return None

    def evaluate(self, workspace, candidate, plan, bundle, *, now=None):
        report = self.inspect(workspace,candidate,plan,bundle,now=now)
        return report["status"] if report is not None else "BLOCKED"
