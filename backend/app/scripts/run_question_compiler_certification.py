"""Run evidence-only compiler certification over the materialized bank."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Sequence

try:
    from app.services.question_compiler_certification import process_materialized_questions
except ModuleNotFoundError:  # pragma: no cover - direct file invocation
    backend = Path(__file__).resolve().parents[2]
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from app.services.question_compiler_certification import process_materialized_questions


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Certify compiler-applicable materialized questions without promoting trust.")
    parser.add_argument("--backend-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=int, default=10)
    parser.add_argument("--output", type=Path, help="optional safe JSON evidence artifact")
    return parser


def _summary(report: dict[str, Any]) -> dict[str, Any]:
    summary = report.get("summary") if isinstance(report.get("summary"), dict) else {}
    content = report.get("content") if isinstance(report.get("content"), dict) else {}
    return {
        "artifact_version": report.get("artifact_version"),
        "materialized_count": content.get("materialized_count"),
        "compiler_applicable_count": summary.get("compiler_applicable_count"),
        "records_count": summary.get("records_count"),
        "status_counts": summary.get("status_counts", {}),
        "language_counts": summary.get("language_counts", {}),
        "cases_available": summary.get("cases_available", 0),
        "cases_checked": summary.get("cases_checked", 0),
        "cases_passed": summary.get("cases_passed", 0),
        "count_reconciliation": summary.get("count_reconciliation", {}),
        "release_eligible": 0,
        "promotion_allowed": False,
    }


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    report = process_materialized_questions(args.backend_root.resolve(), workers=max(1, args.workers), timeout=max(1, args.timeout))
    if args.output is not None:
        output = args.output if args.output.is_absolute() else args.backend_root.resolve() / args.output
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(_summary(report), sort_keys=True))
    reconciliation = report.get("summary", {}).get("count_reconciliation", {})
    return 0 if all(value is True for value in reconciliation.values()) else 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
