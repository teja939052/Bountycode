"""Run the deterministic full-bank question content production pass."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Sequence

try:
    from app.services.question_content_production import (
        DEFAULT_OUTPUT_DIR,
        emit_artifacts,
        process_committed_bank,
    )
except ModuleNotFoundError:  # pragma: no cover - direct file invocation
    backend = Path(__file__).resolve().parents[2]
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from app.services.question_content_production import (
        DEFAULT_OUTPUT_DIR,
        emit_artifacts,
        process_committed_bank,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Process all 10,000 corrected question candidates without database "
            "writes, trust promotion, or answer/provenance invention."
        )
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="repository backend root; defaults to the current checkout backend",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="versioned artifact directory, relative to --root when not absolute",
    )
    args = parser.parse_args(argv)

    result = process_committed_bank(args.root)
    backend = Path(args.root).resolve() if args.root is not None else Path(__file__).resolve().parents[2]
    output_dir = args.output_dir if args.output_dir.is_absolute() else backend / args.output_dir
    artifacts = emit_artifacts(result, output_dir, root=backend)
    print(json.dumps({
        "service_version": result["service_version"],
        "candidate_bank_version": result["candidate_bank_version"],
        "review_queue_version": result["review_queue_version"],
        "processed": result["processed"],
        "summary": result["summary"],
        "artifacts": artifacts,
    }, ensure_ascii=False, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover - exercised by the CLI
    raise SystemExit(main())
