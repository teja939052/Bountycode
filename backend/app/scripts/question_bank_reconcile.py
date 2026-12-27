"""CLI for the read-only, versioned question-bank reconciliation manifest."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Sequence

try:  # Works as ``python -m app.scripts...`` and as a file path.
    from app.services.question_bank_reconcile import (
        ALL_BATCHES,
        build_reconciliation_manifest,
    )
except ModuleNotFoundError:  # pragma: no cover - exercised by file-path CLI.
    backend = Path(__file__).resolve().parents[2]
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from app.services.question_bank_reconcile import (
        ALL_BATCHES,
        build_reconciliation_manifest,
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build a deterministic, read-only reconciliation manifest over governed question banks."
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
        help="reconcile an explicit bank path; repeat for multiple banks instead of the governance registry",
    )
    parser.add_argument(
        "--include-offline-artifacts",
        action="store_true",
        help="also include offline pipeline artifacts from the governance inventory",
    )
    parser.add_argument(
        "--inventory",
        "--inventory-mode",
        action="store_true",
        dest="inventory_mode",
        help=(
            "opt-in discovery of unregistered question-shaped JSON under app/data and app/content; "
            "emits hashes/counts only and quarantines every discovered source"
        ),
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=500,
        help="records per processing batch (500-1000, default 500)",
    )
    parser.add_argument(
        "--batch",
        "--batch-selector",
        dest="batch_selector",
        default=ALL_BATCHES,
        metavar="SELECTOR",
        help="global batch selector: all, N, N:M (half-open), or N-M (inclusive); default all",
    )
    parser.add_argument("--pretty", action="store_true", help="indent JSON output")
    parser.add_argument(
        "--output",
        type=Path,
        help="optional manifest output path; stdout remains the default",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if args.inventory_mode and args.banks:
        parser.error("--inventory cannot be combined with --bank")
    try:
        manifest = build_reconciliation_manifest(
            args.banks,
            backend_root=args.backend_root,
            batch_size=args.batch_size,
            batch_selector=args.batch_selector,
            include_offline_artifacts=args.include_offline_artifacts,
            inventory_mode=args.inventory_mode,
        )
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))

    rendered = json.dumps(manifest, indent=2 if args.pretty else None, sort_keys=True, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":  # pragma: no cover - covered through main in tests.
    raise SystemExit(main())
