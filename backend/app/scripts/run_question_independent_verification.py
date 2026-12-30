"""Build evidence-only deterministic verification for non-compiler questions.

The command reads the versioned correction bank and emits only candidate
identity, payload digest, bounded oracle results, and blocked reasons.  It
never emits answer keys or question content, changes trust state, writes a
database row, or makes a candidate servable.
"""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import os
import tempfile
import json
from pathlib import Path
import sys
from typing import Any, Sequence

try:
    from app.services.question_independent_verifier import SERVICE_VERSION, verify_candidates
    from app.services.question_materialized_bank import EXPECTED_MATERIALIZED_COUNT, load_materialized_candidates
except ModuleNotFoundError:  # pragma: no cover - direct file invocation
    backend = Path(__file__).resolve().parents[2]
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from app.services.question_independent_verifier import SERVICE_VERSION, verify_candidates
    from app.services.question_materialized_bank import EXPECTED_MATERIALIZED_COUNT, load_materialized_candidates


ARTIFACT_VERSION = "question-independent-verification-artifact.v2"
DEFAULT_OUTPUT = Path("docs/research/question_independent_verification_v2.json")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run bounded deterministic answer verification without promoting questions."
    )
    parser.add_argument("--backend-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--summary-output", type=Path, help="optional compact, metadata-only production review summary")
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
        "passed_by_oracle": dict(sorted(Counter(
            case["kind"] for record in records if record["status"] == "passed"
            for case in record["case_results"]
        ).items())),
        "blocked_by_reason": dict(sorted(Counter(
            record["blocked_reason"] for record in records if record["status"] != "passed"
        ).items())),
        "release_eligible": 0,
        "promotion_allowed": False,
    }


def _review_summary(candidates: list[dict[str, Any]], records: list[dict[str, Any]]) -> dict[str, Any]:
    from app.services.question_candidate_quality import validate_candidate
    from app.services.question_curriculum_alignment import align_question_candidates

    answers_passed = {r["candidate_id"] for r in records if r["status"] == "passed"}
    issues = Counter()
    passed_issues = Counter()
    all_prompts = Counter()
    passed_prompts = Counter()
    for candidate in candidates:
        payload = candidate["payload"]
        prompt = " ".join(str(payload.get("question") or payload.get("prompt") or "").casefold().split())
        if prompt:
            all_prompts[prompt] += 1
        codes = {issue["code"] for issue in validate_candidate(candidate)["issues"]}
        issues.update(codes)
        if candidate["candidate_id"] in answers_passed:
            if prompt:
                passed_prompts[prompt] += 1
            passed_issues.update(codes)
    return {
        "unique_normalized_prompt_counts": {
            "all": len(all_prompts),
            "answer_checked": len(passed_prompts),
        },
        "duplicate_normalized_prompt_rows": {
            "all": sum(count for count in all_prompts.values() if count > 1),
            "answer_checked": sum(count for count in passed_prompts.values() if count > 1),
        },
        "quality_issue_counts": dict(sorted(issues.items())),
        "answer_checked_quality_issue_counts": dict(sorted(passed_issues.items())),
        "curriculum_allocation": align_question_candidates(candidates)["summary"],
        "scope": "review signals only; not independent family assignment, human review, or publication",
    }


def _atomic_write(output: Path, artifact: dict[str, Any]) -> str:
    output.parent.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(artifact, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent, prefix=f".{output.name}.", delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(output)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
    return hashlib.sha256(encoded).hexdigest()


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    backend_root = args.backend_root.resolve()
    bank, candidates = load_materialized_candidates(backend_root)
    if len(candidates) != EXPECTED_MATERIALIZED_COUNT:
        raise ValueError("independent evidence requires the complete 10,000-question bank")
    records = verify_candidates(candidates)
    artifact = {
        "artifact_version": ARTIFACT_VERSION,
        "service_version": SERVICE_VERSION,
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
    artifact_hash = _atomic_write(output, artifact)
    if args.summary_output:
        summary_path = args.summary_output if args.summary_output.is_absolute() else backend_root / args.summary_output
        summary = {
            "artifact_version": ARTIFACT_VERSION,
            "service_version": SERVICE_VERSION,
            "evidence_sha256": artifact_hash,
            "content": artifact["content"],
            "policy": artifact["policy"],
            "summary": artifact["summary"],
            "review": _review_summary(candidates, records),
        }
        _atomic_write(summary_path, summary)
    print(json.dumps({"artifact_path": str(output), "artifact_sha256": artifact_hash, **artifact["summary"]}, sort_keys=True))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
