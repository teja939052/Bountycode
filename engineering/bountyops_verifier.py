"""Independent, experimental verification of a single Python solve(value) artifact.

The trusted controller owns the test plan, expected values, subject and signing
key. Candidate code is executed only through CandidateSandbox; its output is
data, never an attestation. A passing finite test plan is not proof of program
correctness, security, Git provenance, or release authorization.
"""
import ast
from dataclasses import asdict, dataclass
import hashlib
import json
import re
import time

from bountyops_authority import EvidenceAuthority, Subject, STAGES, Verdict, canonical
from bountyops_execution import Limits
from bountyops_sandbox import CandidateSandbox, SandboxResult

MAX_SOURCE = 16000  # Wrapper and encoded input must fit sandbox's 32 KiB bound.
MAX_VALUE = 4096
PLAN_VERSION = 1


def digest(data):
    return hashlib.sha256(data).hexdigest()


def parse_json(data):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result

    def constant(_):
        raise ValueError("Non-finite JSON value")

    value = json.loads(data, object_pairs_hook=pairs, parse_constant=constant)
    # Also rejects floats that overflow to infinity (e.g. 1e999).
    canonical(value)
    return value


@dataclass(frozen=True)
class Case:
    case_id: str
    input_json: bytes
    expected_json: bytes

    def __post_init__(self):
        if type(self.case_id) is not str or not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", self.case_id):
            raise ValueError("Invalid case identifier")
        for value in (self.input_json, self.expected_json):
            if type(value) is not bytes or not 0 < len(value) <= MAX_VALUE:
                raise ValueError("Invalid test case value")
            if canonical(parse_json(value)) != value:
                raise ValueError("Test case JSON must be canonical")

    @classmethod
    def build(cls, case_id, value, expected):
        return cls(case_id, canonical(value), canonical(expected))


@dataclass(frozen=True)
class Plan:
    cases: tuple[Case, ...]

    def __post_init__(self):
        if (type(self.cases) is not tuple or not 2 <= len(self.cases) <= 16
                or any(type(case) is not Case for case in self.cases)):
            raise ValueError("Require 2 to 16 trusted cases")
        if len({case.case_id for case in self.cases}) != len(self.cases):
            raise ValueError("Duplicate case identifier")
        if len({case.input_json for case in self.cases}) != len(self.cases):
            raise ValueError("Duplicate test input")

    @property
    def sha256(self):
        return digest(canonical({"version": PLAN_VERSION, "cases": [
            {"id": c.case_id, "input": digest(c.input_json), "expected": digest(c.expected_json)}
            for c in self.cases]}))


@dataclass(frozen=True)
class Bundle:
    subject: Subject
    reports: tuple[tuple[str, bytes], ...]
    envelopes: tuple[dict, ...]
    verdict: Verdict


def _source_bytes(source):
    if type(source) is not str or not source or "\x00" in source:
        return None
    try:
        data = source.encode("utf-8")
    except UnicodeError:
        return None
    return data if len(data) <= MAX_SOURCE else None


def _contract(source):
    # AST inspection only; this is not a security scanner or a sandbox.
    try:
        tree = ast.parse(source)
        matches = [node for node in tree.body
                   if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                   and node.name == "solve"]
        if len(matches) != 1 or type(matches[0]) is not ast.FunctionDef:
            return False
        function = matches[0]
        args = function.args
        return (len(args.posonlyargs) + len(args.args) == 1
                and not args.vararg and not args.kwarg and not args.kwonlyargs
                and not args.defaults and not function.decorator_list)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return False


def _wrapper(source, case):
    # Expected values and signing key never enter the candidate interpreter.
    # Each invocation gets only its own input and source.
    return (
        "import json as _verification_json\n"
        "_verification_scope = {'__name__': 'candidate'}\n"
        f"exec(compile({source!r}, '<candidate>', 'exec'), _verification_scope)\n"
        f"_verification_input = _verification_json.loads({case.input_json!r})\n"
        "print(_verification_json.dumps(_verification_scope['solve'](_verification_input),"
        " sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False))\n"
    )


def _observe(result, expected, wrapper):
    if type(result) is not SandboxResult:
        return "INVALID_OBSERVATION", ""
    if (result.source_sha256 != digest(wrapper.encode("utf-8"))
            and result.status not in ("BLOCKED", "UNAVAILABLE")):
        return "SOURCE_MISMATCH", ""
    if result.status != "EXECUTED" or type(result.returncode) is not int or result.returncode != 0:
        return "EXECUTION_FAILED", ""
    if type(result.stdout) is not bytes or type(result.stderr) is not bytes or result.stderr:
        return "INVALID_OUTPUT", ""
    if len(result.stdout) > Limits().output_bytes:
        return "INVALID_OUTPUT", ""
    try:
        actual = canonical(parse_json(result.stdout))
    except (ValueError, UnicodeError, TypeError, RecursionError, OverflowError, MemoryError):
        return "INVALID_OUTPUT", ""
    return ("MATCH" if actual == expected else "MISMATCH"), digest(actual)


