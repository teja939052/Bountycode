"""Run the strict four-language execution oracle over the selected question bank.

This command emits execution evidence only. It never changes a question payload,
trust state, publication state, or database row. A successful runtime result is
still automated evidence and remains behind the existing human-review gate.
"""

from __future__ import annotations

import argparse
import asyncio
from copy import deepcopy
import json
from pathlib import Path
import sys
from typing import Any, Iterable, Mapping, Sequence

try:
    from app.scripts.validate_recovered_candidates import RecoveredCandidateValidator
    from app.services.question_production_pipeline import load_selected_candidates
except ModuleNotFoundError:  # pragma: no cover - direct file invocation
    backend = Path(__file__).resolve().parents[2]
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from app.scripts.validate_recovered_candidates import RecoveredCandidateValidator
    from app.services.question_production_pipeline import load_selected_candidates


CERTIFICATION_VERSION = "question-execution-certification.v1"


def is_compiler_applicable(candidate: Mapping[str, Any]) -> bool:
    payload = candidate.get("payload") if isinstance(candidate.get("payload"), Mapping) else {}
    return (
        str(payload.get("type") or "").strip().lower() == "coding"
        or str(candidate.get("domain") or "").strip().lower() == "coding"
    )


def select_compiler_candidates(candidates: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    return [deepcopy(dict(candidate)) for candidate in candidates if is_compiler_applicable(candidate)]


def _evidence_row(candidate: Mapping[str, Any]) -> dict[str, Any]:
    payload = candidate.get("payload") if isinstance(candidate.get("payload"), Mapping) else {}
    evidence = candidate.get("execution_validation") if isinstance(candidate.get("execution_validation"), Mapping) else {}
    contract = evidence.get("contract") if isinstance(evidence.get("contract"), Mapping) else {}
    return {
        "candidate_id": candidate.get("candidate_id"),
        "question_id": payload.get("id"),
        "domain": candidate.get("domain"),
        "language": evidence.get("language") or payload.get("language"),
        "status": evidence.get("status", "pending"),
        "cases_available": evidence.get("cases_available", 0),
        "cases_checked": evidence.get("cases_checked", 0),
        "cases_passed": evidence.get("cases_passed", 0),
        "contract_kind": contract.get("kind"),
        "pending_reason_codes": list(evidence.get("pending_reason_codes", [])),
        "failure_reason_code": evidence.get("failure_reason_code"),
        "release_eligible": False,
    }


async def certify_candidates(
    candidates: Sequence[Mapping[str, Any]],
    *,
    workers: int = 4,
    timeout: int = 10,
) -> dict[str, Any]:
    selected = select_compiler_candidates(candidates)
    result = await RecoveredCandidateValidator(timeout=timeout).validate_candidates(
        selected, workers=workers
    )
    rows = [_evidence_row(candidate) for candidate in result["candidates"]]
    return {
        "certification_version": CERTIFICATION_VERSION,
        "processed": len(rows),
        "status_counts": result["status_counts"],
        "pending_reason_counts": result["pending_reason_counts"],
        "checked": result["checked"],
        "passed": result["passed"],
        "failed": result["failed"],
        "pending": result["pending"],
        "release_eligible": 0,
        "evidence_policy": "isolated_contract_preserving_execution; no trust transition",
        "records": rows,
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Certify compiler-applicable recovered questions.")
    parser.add_argument("--backend-root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, default=Path("docs/research/question_execution_certification_v1.json"))
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=int, default=10)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    backend_root = args.backend_root.resolve()
    manifest, candidates = load_selected_candidates(backend_root)
    report = asyncio.run(certify_candidates(candidates, workers=args.workers, timeout=args.timeout))
    report["content_version"] = f"{manifest['manifest_sha256'][:16]}"
    report["candidate_manifest"] = manifest
    output = (backend_root / args.output).resolve() if not args.output.is_absolute() else args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({key: value for key, value in report.items() if key not in {"records", "candidate_manifest"}}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
