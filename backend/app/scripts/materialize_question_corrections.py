"""Materialize the complete versioned corrected candidate bank."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from app.services.question_correction_bank import materialize_question_corrections


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Materialize all selected question corrections without promotion or database writes."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="backend root; defaults to the repository backend directory",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="versioned output directory relative to the backend root",
    )
    args = parser.parse_args(argv)
    result = materialize_question_corrections(args.root, output_dir=args.output_dir)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover - exercised by the CLI
    raise SystemExit(main())
