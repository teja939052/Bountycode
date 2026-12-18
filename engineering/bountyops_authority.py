"""Trusted evidence validation primitives for local engineering experiments.

The HMAC key belongs only to the trusted verifier/control plane. This module
does not isolate processes or run tests itself; a trusted observer must attest
actual results. Never provide this key to candidate agents or their subprocesses.
A positive verdict is not a production deployment authorization.
"""
from dataclasses import dataclass
import hashlib
import hmac
import json
import re
from typing import Iterable

SHA = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"[0-9a-f]{64}")
RUN = re.compile(r"[0-9a-f]{32}")
STAGES = ("contracts", "regression", "security", "artifact")
SCHEMA = 1
MAX_AGE = 3600


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


@dataclass(frozen=True)
class Subject:
    commit: str
    artifact: str
    run: str

    def __post_init__(self):
        require(isinstance(self.commit, str) and SHA.fullmatch(self.commit),
                "Invalid commit")
        require(isinstance(self.artifact, str) and DIGEST.fullmatch(self.artifact),
                "Invalid artifact digest")
        require(isinstance(self.run, str) and RUN.fullmatch(self.run),
                "Invalid run identifier")

    def fields(self):
        return {"commit": self.commit, "artifact": self.artifact, "run": self.run}


@dataclass(frozen=True)
class Verdict:
    status: str
    reasons: tuple[str, ...]
    release_authorized: bool = False


def allowed_action(role, action):
    """Deny-by-default simulation policy; never a provider permission check."""
    if not isinstance(role, str) or not isinstance(action, str):
        return False
    return action in {
        "implementer": {"propose_patch", "read_public_evidence"},
        "verifier": {"run_checks", "attest_evidence"},
        "controller": {"evaluate_evidence", "simulate_release"},
    }.get(role, set())


class EvidenceAuthority:
    def __init__(self, key: bytes):
        require(type(key) is bytes and len(key) >= 32, "Verifier key too short")
        self._key = key

    def _mac(self, payload):
        return hmac.new(self._key, canonical(payload), hashlib.sha256).hexdigest()

    def attest(self, subject, stage, status, report_digest, *, issued_at):
        """Trusted caller only: bind a completed check to its evidence digest."""
        require(stage in STAGES, "Unknown stage")
        require(status in ("PASS", "FAIL"), "Invalid check status")
        require(isinstance(report_digest, str) and DIGEST.fullmatch(report_digest),
                "Invalid report digest")
        require(type(issued_at) is int and issued_at >= 0, "Invalid issue time")
        payload = {"schema": SCHEMA, **subject.fields(), "stage": stage,
                   "status": status, "report_digest": report_digest,
                   "issued_at": issued_at}
        return {"payload": payload, "mac": self._mac(payload)}

    def evaluate(self, subject: Subject, envelopes: Iterable, report_bytes: dict,
                 *, now: int):
        """Require exactly one valid attestation and matching report per stage.

        The caller supplies the trusted subject and clock. Byte-level digest
        verification does not establish semantic correctness of the reports.
        """
        require(type(now) is int and now >= 0, "Invalid evaluation time")
        reasons = []
        seen = set()
        fields = {"schema", "commit", "artifact", "run", "stage", "status",
                  "report_digest", "issued_at"}
        for envelope in envelopes:
            try:
                require(type(envelope) is dict and set(envelope) == {"payload", "mac"},
                        "Malformed envelope")
                payload, mac = envelope["payload"], envelope["mac"]
                require(type(payload) is dict and set(payload) == fields,
                        "Malformed evidence payload")
                require(isinstance(mac, str) and DIGEST.fullmatch(mac),
                        "Malformed attestation MAC")
                require(hmac.compare_digest(self._mac(payload), mac),
                        "Invalid attestation MAC")
                require(type(payload["schema"]) is int and payload["schema"] == SCHEMA,
                        "Unsupported evidence schema")
                require(all(payload[k] == v for k, v in subject.fields().items()),
                        "Evidence subject mismatch")
                stage = payload["stage"]
                require(stage in STAGES, "Unknown evidence stage")
                require(stage not in seen, "Duplicate evidence stage")
                seen.add(stage)
                stamp = payload["issued_at"]
                require(type(stamp) is int and 0 <= stamp <= now and now - stamp <= MAX_AGE,
                        "Expired or future evidence")
                report = report_bytes.get(stage)
                require(type(report) is bytes, "Missing report bytes")
                require(hashlib.sha256(report).hexdigest() == payload["report_digest"],
                        "Report digest mismatch")
                require(payload["status"] == "PASS", "Check did not pass")
            except (ValueError, TypeError, OverflowError):
                # Never reflect untrusted content or secrets into a verdict.
                reasons.append("Invalid or unsuccessful stage evidence")
        if seen != set(STAGES):
            reasons.append("Incomplete required evidence inventory")
        if set(report_bytes) != set(STAGES):
            reasons.append("Unexpected or missing report inventory")
        return Verdict("BLOCKED" if reasons else "EVIDENCE_ACCEPTED", tuple(reasons))
