"""Safe operator-facing diagnostics for the experimental candidate sandbox."""
import json
from bountyops_sandbox import CandidateSandbox, isolation_diagnostics

def report():
    probe = CandidateSandbox(enabled=True).probe()
    return {"checks": isolation_diagnostics(), "probe_status": probe.status,
            "failure_stage": probe.failure_stage or None,
            "failure_code": probe.failure_code or None,
            "release_authorized": False}

if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2))
