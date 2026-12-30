"""Build evidence-only deterministic verification for non-compiler questions.

The command reads the versioned correction bank and emits only candidate
identity, payload digest, bounded oracle results, and blocked reasons.  It
never emits answer keys or question content, changes trust state, writes a
database row, or makes a candidate servable.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Sequence

try:
    from app.services.question_independent_verifier import verify_candidates
    from app.services.question_release_readiness import load_materialized_candidates
except ModuleNotFoundError:  # pragma: no cover - direct file invocation
    backend = Path(__file__).resolve().parents[2]
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from app.services.question_independent_verifier import verify_candidates
    from app.services.question_release_readiness import load_materialized_candidates


ARTIFACT_VERSION = "question-independent-verification-artifact.v1"
DEFAULT_OUTPUT = Path("docs/research/question_independent_verification_v1.json")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run bounded deterministic answer verification without promoting questions."
    )
    parser.add_argument("--backend-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser


def _summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    passed = sum(record.get("independent_correctness_verified") is True for record in records)
    blocked = len(records) - passed
    return {
        "records": len(records),
        "passed": passed,
        "blocked": blocked,
        "cases_checked": sum(int(record.get("cases_checked", 0) or 0) for record in records),
        "cases_passed": sum(
            sum(1 for case in record.get("case_results", []) if isinstance(case, dict) and case.get("status") == "passed")
            for record in records
        ),
        "release_eligible": 0,
        "promotion_allowed": False,
    }


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    backend_root = args.backend_root.resolve()
    bank, candidates = load_materialized_candidates(backend_root)
    records = verify_candidates(candidates)
    artifact = {
        "artifact_version": ARTIFACT_VERSION,
        "service_version": "question-independent-verifier.v1",
        "content": {
            "bank_version": bank.get("bank_version"),
            "manifest_path": bank.get("manifest_path"),
            "manifest_sha256": bank.get("manifest_sha256"),
            "materialized_count": len(candidates),
        },
        "policy": {
            "database_accessed": False,
            "llm_used": False,
            "payloads_emitted": False,
            "answers_emitted": False,
            "private_tests_emitted": False,
            "promotion_allowed": False,
            "release_eligible": False,
            "trust_transition_performed": False,
            "serving_status": "QUARANTINED",
        },
        "summary": _summary(records),
        "records": records,
    }
    output = args.output if args.output.is_absolute() else backend_root / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(artifact, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"artifact_path": str(output), **artifact["summary"]}, sort_keys=True))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
