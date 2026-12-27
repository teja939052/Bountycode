"""Recover real question payloads into a versioned, release-gated candidate bank.

This command is intentionally separate from the read-only inventory ledger. It
loads the full discovered inventory, applies only deterministic schema repairs,
deduplicates globally, and writes content candidates to a versioned file under
``app/data``. The output is never registered as a release bank and every row is
explicitly unverified/quarantined until the PostgreSQL release workflow grants
the required trust state.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Sequence

try:
    from app.services.question_candidate_recovery import recover_candidate_bank
except ModuleNotFoundError:  # pragma: no cover - file-path invocation
    backend = Path(__file__).resolve().parents[2]
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from app.services.question_candidate_recovery import recover_candidate_bank


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Recover normalized question payloads into a quarantined candidate bank."
    )
    parser.add_argument("--backend-root", type=Path)
    parser.add_argument(
        "--batch-size", type=int, default=1000,
        help="full-inventory processing batch size (500-1000; default 1000)",
    )
    parser.add_argument(
        "--limit", type=int, default=10000,
        help="maximum globally deduplicated candidates to select (default 10000)",
    )
    parser.add_argument(
        "--output", type=Path,
        help="candidate JSON path (default app/data/candidates/question_recovery_v1.json)",
    )
    parser.add_argument(
        "--report", type=Path,
        help="summary JSON path (default backend/docs/research/question_recovery_v1_report.json)",
    )
    parser.add_argument("--pretty", action="store_true")
    return parser


def _default_paths(backend_root: Path) -> tuple[Path, Path]:
    return (
        backend_root / "app" / "data" / "candidates" / "question_recovery_v1.json",
        backend_root / "docs" / "research" / "question_recovery_v1_report.json",
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    backend_root = (args.backend_root or Path(__file__).resolve().parents[2]).resolve()
    output_default, report_default = _default_paths(backend_root)
    output = (args.output or output_default).resolve()
    report = (args.report or report_default).resolve()
    try:
        result = recover_candidate_bank(
            backend_root=backend_root,
            batch_size=args.batch_size,
            limit=args.limit,
        )
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))

    records = result.get("questions", result.get("candidates")) if isinstance(result, dict) else None
    if not isinstance(result, dict) or not isinstance(records, list):
        parser.error("recovery service returned no candidate question payloads")
    # Keep one canonical collection in the versioned artifact.  Older callers
    # may still return the compatibility alias, but writing both keys doubles
    # the payload and creates two apparent copies of every question.
    result["candidates"] = records
    result.pop("questions", None)
    output.parent.mkdir(parents=True, exist_ok=True)
    report.parent.mkdir(parents=True, exist_ok=True)
    rendered = json.dumps(result, indent=2 if args.pretty else None,
                          sort_keys=True, ensure_ascii=False) + "\n"
    output.write_text(rendered, encoding="utf-8")
    summary: dict[str, Any] = {
        "bank_path": output.as_posix(),
        "report_version": "question-recovery-report.v1",
        "summary": result.get("summary", {}),
        "source_inventory": result.get("source_inventory", result.get("inventory", {})),
        "validation_counts": result.get("validation_counts", {}),
        "mapping_counts": result.get("mapping_counts", {}),
        "content_policy": result.get("content_policy", {}),
    }
    report.write_text(json.dumps(summary, indent=2 if args.pretty else None,
                                 sort_keys=True, ensure_ascii=False) + "\n",
                      encoding="utf-8")
    print(json.dumps(summary, indent=2 if args.pretty else None,
                     sort_keys=True, ensure_ascii=False))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
