"""Build the deterministic release-readiness artifact for the full question bank.

The command is review-only.  It reads versioned candidate files, evaluates all
10,000 records, and atomically writes an evidence artifact.  It never promotes
trust, changes serving metadata, writes PostgreSQL/MongoDB, or serves a
candidate.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
from typing import Any, Sequence

try:
    from app.services.question_release_readiness import process_materialized_bank
except ModuleNotFoundError:  # pragma: no cover - direct file invocation
    backend = Path(__file__).resolve().parents[2]
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from app.services.question_release_readiness import process_materialized_bank


DEFAULT_OUTPUT = Path("docs/research/question_release_readiness_v1.json")


def _write_atomic(path: Path, payload: dict[str, Any]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_bytes(encoded)
    temporary.replace(path)
    return hashlib.sha256(encoded).hexdigest()


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build the deterministic, review-only release-readiness artifact for all 10,000 candidates."
    )
    parser.add_argument("--backend-root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--compiler-evidence", type=Path, default=None)
    parser.add_argument("--independent-evidence", type=Path, default=None)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    backend_root = args.backend_root.resolve()
    artifact = process_materialized_bank(
        backend_root,
        compiler_evidence_path=args.compiler_evidence,
        independent_evidence_path=args.independent_evidence,
    )
    output = args.output.resolve() if args.output.is_absolute() else (backend_root / args.output).resolve()
    artifact_sha256 = _write_atomic(output, artifact)
    summary = artifact["summary"]
    print(
        json.dumps(
            {
                "artifact_version": artifact["artifact_version"],
                "service_version": artifact["service_version"],
                "artifact_path": str(output),
                "artifact_sha256": artifact_sha256,
                "processed": summary["processed"],
                "automated_checked": summary["automated_checked"],
                "unverified": summary["unverified"],
                "quarantined": summary["quarantined"],
                "release_eligible": summary["release_eligible"],
                "promotion_allowed": summary["promotion_allowed"],
                "policy": artifact["policy"],
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
