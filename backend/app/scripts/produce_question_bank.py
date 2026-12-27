"""Run the complete deterministic production pass and write review artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Sequence

try:
    from app.services.question_production_pipeline import process_committed_bank
except ModuleNotFoundError:  # pragma: no cover - direct file invocation
    backend = Path(__file__).resolve().parents[2]
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    from app.services.question_production_pipeline import process_committed_bank


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Process every recovered candidate through production gates.")
    parser.add_argument("--backend-root", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--queue", type=Path)
    args = parser.parse_args(argv)
    backend = (args.backend_root or Path(__file__).resolve().parents[2]).resolve()
    report_path = (args.report or backend / "docs/research/question_production_v1_report.json").resolve()
    queue_path = (args.queue or backend / "docs/research/question_review_queue_v1.jsonl").resolve()
    result = process_committed_bank(backend)
    report = {key: value for key, value in result.items() if key != "records"}
    report["content_policy"] = {
        "trust_status": "UNVERIFIED",
        "serving_status": "QUARANTINED",
        "release_eligible": 0,
        "human_review_required": True,
        "payload_mutated": False,
        "database_accessed": False,
        "no_llm": True,
    }
    compiler_counts = result["summary"].get("compiler_execution_counts", {})
    report["compiler_validation"] = {
        "applicable_records": sum(compiler_counts.values()),
        "checked": compiler_counts.get("passed", 0) + compiler_counts.get("failed", 0),
        "passed": compiler_counts.get("passed", 0),
        "failed": compiler_counts.get("failed", 0),
        "pending": compiler_counts.get("pending", 0),
        "invalidated_prior_evidence": result["summary"].get("execution_invalidated_counts", {}),
        "release_eligible": 0,
        "evidence_policy": "strict_contract_and_case_evidence; no stdin_stdout_downgrade",
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    queue_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    with queue_path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in result["records"]:
            handle.write(json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(json.dumps({"report": report_path.as_posix(), "queue": queue_path.as_posix(), **result["summary"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
