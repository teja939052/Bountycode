"""Static verification for a materialized repository candidate.

This verifier never imports candidate Python, launches Node, runs repository
scripts, installs dependencies, or executes candidate code. It performs exact
workspace receipt checks, Python AST parsing, and conservative delimiter/text
validation for JavaScript, TypeScript and CSS. Static acceptance is evidence
for review only: it is not behavioral correctness or release authorization.
"""
from dataclasses import dataclass
import ast
import hashlib
import hmac
import json
import re
import time

from bountyops_authority import canonical
from bountyops_check_catalog import (
    EvidenceManifestAuthority, TrustedCheckCatalog, digest as catalog_digest,
)
from bountyops_repository import Candidate, FilePolicy, Repository, sha
from bountyops_verifier import parse_json
from bountyops_workspace import CandidateWorkspace, WorkspaceError

SCHEMA = 1
CHECKER_VERSION = "repo-static-v1"
MAX_AGE = 900
SUPPORTED = {".py": "python-ast", ".js": "ecma-lex", ".jsx": "ecma-lex",
             ".ts": "ecma-lex", ".tsx": "ecma-lex", ".css": "css-lex"}


@dataclass(frozen=True)
class StaticBundle:
    report: bytes
    mac: str
    status: str
    release_authorized: bool = False
    manifest: dict | None = None
    evidence: object | None = None


def _suffix(path):
    return "." + path.rsplit(".", 1)[-1].lower() if "." in path else ""


def _python_check(text):
    tree = ast.parse(text, filename="<candidate>", mode="exec", type_comments=True)
    # Compilation validates contexts and limits without importing or executing.
    compile(tree, "<candidate>", "exec", dont_inherit=True, optimize=0)


def _lex_check(text, css=False):
    """Conservative lexical integrity check, deliberately not a full parser."""
    stack = []
    pairs = {")": "(", "]": "[", "}": "{"}
    opening = set(pairs.values())
    quote = None
    escaped = False
    line_comment = False
    block_comment = False
    i = 0
    while i < len(text):
        ch = text[i]
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if line_comment:
            if ch == "\n":
                line_comment = False
            i += 1
            continue
        if block_comment:
            if ch == "*" and nxt == "/":
                block_comment = False
                i += 2
            else:
                i += 1
            continue
        if quote:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
            elif ch == "\n" and quote in ("'", '"'):
                raise SyntaxError("newline in string")
            i += 1
            continue
        if ch == "/" and nxt == "*":
            block_comment = True
            i += 2
            continue
        if not css and ch == "/" and nxt == "/":
            line_comment = True
            i += 2
            continue
        if ch in ("'", '"') or (not css and ch == "`"):
            quote = ch
        elif ch in opening:
            stack.append(ch)
        elif ch in pairs:
            if not stack or stack.pop() != pairs[ch]:
                raise SyntaxError("unbalanced delimiter")
        i += 1
    if quote or block_comment or stack:
        raise SyntaxError("unterminated lexical construct")


def _check(path, content):
    try:
        text = content.decode("utf-8")
        suffix = _suffix(path)
        checker = SUPPORTED[suffix]
        if suffix == ".py":
            _python_check(text)
        else:
            _lex_check(text, css=suffix == ".css")
        return {"path": path, "checker": checker, "status": "PASS",
                "sha256": sha(content)}
    except (UnicodeError, SyntaxError, ValueError, KeyError, MemoryError,
            RecursionError, OverflowError):
        return {"path": path, "checker": SUPPORTED.get(_suffix(path), "unsupported"),
                "status": "FAIL", "sha256": sha(content)}


