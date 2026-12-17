"""Read-only release reconciliation. Never grants permission to retry a write."""
import argparse
import json
import re
from pathlib import Path

PHASES = ("STAGING", "MAIN_PROMOTION", "BACKEND", "FRONTEND")
ACK = {"STAGING": "STAGING_UPLOADED", "MAIN_PROMOTION": "MAIN_PROMOTED",
       "BACKEND": "BACKEND_REQUESTED", "FRONTEND": "FRONTEND_UPLOADED"}


def reconcile(journal, audit):
    """Classify journal evidence, not provider write permissions or ownership."""
    if journal.get("schema") != 1 or audit.get("schema") != 1:
        raise ValueError("Unsupported journal schema")
    commit = journal["commit"]
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Invalid candidate commit")
    if audit.get("phase") != "AUDIT_PASSED":
        raise ValueError("Successful read-only audit required")
    previous, current = journal["previous"], audit["deployments"]
    for snapshot in (previous, current):
        for key in ("render", "frontend", "staging"):
            row = snapshot[key]
            if not isinstance(row["id"], str) or not row["id"] or not re.fullmatch(
                    r"[0-9a-f]{40}", row["commit"]):
                raise ValueError("Invalid deployment identity")
    pending = set()
    for event in journal["events"]:
        phase = event["phase"]
        for name in PHASES:
            if phase == name + "_INTENT":
                pending.add(name)
            elif phase == ACK[name]:
                pending.discard(name)
    unchanged = all(previous[k] == current[k] for k in ("render", "frontend"))
    aligned = current["render"]["commit"] == current["frontend"]["commit"]
    candidate_live = aligned and current["render"]["commit"] == commit
    status = "MANUAL_REVIEW_REQUIRED"
    if not pending and candidate_live and journal.get("phase") == "RELEASE_SMOKE_PASSED":
        status = "CANDIDATE_LIVE_OBSERVED"
    elif unchanged and aligned:
        status = "PREVIOUS_PRODUCTION_OBSERVED"
    return {"status": status, "candidate": commit,
            "production_unchanged": unchanged, "production_aligned": aligned,
            "candidate_live": candidate_live, "unacknowledged_intents": sorted(pending),
            "release_authorized": False, "retry_authorized": False,
            "provider_operations": "NOT_EXECUTED"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journal", type=Path)
    parser.add_argument("audit", type=Path)
    args = parser.parse_args()
    try:
        result = reconcile(json.loads(args.journal.read_text()),
                           json.loads(args.audit.read_text()))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, "RECONCILIATION_INVALID: " + type(exc).__name__ + "\\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
