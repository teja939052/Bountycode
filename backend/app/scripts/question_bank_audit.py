"""CLI for the read-only versioned question-bank audit."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Sequence

try:  # Works both as ``python -m app.scripts...`` and as a file path.
    from app.services.question_bank_audit import (
        DEFAULT_BATCH_SIZE,
        DEFAULT_MAX_EXAMPLES,
        MAX_BATCH_SIZE,
        MIN_BATCH_SIZE,
        audit_question_banks,
    )
except ModuleNotFoundError:  # pragma: no cover - exercised by the file-path CLI.
    backend = Path(__file__).resolve().parents[2]
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from app.services.question_bank_audit import (
        DEFAULT_BATCH_SIZE,
        DEFAULT_MAX_EXAMPLES,
        MAX_BATCH_SIZE,
        MIN_BATCH_SIZE,
        audit_question_banks,
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inventory and audit governed versioned question banks without database access or mutations."
    )
    parser.add_argument(
        "--backend-root",
        type=Path,
        help="backend root containing app/ (defaults to the installed backend root)",
    )
    parser.add_argument(
        "--bank",
        action="append",
        dest="banks",
        metavar="PATH",
        help="audit an explicit bank path; repeat to select multiple banks instead of the governance registry",
    )
    parser.add_argument(
        "--include-offline-artifacts",
        action="store_true",
        help="also audit OFFLINE_PIPELINE_ARTIFACTS (reports are intentionally not treated as question lists)",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=DEFAULT_BATCH_SIZE,
        help=f"records per batch ({MIN_BATCH_SIZE}-{MAX_BATCH_SIZE}, default {DEFAULT_BATCH_SIZE})",
    )
    parser.add_argument(
        "--max-examples",
        type=int,
        default=DEFAULT_MAX_EXAMPLES,
        help=f"maximum issue examples in output (default {DEFAULT_MAX_EXAMPLES})",
    )
    parser.add_argument("--pretty", action="store_true", help="indent JSON output")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        report = audit_question_banks(
            args.banks,
            backend_root=args.backend_root,
            batch_size=args.batch_size,
            include_offline_artifacts=args.include_offline_artifacts,
            max_examples=args.max_examples,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    json.dump(report, sys.stdout, indent=2 if args.pretty else None, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":  # pragma: no cover - covered through main in tests.
    raise SystemExit(main())
