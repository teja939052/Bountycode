"""Trusted, versioned verification catalog and receipt-bound evidence manifests.

This module validates evidence records; it does not execute candidate code,
implement behavioral adapters, or authorize release promotion.
"""
from dataclasses import dataclass
import hashlib
import hmac
import json
import re

SCHEMA = 1
CATALOG_VERSION = "trusted-checks-v1"
STATUSES = frozenset({"PASS", "FAIL", "SKIPPED", "BLOCKED", "UNSUPPORTED", "INFRA_ERROR"})
HEX64 = re.compile(r"^[0-9a-f]{64}$")
HEX40 = re.compile(r"^[0-9a-f]{40}$")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def digest(data):
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class CheckDefinition:
    check_id: str
    version: str
    adapter: str
    scope: str
    enabled: bool = True


# Adapter names are identifiers only. This catalog never imports or invokes them.
_DEFAULT_CHECKS = (
    CheckDefinition("static.python.ast", "1", "python-ast", "static"),
    CheckDefinition("static.ecma.lex", "1", "ecma-lex", "static"),
    CheckDefinition("static.css.lex", "1", "css-lex", "static"),
    CheckDefinition("behavior.python.tests", "1", "isolated-python-tests", "behavioral", False),
    CheckDefinition("behavior.web.tests", "1", "isolated-web-tests", "behavioral", False),
)


class CatalogError(ValueError):
    pass


class ManifestError(ValueError):
    pass


class EvidenceError(ValueError):
    pass


class TrustedCheckCatalog:
    def __init__(self, checks=_DEFAULT_CHECKS):
        items = tuple(checks)
        if not items or any(type(x) is not CheckDefinition for x in items):
            raise CatalogError("Non-empty trusted check definitions required")
        ids = [x.check_id for x in items]
        if len(ids) != len(set(ids)):
            raise CatalogError("Duplicate check identifier")
        for item in items:
            if (not re.fullmatch(r"[a-z][a-z0-9_.-]{2,95}", item.check_id)
                    or not re.fullmatch(r"[1-9][0-9]{0,7}", item.version)
                    or item.scope not in {"static", "behavioral"}
                    or not re.fullmatch(r"[a-z][a-z0-9-]{1,63}", item.adapter)
                    or type(item.enabled) is not bool):
                raise CatalogError("Invalid trusted check definition")
        self._checks = {x.check_id: x for x in items}
        self._document = {
            "schema": SCHEMA,
            "version": CATALOG_VERSION,
            "checks": [
                {"id": x.check_id, "version": x.version, "adapter": x.adapter,
                 "scope": x.scope, "enabled": x.enabled}
                for x in sorted(items, key=lambda x: x.check_id)
            ],
        }
        self.sha256 = digest(canonical(self._document))

    @property
    def check_ids(self):
        return tuple(sorted(self._checks))

    def definition(self, check_id):
        try:
            return self._checks[check_id]
        except (KeyError, TypeError):
            raise CatalogError("Unknown check identifier") from None

    def validate_manifest(self, manifest, *, commit, candidate_sha256, receipt_sha256):
        if type(manifest) is not dict or set(manifest) != {
            "schema", "catalog_sha256", "commit", "candidate_sha256",
            "receipt_sha256", "required_checks"
        }:
            raise ManifestError("Invalid manifest fields")
        if (manifest["schema"] != SCHEMA or type(manifest["schema"]) is not int
                or manifest["catalog_sha256"] != self.sha256
                or manifest["commit"] != commit
                or manifest["candidate_sha256"] != candidate_sha256
                or manifest["receipt_sha256"] != receipt_sha256
                or not HEX40.fullmatch(commit or "")
                or not HEX64.fullmatch(candidate_sha256 or "")
                or not HEX64.fullmatch(receipt_sha256 or "")):
            raise ManifestError("Manifest identity mismatch")
        required = manifest["required_checks"]
        if type(required) is not list or not required:
            raise ManifestError("Required checks must be a non-empty list")
        if any(type(x) is not str for x in required) or len(required) != len(set(required)):
            raise ManifestError("Duplicate or malformed required check")
        for check_id in required:
            self.definition(check_id)
        if tuple(required) != self.check_ids:
            raise ManifestError("Manifest must contain the complete catalog inventory")
        return tuple(required)

    def manifest(self, *, commit, candidate_sha256, receipt_sha256, required_checks=None):
        checks = self.check_ids if required_checks is None else tuple(required_checks)
        value = {
            "schema": SCHEMA,
            "catalog_sha256": self.sha256,
            "commit": commit,
            "candidate_sha256": candidate_sha256,
            "receipt_sha256": receipt_sha256,
            "required_checks": list(checks),
        }
        self.validate_manifest(value, commit=commit, candidate_sha256=candidate_sha256,
                               receipt_sha256=receipt_sha256)
        return value


@dataclass(frozen=True)
class EvidenceBundle:
    report: bytes
    mac: str
    status: str
    release_authorized: bool = False


