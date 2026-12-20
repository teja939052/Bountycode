"""Trusted behavioral-verification boundary for repository candidates.

Batch 017 establishes the authority, capability and evidence boundary only.
It never executes repository files, test runners, package scripts, lifecycle
hooks, shells, or candidate-selected commands. A live CandidateSandbox probe
may establish a narrow Python isolation capability, but that capability alone
is insufficient to claim behavioral correctness. Actual receipt-bound test
execution belongs to a later certified adapter.
"""
from dataclasses import dataclass
import hashlib
import hmac
import json
import re
import time

from bountyops_authority import canonical
from bountyops_check_catalog import TrustedCheckCatalog, digest
from bountyops_repository import Candidate
from bountyops_sandbox import CandidateSandbox, SandboxResult
from bountyops_workspace import CandidateWorkspace

SCHEMA = 1
BOUNDARY_VERSION = "behavior-boundary-v1"
MAX_AGE = 900


@dataclass(frozen=True)
class BehavioralBundle:
    report: bytes
    mac: str
    status: str
    release_authorized: bool = False


class BehavioralVerificationBoundary:
    """Fail-closed behavioral adapter boundary; never a release authority."""

    def __init__(self, key, *, catalog=None, sandbox=None):
        if type(key) is not bytes or len(key) < 32:
            raise ValueError("Behavioral verifier key too short")
        self._key = key
        self._catalog = TrustedCheckCatalog() if catalog is None else catalog
        if type(self._catalog) is not TrustedCheckCatalog:
            raise ValueError("Trusted catalog required")
        self._sandbox = CandidateSandbox(enabled=False) if sandbox is None else sandbox
        if type(self._sandbox) is not CandidateSandbox:
            raise ValueError("Trusted candidate sandbox required")
        self._policy = digest(canonical({
            "schema": SCHEMA,
            "version": BOUNDARY_VERSION,
            "catalog_sha256": self._catalog.sha256,
            "behavioral_adapters": [
                {"check_id": check_id,
                 "version": self._catalog.definition(check_id).version,
                 "adapter": self._catalog.definition(check_id).adapter}
                for check_id in self._catalog.check_ids
                if self._catalog.definition(check_id).scope == "behavioral"
            ],
            "execution": "disabled_until_receipt_bound_adapter_is_certified",
        }))

    def _mac(self, report):
        return hmac.new(self._key, report, hashlib.sha256).hexdigest()

    @staticmethod
    def _probe_status(sandbox):
        try:
            result = sandbox.probe()
        except Exception:
            return "UNAVAILABLE"
        if type(result) is not SandboxResult:
            return "UNAVAILABLE"
        if result.status == "ISOLATION_PROBE_PASSED":
            return "ISOLATION_PROBE_PASSED"
        if result.status == "BLOCKED":
            return "BLOCKED"
        return "UNAVAILABLE"

    def verify(self, workspace, candidate, *, issued_at=None):
        if type(workspace) is not CandidateWorkspace or type(candidate) is not Candidate:
            raise ValueError("Verified workspace and candidate required")
        stamp = int(time.time()) if issued_at is None else issued_at
        if type(stamp) is not int or stamp < 0:
            raise ValueError("Invalid evidence time")

        intact_before = workspace.verify().status == "WORKSPACE_INTACT"
        identity_ok = workspace.receipt.candidate_sha256 == candidate.sha256
        enabled_behavior = any(
            self._catalog.definition(x).scope == "behavioral" and self._catalog.definition(x).enabled
            for x in self._catalog.check_ids
        )
        probe = (self._probe_status(self._sandbox)
                 if intact_before and identity_ok and enabled_behavior else "BLOCKED")
        intact_after = workspace.verify().status == "WORKSPACE_INTACT"

        results = []
        for check_id in self._catalog.check_ids:
            definition = self._catalog.definition(check_id)
            if definition.scope != "behavioral":
                continue
            if not definition.enabled:
                status, reason = "UNSUPPORTED", "catalog_adapter_disabled"
            elif not (intact_before and intact_after and identity_ok):
                status, reason = "BLOCKED", "workspace_or_candidate_identity_invalid"
            elif probe != "ISOLATION_PROBE_PASSED":
                status, reason = "BLOCKED", "certified_isolation_unavailable"
            else:
                # A sandbox probe is necessary, never sufficient. No candidate
                # execution is permitted until a receipt-bound adapter exists.
                status, reason = "BLOCKED", "receipt_bound_execution_adapter_not_certified"
            detail = canonical({
                "check_id": check_id,
                "check_version": definition.version,
                "adapter": definition.adapter,
                "adapter_enabled": definition.enabled,
                "sandbox_capability": probe,
                "reason": reason,
            })
            results.append({
                "check_id": check_id,
                "check_version": definition.version,
                "adapter": definition.adapter,
                "status": status,
                "detail_sha256": digest(detail),
            })

        report = canonical({
            "schema": SCHEMA,
            "version": BOUNDARY_VERSION,
            "policy_sha256": self._policy,
            "catalog_sha256": self._catalog.sha256,
            "commit": workspace.receipt.commit,
            "candidate_sha256": candidate.sha256,
            "receipt_sha256": workspace.receipt.sha256,
            "issued_at": stamp,
            "sandbox_capability": probe,
            "results": results,
            "status": "BLOCKED",
            "release_authorized": False,
            "scope": "behavioral_boundary_no_candidate_execution",
        })
        return BehavioralBundle(report, self._mac(report), "BLOCKED", False)

    def inspect(self, workspace, candidate, bundle, *, now=None):
        """Authenticate current evidence; valid evidence still remains BLOCKED."""
        try:
            if (type(workspace) is not CandidateWorkspace or type(candidate) is not Candidate
                    or type(bundle) is not BehavioralBundle or bundle.release_authorized
                    or bundle.status != "BLOCKED"
                    or not hmac.compare_digest(self._mac(bundle.report), bundle.mac)):
                raise ValueError("Invalid behavioral bundle")
            report = json.loads(bundle.report.decode("ascii"))
            expected = {"schema", "version", "policy_sha256", "catalog_sha256", "commit",
                        "candidate_sha256", "receipt_sha256", "issued_at", "sandbox_capability",
                        "results", "status", "release_authorized", "scope"}
            current = int(time.time()) if now is None else now
            if (type(report) is not dict or set(report) != expected
                    or report["schema"] != SCHEMA or type(report["schema"]) is not int
                    or report["version"] != BOUNDARY_VERSION
                    or report["policy_sha256"] != self._policy
                    or report["catalog_sha256"] != self._catalog.sha256
                    or report["commit"] != workspace.receipt.commit
                    or report["candidate_sha256"] != candidate.sha256
                    or report["receipt_sha256"] != workspace.receipt.sha256
                    or report["status"] != "BLOCKED"
                    or report["release_authorized"] is not False
                    or report["scope"] != "behavioral_boundary_no_candidate_execution"
                    or type(current) is not int or type(report["issued_at"]) is not int
                    or not 0 <= current - report["issued_at"] <= MAX_AGE
                    or workspace.verify().status != "WORKSPACE_INTACT"):
                raise ValueError("Behavioral evidence identity mismatch")
            expected_ids = [x for x in self._catalog.check_ids
                            if self._catalog.definition(x).scope == "behavioral"]
            results = report["results"]
            if type(results) is not list or [x.get("check_id") for x in results] != expected_ids:
                raise ValueError("Behavioral evidence inventory mismatch")
            for item in results:
                definition = self._catalog.definition(item["check_id"])
                if (type(item) is not dict or set(item) != {
                        "check_id", "check_version", "adapter", "status", "detail_sha256"}
                        or item["check_version"] != definition.version
                        or item["adapter"] != definition.adapter
                        or item["status"] not in {"BLOCKED", "UNSUPPORTED"}
                        or type(item["detail_sha256"]) is not str
                        or not re.fullmatch(r"[0-9a-f]{64}", item["detail_sha256"])):
                    raise ValueError("Invalid behavioral result")
                if definition.enabled and item["status"] != "BLOCKED":
                    raise ValueError("Enabled adapter cannot be unsupported")
                if not definition.enabled and item["status"] != "UNSUPPORTED":
                    raise ValueError("Disabled adapter status mismatch")
            return report
        except (ValueError, TypeError, KeyError, AttributeError, UnicodeError,
                json.JSONDecodeError, OverflowError):
            return None

    def evaluate(self, workspace, candidate, bundle, *, now=None):
        # Batch 017 cannot produce behavioral acceptance by design.
        return "BLOCKED" if self.inspect(workspace, candidate, bundle, now=now) is not None else "BLOCKED"
