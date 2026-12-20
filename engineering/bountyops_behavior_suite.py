"""Trusted deterministic behavioral suites over receipt-bound adapters.

Batch 019 composes authenticated Batch 018 executions. Suite definitions and
expected outputs remain controller-owned; candidates cannot choose commands,
adapters, paths, cases, ordering, or acceptance. The suite signs an aggregate
manifest bound to the exact commit, candidate, workspace receipt, catalog,
suite definition and child evidence. It is evidence only, never release
authority.
"""
from dataclasses import dataclass
import hashlib
import hmac
import json
import re
import time

from bountyops_authority import canonical
from bountyops_behavior_exec import (ExecutionBundle, PythonPlan,
                                     ReceiptBoundPythonExecutor, MAX_AGE)
from bountyops_check_catalog import TrustedCheckCatalog, digest
from bountyops_repository import Candidate
from bountyops_workspace import CandidateWorkspace

SCHEMA = 1
SUITE_VERSION = "trusted-behavior-suite-v1"
MAX_PLANS = 32
NAME = re.compile(r"^[a-z][a-z0-9_.-]{2,63}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class TrustedBehaviorSuite:
    suite_id: str
    plans: tuple

    def __post_init__(self):
        if (type(self.suite_id) is not str or not NAME.fullmatch(self.suite_id)
                or type(self.plans) is not tuple or not self.plans
                or len(self.plans) > MAX_PLANS
                or any(type(x) is not PythonPlan for x in self.plans)):
            raise ValueError("Invalid trusted behavioral suite")
        identities = [(x.check_id, x.path, x.sha256) for x in self.plans]
        if len(identities) != len(set(identities)):
            raise ValueError("Duplicate trusted behavioral plan")

    @property
    def sha256(self):
        return digest(canonical({
            "schema": SCHEMA, "version": SUITE_VERSION, "suite_id": self.suite_id,
            "plans": [{"index": i, "check_id": p.check_id, "path": p.path,
                       "plan_sha256": p.sha256} for i, p in enumerate(self.plans)],
        }))


@dataclass(frozen=True)
class SuiteBundle:
    report: bytes
    mac: str
    status: str
    release_authorized: bool = False


class TrustedBehaviorSuiteExecutor:
    """Deterministic trusted-suite coordinator; never a release authority."""
    def __init__(self, key, *, executor):
        if type(key) is not bytes or len(key) < 32:
            raise ValueError("Behavioral suite key too short")
        if type(executor) is not ReceiptBoundPythonExecutor:
            raise ValueError("Trusted receipt-bound executor required")
        self._key = key
        self._executor = executor
        self._catalog = executor._catalog
        if type(self._catalog) is not TrustedCheckCatalog:
            raise ValueError("Trusted catalog required")
        self._policy = digest(canonical({
            "schema": SCHEMA, "version": SUITE_VERSION,
            "catalog_sha256": self._catalog.sha256,
            "child_executor_policy_sha256": executor._policy,
            "selection": "controller_defined_exact_order",
            "candidate_commands": False,
            "release_authority": False,
        }))

    def _mac(self, report):
        return hmac.new(self._key, report, hashlib.sha256).hexdigest()

    @staticmethod
    def _child_digest(bundle):
        return digest(canonical({
            "report_sha256": hashlib.sha256(bundle.report).hexdigest(),
            "mac": bundle.mac, "status": bundle.status,
            "release_authorized": bundle.release_authorized,
        }))

    def execute(self, workspace, candidate, suite, *, issued_at=None):
        if (type(workspace) is not CandidateWorkspace or type(candidate) is not Candidate
                or type(suite) is not TrustedBehaviorSuite):
            raise ValueError("Verified workspace, candidate and trusted suite required")
        stamp = int(time.time()) if issued_at is None else issued_at
        if type(stamp) is not int or stamp < 0:
            raise ValueError("Invalid evidence time")

        before = workspace.verify().status == "WORKSPACE_INTACT"
        identity = workspace.receipt.candidate_sha256 == candidate.sha256
        records = []
        overall = "PASS" if before and identity else "BLOCKED"
        reason = "all_trusted_plans_passed" if overall == "PASS" else "workspace_or_candidate_identity_invalid"

        if overall == "PASS":
            for index, plan in enumerate(suite.plans):
                try:
                    child = self._executor.execute(workspace, candidate, plan, issued_at=stamp)
                    authenticated = self._executor.inspect(workspace, candidate, plan, child, now=stamp)
                    if type(child) is not ExecutionBundle or authenticated is None:
                        raise ValueError("Unauthenticated child evidence")
                    child_status = authenticated["status"]
                    child_digest = self._child_digest(child)
                except (ValueError, TypeError, KeyError, AttributeError):
                    child_status = "BLOCKED"
                    child_digest = digest(canonical({"index": index, "reason": "invalid_child_evidence"}))
                records.append({
                    "index": index, "check_id": plan.check_id, "path": plan.path,
                    "plan_sha256": plan.sha256, "status": child_status,
                    "evidence_sha256": child_digest,
                })
                if child_status != "PASS":
                    overall = "FAIL" if child_status == "FAIL" else "BLOCKED"
                    reason = "trusted_plan_failed" if child_status == "FAIL" else "trusted_plan_blocked"
                    break

        if workspace.verify().status != "WORKSPACE_INTACT":
            overall, reason = "BLOCKED", "workspace_integrity_changed"

        report = canonical({
            "schema": SCHEMA, "version": SUITE_VERSION,
            "policy_sha256": self._policy, "catalog_sha256": self._catalog.sha256,
            "child_executor_policy_sha256": self._executor._policy,
            "commit": workspace.receipt.commit, "candidate_sha256": candidate.sha256,
            "receipt_sha256": workspace.receipt.sha256,
            "suite_id": suite.suite_id, "suite_sha256": suite.sha256,
            "issued_at": stamp, "results": records,
            "status": overall, "reason": reason, "release_authorized": False,
        })
        return SuiteBundle(report, self._mac(report), overall, False)

    def inspect(self, workspace, candidate, suite, bundle, *, now=None):
        try:
            if (type(workspace) is not CandidateWorkspace or type(candidate) is not Candidate
                    or type(suite) is not TrustedBehaviorSuite or type(bundle) is not SuiteBundle
                    or bundle.release_authorized
                    or bundle.status not in {"PASS", "FAIL", "BLOCKED"}
                    or not hmac.compare_digest(self._mac(bundle.report), bundle.mac)):
                raise ValueError("Invalid suite evidence")
            report = json.loads(bundle.report.decode("ascii"))
            fields = {"schema","version","policy_sha256","catalog_sha256",
                      "child_executor_policy_sha256","commit","candidate_sha256",
                      "receipt_sha256","suite_id","suite_sha256","issued_at","results",
                      "status","reason","release_authorized"}
            current = int(time.time()) if now is None else now
            if (type(report) is not dict or set(report) != fields
                    or report["schema"] != SCHEMA or report["version"] != SUITE_VERSION
                    or report["policy_sha256"] != self._policy
                    or report["catalog_sha256"] != self._catalog.sha256
                    or report["child_executor_policy_sha256"] != self._executor._policy
                    or report["commit"] != workspace.receipt.commit
                    or report["candidate_sha256"] != candidate.sha256
                    or report["receipt_sha256"] != workspace.receipt.sha256
                    or report["suite_id"] != suite.suite_id
                    or report["suite_sha256"] != suite.sha256
                    or report["status"] != bundle.status
                    or report["release_authorized"] is not False
                    or type(current) is not int or type(report["issued_at"]) is not int
                    or not 0 <= current - report["issued_at"] <= MAX_AGE
                    or workspace.verify().status != "WORKSPACE_INTACT"):
                raise ValueError("Suite evidence identity mismatch")
            if report["reason"] not in {"all_trusted_plans_passed",
                    "workspace_or_candidate_identity_invalid","trusted_plan_failed",
                    "trusted_plan_blocked","workspace_integrity_changed"}:
                raise ValueError("Invalid suite reason")
            results = report["results"]
            if type(results) is not list or len(results) > len(suite.plans):
                raise ValueError("Invalid suite inventory")
            for index, item in enumerate(results):
                plan = suite.plans[index]
                if (type(item) is not dict or set(item) != {"index","check_id","path",
                        "plan_sha256","status","evidence_sha256"}
                        or item["index"] != index or item["check_id"] != plan.check_id
                        or item["path"] != plan.path or item["plan_sha256"] != plan.sha256
                        or item["status"] not in {"PASS","FAIL","BLOCKED","INFRA_ERROR"}
                        or not HEX64.fullmatch(item["evidence_sha256"] or "")):
                    raise ValueError("Invalid trusted plan result")
            if report["status"] == "PASS":
                if (len(results) != len(suite.plans)
                        or any(x["status"] != "PASS" for x in results)
                        or report["reason"] != "all_trusted_plans_passed"):
                    raise ValueError("Incomplete suite PASS evidence")
            elif report["status"] == "FAIL":
                if (not results or results[-1]["status"] != "FAIL"
                        or report["reason"] != "trusted_plan_failed"):
                    raise ValueError("Invalid suite FAIL evidence")
            return report
        except (ValueError, TypeError, KeyError, AttributeError, UnicodeError,
                json.JSONDecodeError, OverflowError):
            return None

    def evaluate(self, workspace, candidate, suite, bundle, *, now=None):
        report = self.inspect(workspace, candidate, suite, bundle, now=now)
        return report["status"] if report is not None else "BLOCKED"