class EvidenceManifestAuthority:
    """Trusted signer/evaluator for structured check evidence, not a release gate."""
    def __init__(self, catalog, key):
        if type(catalog) is not TrustedCheckCatalog:
            raise ValueError("Trusted catalog required")
        if type(key) is not bytes or len(key) < 32:
            raise ValueError("Evidence key must contain at least 32 bytes")
        self.catalog = catalog
        self._key = key

    def _mac(self, report):
        return hmac.new(self._key, report, hashlib.sha256).hexdigest()

    def issue(self, manifest, results, *, commit, candidate_sha256, receipt_sha256):
        required = self.catalog.validate_manifest(
            manifest, commit=commit, candidate_sha256=candidate_sha256,
            receipt_sha256=receipt_sha256
        )
        if type(results) is not list:
            raise EvidenceError("Results must be a list")
        seen = set()
        normalized = []
        for result in results:
            if type(result) is not dict or set(result) != {"check_id", "status", "detail_sha256"}:
                raise EvidenceError("Invalid result fields")
            check_id, status, detail = (
                result["check_id"], result["status"], result["detail_sha256"]
            )
            definition = self.catalog.definition(check_id)
            if check_id in seen:
                raise EvidenceError("Duplicate result")
            if status not in STATUSES or not HEX64.fullmatch(detail or ""):
                raise EvidenceError("Invalid result status or detail digest")
            if not definition.enabled and status == "PASS":
                raise EvidenceError("Disabled adapter cannot pass")
            seen.add(check_id)
            normalized.append({
                "check_id": check_id,
                "check_version": definition.version,
                "scope": definition.scope,
                "status": status,
                "detail_sha256": detail,
            })
        if seen != set(required):
            raise EvidenceError("Missing or unexpected check results")
        normalized.sort(key=lambda x: x["check_id"])
        overall = "PASS" if all(x["status"] == "PASS" for x in normalized) else "BLOCKED"
        report = canonical({
            "schema": SCHEMA,
            "catalog_sha256": self.catalog.sha256,
            "commit": commit,
            "candidate_sha256": candidate_sha256,
            "receipt_sha256": receipt_sha256,
            "manifest_sha256": digest(canonical(manifest)),
            "results": normalized,
            "status": overall,
            "release_authorized": False,
        })
        return EvidenceBundle(report, self._mac(report), overall, False)

    def inspect(self, bundle, manifest, *, commit, candidate_sha256, receipt_sha256):
        """Return an authenticated report, including valid BLOCKED reports."""
        try:
            if (type(bundle) is not EvidenceBundle or bundle.release_authorized
                    or bundle.status not in {"PASS", "BLOCKED"}
                    or not hmac.compare_digest(self._mac(bundle.report), bundle.mac)):
                raise EvidenceError("Invalid evidence authentication")
            required = self.catalog.validate_manifest(
                manifest, commit=commit, candidate_sha256=candidate_sha256,
                receipt_sha256=receipt_sha256
            )
            report = json.loads(bundle.report.decode("ascii"))
            expected_fields = {
                "schema", "catalog_sha256", "commit", "candidate_sha256", "receipt_sha256",
                "manifest_sha256", "results", "status", "release_authorized"
            }
            if (type(report) is not dict or set(report) != expected_fields
                    or report["schema"] != SCHEMA or type(report["schema"]) is not int
                    or report["catalog_sha256"] != self.catalog.sha256
                    or report["commit"] != commit
                    or report["candidate_sha256"] != candidate_sha256
                    or report["receipt_sha256"] != receipt_sha256
                    or report["manifest_sha256"] != digest(canonical(manifest))
                    or report["release_authorized"] is not False
                    or report["status"] != bundle.status):
                raise EvidenceError("Evidence identity mismatch")
            results = report["results"]
            if type(results) is not list or len(results) != len(required):
                raise EvidenceError("Invalid evidence inventory")
            ids = []
            for item in results:
                if type(item) is not dict or set(item) != {
                    "check_id", "check_version", "scope", "status", "detail_sha256"
                }:
                    raise EvidenceError("Malformed evidence result")
                definition = self.catalog.definition(item["check_id"])
                if (item["check_version"] != definition.version
                        or item["scope"] != definition.scope
                        or item["status"] not in STATUSES
                        or not HEX64.fullmatch(item["detail_sha256"] or "")):
                    raise EvidenceError("Evidence result mismatch")
                ids.append(item["check_id"])
            if ids != sorted(required) or len(ids) != len(set(ids)):
                raise EvidenceError("Evidence check inventory mismatch")
            expected_status = "PASS" if all(x["status"] == "PASS" for x in results) else "BLOCKED"
            if expected_status != report["status"]:
                raise EvidenceError("Overall status mismatch")
            return report
        except (ValueError, TypeError, KeyError, UnicodeError, AttributeError):
            return None

    def evaluate(self, bundle, manifest, *, commit, candidate_sha256, receipt_sha256):
        report = self.inspect(bundle, manifest, commit=commit,
                              candidate_sha256=candidate_sha256,
                              receipt_sha256=receipt_sha256)
        return report["status"] if report is not None else "BLOCKED"
