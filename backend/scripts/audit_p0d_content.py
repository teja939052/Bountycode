"""Print a read-only P0-D content inventory as JSON.

Usage from ``backend``:
    python scripts/audit_p0d_content.py

The output is evidence for review only. It cannot promote, publish, or write
question content, and it cannot replace the PostgreSQL release gate.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.content_audit import audit_registered_banks
from app.services.question_governance import TRUST_STATES


REPORT_SCHEMA_VERSION = 1


def build_report(backend_root: str | Path) -> dict:
    """Add a stable aggregate envelope around the canonical read-only audit.

    ``audit_registered_banks`` remains the source of the per-bank evidence. This
    adapter only aggregates that evidence for release review; it never loads
    PostgreSQL, changes trust state, writes content, or declares a bank
    publishable.
    """
    inventory = audit_registered_banks(backend_root)
    banks = inventory["banks"]
    trust_states: Counter[str] = Counter()
    rejected_by_reason: Counter[str] = Counter()
    coding_contract: Counter[str] = Counter()

    for bank in banks:
        trust_states.update(bank.get("source_trust_states", {}))
        rejected_by_reason.update(bank.get("rejected_by_reason", {}))
        coding_contract.update(bank.get("coding_submission_case_contract", {}))

    return {
        "report_schema_version": REPORT_SCHEMA_VERSION,
        "authority": inventory["authority"],
        "trust_pipeline": {
            "states": list(TRUST_STATES),
            "release_requires": ["TRUSTED", "PUBLISHED", "exact_content_hash"],
            "source_labels_authorize_release": False,
            "writes_question_content": False,
        },
        "summary": {
            "bank_count": inventory["bank_count"],
            "raw_records": sum(bank.get("total", 0) for bank in banks),
            "schema_rejected_records": sum(bank.get("schema_rejected", 0) for bank in banks),
            "parse_error_banks": sum(1 for bank in banks if bank.get("parse_error")),
            "source_marked_unapproved_records": sum(
                bank.get("source_marked_unapproved", 0) for bank in banks
            ),
            "source_trust_states": dict(sorted(trust_states.items())),
            "rejected_by_reason": dict(sorted(rejected_by_reason.items())),
            "coding_submission_case_contract": dict(sorted(coding_contract.items())),
            "coding_submission_case_contract_note": "Source case transport only; not execution, human review, or release readiness.",
            "duplicates": {
                "within_bank": {
                    "id_groups": sum(bank.get("duplicate_id_groups", 0) for bank in banks),
                    "id_rows": sum(bank.get("duplicate_id_rows", 0) for bank in banks),
                    "prompt_groups": sum(bank.get("duplicate_prompt_groups", 0) for bank in banks),
                    "prompt_rows": sum(bank.get("duplicate_prompt_rows", 0) for bank in banks),
                },
                "cross_bank": {
                    "id_groups": inventory["cross_bank_duplicate_id_groups"],
                    "prompt_groups": inventory["cross_bank_duplicate_prompt_groups"],
                },
                "counting_note": (
                    "ID and prompt duplicate dimensions are reported separately; "
                    "their group counts must not be added together."
                ),
            },
        },
        "banks": banks,
        "cross_bank_duplicate_id_groups": inventory["cross_bank_duplicate_id_groups"],
        "cross_bank_duplicate_prompt_groups": inventory["cross_bank_duplicate_prompt_groups"],
    }


def main() -> None:
    backend_root = Path(__file__).resolve().parents[1]
    print(json.dumps(build_report(backend_root), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
