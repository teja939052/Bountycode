"""Split a recovered candidate packet into versioned domain banks."""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
from typing import Any, Sequence


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Split a recovered candidate packet into domain banks.")
    parser.add_argument("--bank", type=Path, default=Path("app/data/candidates/question_recovery_v1.json"))
    parser.add_argument("--output", type=Path, default=Path("app/data/candidates/question_recovery_v1"))
    return parser


def _safe_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_") or "other"


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    data = json.loads(args.bank.resolve().read_text(encoding="utf-8"))
    candidates = data.get("candidates", data.get("questions", []))
    if not isinstance(candidates, list):
        raise SystemExit("candidate packet contains no candidates list")
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        domain = str(candidate.get("domain") or candidate.get("mapping", {}).get("domain") or "other")
        groups[domain].append(candidate)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    files: dict[str, dict[str, Any]] = {}
    common = {
        key: value for key, value in data.items()
        if key not in {"candidates", "questions"}
    }
    for domain, rows in sorted(groups.items()):
        name = _safe_name(domain) + ".json"
        payload = {
            **common,
            "domain": domain,
            "summary": {
                **(data.get("summary") or {}),
                "selected_domain": domain,
                "emitted_candidates": len(rows),
            },
            "questions": rows,
        }
        target = output / name
        target.write_text(json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        files[domain] = {"path": name, "count": len(rows)}
    manifest = {
        **common,
        "bank_layout": "one versioned JSON bank per mapped canonical domain",
        "summary": {
            **(data.get("summary") or {}),
            "domain_bank_count": len(files),
            "domain_bank_files": files,
        },
        "candidate_files": files,
        "content_policy": data.get("content_policy", {}),
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"output": output.as_posix(), "domain_banks": files}, sort_keys=True))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