class IndependentVerifier:
    """Trusted local controller object; not a candidate-facing signing API."""
    def __init__(self, plan, key, *, enable_experimental_sandbox=False):
        if type(plan) is not Plan:
            raise ValueError("Invalid verification plan")
        self._plan = plan
        self._authority = EvidenceAuthority(key)
        self._limits = Limits()
        self._sandbox = CandidateSandbox(enabled=enable_experimental_sandbox, limits=self._limits)
        self._policy = digest(canonical({"plan": plan.sha256, "limits": asdict(self._limits),
                                         "verifier_version": PLAN_VERSION}))

    def verify(self, subject, source):
        if type(subject) is not Subject:
            raise ValueError("Invalid verification subject")
        data = _source_bytes(source)
        artifact_ok = data is not None and digest(data) == subject.artifact
        contract_ok = artifact_ok and _contract(source)
        wrappers = tuple(_wrapper(source, case) for case in self._plan.cases) if contract_ok else ()
        # A repr-escaped source can expand. Reject before any candidate execution.
        fits = bool(wrappers) and all(len(w.encode("utf-8")) <= 32768 for w in wrappers)
        probe_ok = False
        observations = []
        if contract_ok and fits:
            try:
                probe = self._sandbox.probe()
                probe_ok = type(probe) is SandboxResult and probe.status == "ISOLATION_PROBE_PASSED"
            except Exception:
                probe_ok = False
        if probe_ok:
            for case, wrapper in zip(self._plan.cases, wrappers):
                try:
                    result = self._sandbox.run(wrapper)
                    status, observed = _observe(result, case.expected_json, wrapper)
                except Exception:
                    status, observed = "EXECUTION_ERROR", ""
                observations.append({"id": case.case_id, "status": status,
                                     "observed_sha256": observed})
        regression_ok = (len(observations) == len(self._plan.cases)
                         and all(item["status"] == "MATCH" for item in observations))
        # Security here means the limited isolation preflight passed; not a
        # general security certification. Failed case execution still blocks.
        stages = {
            "contracts": (contract_ok and fits, {"signature": "solve(value)"}),
            "regression": (regression_ok, {"cases": observations,
                                           "required": len(self._plan.cases)}),
            "security": (probe_ok, {"scope": "experimental_isolation_preflight"}),
            "artifact": (artifact_ok, {"observed_sha256": digest(data) if data is not None else ""}),
        }
        reports = []
        envelopes = []
        now = int(time.time())
        for stage in STAGES:
            passed, detail = stages[stage]
            status = "PASS" if passed else "FAIL"
            report = canonical({"schema": PLAN_VERSION, **subject.fields(),
                                "stage": stage, "status": status,
                                "policy_sha256": self._policy, "detail": detail})
            reports.append((stage, report))
            envelopes.append(self._authority.attest(subject, stage, status, digest(report),
                                                    issued_at=now))
        bundle = Bundle(subject, tuple(reports), tuple(envelopes), Verdict("BLOCKED", ()))
        return Bundle(subject, bundle.reports, bundle.envelopes, self.evaluate(subject, bundle))

    def evaluate(self, subject, bundle):
        """Revalidate signed reports under this controller's current policy."""
        try:
            if type(subject) is not Subject or type(bundle) is not Bundle or bundle.subject != subject:
                raise ValueError("Wrong verification subject")
            if type(bundle.reports) is not tuple or len(bundle.reports) != len(STAGES):
                raise ValueError("Incorrect report inventory")
            reports = dict(bundle.reports)
            if set(reports) != set(STAGES):
                raise ValueError("Incorrect report inventory")
            for stage, data in reports.items():
                report = parse_json(data)
                if (report["schema"] != PLAN_VERSION or report["stage"] != stage
                        or report["policy_sha256"] != self._policy
                        or any(report[k] != v for k, v in subject.fields().items())
                        or report["status"] != "PASS"):
                    raise ValueError("Report mismatch")
            return self._authority.evaluate(subject, bundle.envelopes, reports, now=int(time.time()))
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError, OverflowError):
            return Verdict("BLOCKED", ("Invalid or unsuccessful verification bundle",))
