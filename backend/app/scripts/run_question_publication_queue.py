"""Emit the safe human-review queue for the complete materialized bank."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from app.services.question_publication_queue import build_materialized_publication_queue


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build a non-servable question publication review queue.")
    parser.add_argument("--backend-root", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=Path("docs/research/question_publication_queue_v1.json"))
    args = parser.parse_args(argv)
    root = (args.backend_root or Path(__file__).resolve().parents[2]).resolve()
    output = args.output if args.output.is_absolute() else root / args.output
    artifact = build_materialized_publication_queue(root)
    encoded = (json.dumps(artifact, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(f".{output.name}.tmp")
    temporary.write_bytes(encoded)
    temporary.replace(output)
    print(json.dumps({"output": str(output), "sha256": hashlib.sha256(encoded).hexdigest(), **artifact["summary"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
