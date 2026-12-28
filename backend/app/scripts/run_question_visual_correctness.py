"""Run the question-bound visual correctness verifier across the full bank."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from app.services.question_visual_correctness import verify_materialized_bank


def _write_atomic(path: Path, payload: dict[str, Any]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_bytes(encoded)
    temporary.replace(path)
    return hashlib.sha256(encoded).hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify question-bound visuals without changing trust state.")
    parser.add_argument(
        "--backend-root",
        type=Path,
        default=None,
        help="Backend directory containing app/data (defaults to this checkout's backend directory).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("docs/research/question_visual_correctness_v2.json"),
        help="Evidence artifact path, relative to --backend-root unless absolute.",
    )
    args = parser.parse_args(argv)
    root = (args.backend_root or Path(__file__).resolve().parents[2]).resolve()
    artifact = verify_materialized_bank(str(root))
    output = args.output if args.output.is_absolute() else root / args.output
    digest = _write_atomic(output.resolve(), artifact)
    print(json.dumps({"output": str(output.resolve()), "sha256": digest, **artifact["summary"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