class RepositoryStaticVerifier:
    def __init__(self, key, catalog=None):
        if type(key) is not bytes or len(key) < 32:
            raise ValueError("Static verifier key too short")
        self._key = key
        self._catalog = TrustedCheckCatalog() if catalog is None else catalog
        if type(self._catalog) is not TrustedCheckCatalog:
            raise ValueError("Trusted catalog required")
        self._authority = EvidenceManifestAuthority(self._catalog, key)
        self._policy = sha(canonical({"schema": SCHEMA, "version": CHECKER_VERSION,
                                      "checkers": SUPPORTED}))

    def _mac(self, report):
        return hmac.new(self._key, report, hashlib.sha256).hexdigest()

    def verify(self, workspace, candidate, *, issued_at=None):
        if type(workspace) is not CandidateWorkspace or type(candidate) is not Candidate:
            raise ValueError("Verified workspace and candidate required")
        stamp = int(time.time()) if issued_at is None else issued_at
        if type(stamp) is not int or stamp < 0:
            raise ValueError("Invalid evidence time")
        checks = []
        intact_before = workspace.verify().status == "WORKSPACE_INTACT"
        if intact_before and workspace.receipt.candidate_sha256 == candidate.sha256:
            try:
                for item in workspace.receipt.files:
                    checks.append(_check(item.path, workspace.read_verified(item.path)))
            except (OSError, WorkspaceError):
                checks = []
        intact_after = workspace.verify().status == "WORKSPACE_INTACT"
        passed = (intact_before and intact_after and bool(checks)
                  and len(checks) == len(workspace.receipt.files)
                  and all(item["status"] == "PASS" for item in checks))
        manifest = self._catalog.manifest(
            commit=workspace.receipt.commit,
            candidate_sha256=candidate.sha256,
            receipt_sha256=workspace.receipt.sha256,
        )
        results = []
        adapters = {
            "static.python.ast": "python-ast",
            "static.ecma.lex": "ecma-lex",
            "static.css.lex": "css-lex",
        }
        for check_id in self._catalog.check_ids:
            definition = self._catalog.definition(check_id)
            relevant = [x for x in checks if x["checker"] == adapters.get(check_id)]
            if definition.scope == "behavioral" or not definition.enabled:
                status = "UNSUPPORTED"
                detail = canonical({"check_id": check_id, "reason": "adapter_unavailable"})
            elif not relevant:
                status = "UNSUPPORTED"
                detail = canonical({"check_id": check_id, "reason": "not_applicable"})
            else:
                status = "PASS" if all(x["status"] == "PASS" for x in relevant) else "FAIL"
                detail = canonical({"check_id": check_id, "files": relevant})
            results.append({"check_id": check_id, "status": status,
                            "detail_sha256": catalog_digest(detail)})
        evidence = self._authority.issue(
            manifest, results, commit=workspace.receipt.commit,
            candidate_sha256=candidate.sha256,
            receipt_sha256=workspace.receipt.sha256,
        )
        report = canonical({"schema": SCHEMA, "version": CHECKER_VERSION,
                            "policy_sha256": self._policy,
                            "candidate_sha256": candidate.sha256,
                            "commit": workspace.receipt.commit,
                            "receipt_sha256": workspace.receipt.sha256,
                            "catalog_sha256": self._catalog.sha256,
                            "manifest_sha256": catalog_digest(canonical(manifest)),
                            "evidence_sha256": catalog_digest(evidence.report),
                            "evidence_mac": evidence.mac,
                            "catalog_results": results,
                            "issued_at": stamp,
                            "status": "PASS" if passed else "FAIL",
                            "checks": checks,
                            "scope": "static_syntax_and_workspace_integrity_only"})
        return StaticBundle(report, self._mac(report),
                            "STATIC_ACCEPTED" if passed else "BLOCKED",
                            False, manifest, evidence)

    def evaluate(self, workspace, candidate, bundle, *, now=None):
        try:
            if (type(workspace) is not CandidateWorkspace or type(candidate) is not Candidate
                    or type(bundle) is not StaticBundle or bundle.release_authorized):
                raise ValueError("Invalid bundle")
            if not hmac.compare_digest(self._mac(bundle.report), bundle.mac):
                raise ValueError("Invalid evidence MAC")
            report = parse_json(bundle.report)
            expected = {"schema", "version", "policy_sha256", "candidate_sha256", "commit",
                        "receipt_sha256", "catalog_sha256", "manifest_sha256",
                        "evidence_sha256", "evidence_mac", "catalog_results",
                        "issued_at", "status", "checks", "scope"}
            current = int(time.time()) if now is None else now
            if (set(report) != expected or report["schema"] != SCHEMA
                    or report["version"] != CHECKER_VERSION
                    or report["policy_sha256"] != self._policy
                    or report["candidate_sha256"] != candidate.sha256
                    or report["commit"] != workspace.receipt.commit
                    or report["receipt_sha256"] != workspace.receipt.sha256
                    or report["catalog_sha256"] != self._catalog.sha256
                    or type(bundle.manifest) is not dict or bundle.evidence is None
                    or report["manifest_sha256"] != catalog_digest(canonical(bundle.manifest))
                    or report["evidence_sha256"] != catalog_digest(bundle.evidence.report)
                    or report["evidence_mac"] != bundle.evidence.mac
                    or report["scope"] != "static_syntax_and_workspace_integrity_only"
                    or report["status"] != "PASS" or bundle.status != "STATIC_ACCEPTED"
                    or type(current) is not int or type(report["issued_at"]) is not int
                    or not 0 <= current - report["issued_at"] <= MAX_AGE
                    or workspace.verify().status != "WORKSPACE_INTACT"):
                raise ValueError("Evidence mismatch")
            evidence_report = self._authority.inspect(
                bundle.evidence, bundle.manifest, commit=workspace.receipt.commit,
                candidate_sha256=candidate.sha256,
                receipt_sha256=workspace.receipt.sha256,
            )
            if evidence_report is None or evidence_report["status"] != "BLOCKED":
                # Behavioral adapters are intentionally unavailable in this batch.
                raise ValueError("Catalog evidence mismatch")
            results = report["catalog_results"]
            if (results != [
                    {"check_id": x["check_id"], "status": x["status"],
                     "detail_sha256": x["detail_sha256"]}
                    for x in evidence_report["results"]
                ] or any(
                    self._catalog.definition(x["check_id"]).scope == "behavioral"
                    and x["status"] not in {"BLOCKED", "UNSUPPORTED"}
                    for x in results
                )):
                raise ValueError("Catalog result mismatch")
            paths = [item.path for item in workspace.receipt.files]
            checks = report["checks"]
            if (type(checks) is not list or [c.get("path") for c in checks] != paths
                    or any(type(c) is not dict or set(c) != {"path", "checker", "status", "sha256"}
                           or c["status"] != "PASS" or c["checker"] != SUPPORTED[_suffix(c["path"])]
                           or c["sha256"] != next(f.sha256 for f in workspace.receipt.files
                                                   if f.path == c["path"])
                           for c in checks)):
                raise ValueError("Invalid check inventory")
            return "STATIC_ACCEPTED"
        except (ValueError, TypeError, KeyError, AttributeError, StopIteration,
                UnicodeError, RecursionError, OverflowError):
            return "BLOCKED"
