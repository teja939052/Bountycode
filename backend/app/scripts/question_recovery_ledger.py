"""CLI for the deterministic, read-only question recovery ledger."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Sequence

try:  # Works as ``python -m app.scripts...`` and as a file path.
    from app.services.question_recovery_ledger import build_recovery_ledger
except ModuleNotFoundError:  # pragma: no cover - exercised by file-path CLI.
    backend = Path(__file__).resolve().parents[2]
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from app.services.question_recovery_ledger import build_recovery_ledger


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Emit a deterministic, read-only per-record recovery ledger over inventory-discovered sources."
    )
    parser.add_argument(
        "--backend-root",
        type=Path,
        help="backend root containing app/ (defaults to the installed backend root)",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=500,
        help="records per processing batch (500-1000, default 500)",
    )
    parser.add_argument(
        "--batch-selector",
        "--batch",
        dest="batch_selector",
        default="all",
        metavar="SELECTOR",
        help="global batch selector: all, N, N:M (half-open), or N-M (inclusive)",
    )
    parser.add_argument("--offset", type=int, default=0, help="number of selected records to skip")
    parser.add_argument("--limit", type=int, help="maximum number of selected records to emit")
    parser.add_argument("--pretty", action="store_true", help="indent JSON output")
    parser.add_argument("--output", type=Path, help="optional ledger output path; stdout remains the default")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        ledger = build_recovery_ledger(
            backend_root=args.backend_root,
            batch_size=args.batch_size,
            batch_selector=args.batch_selector,
            offset=args.offset,
            limit=args.limit,
        )
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))

    rendered = json.dumps(ledger, indent=2 if args.pretty else None, sort_keys=True, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":  # pragma: no cover - covered through main in tests.
    raise SystemExit(main())
