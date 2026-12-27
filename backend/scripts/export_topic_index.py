"""Export the public topic-name index from the authoritative skill taxonomy.

This artifact contains labels only, never release eligibility, answers,
student records, paid content or an alternative curriculum.
Run from any directory; --check verifies the checked-in CDN artifact.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
from app.services.skill_taxonomy import CANONICAL_SKILL_DOMAINS, all_canonical_ids

DESTINATION = BACKEND.parent / "frontend/public/content/topics.json"


def build_index():
    labels = {
        f"{domain}.{skill}": label
        for domain, skills in CANONICAL_SKILL_DOMAINS.items()
        for skill, label in skills.items()
    }
    if set(labels) != set(all_canonical_ids()):
        raise ValueError("Canonical index coverage differs from taxonomy")
    if any(not isinstance(label, str) or not label.strip() for label in labels.values()):
        raise ValueError("Blank canonical topic label")
    return {
        "schema": 1,
        "kind": "canonical-topic-labels",
        "count": len(labels),
        "labels": dict(sorted(labels.items())),
    }


def write_index(destination, document):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=destination.parent, delete=False
        ) as handle:
            temp = Path(handle.name)
            json.dump(document, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(temp, destination)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    expected = build_index()
    if args.check:
        if json.loads(DESTINATION.read_text(encoding="utf-8")) != expected:
            raise SystemExit("Topic index stale: run backend/scripts/export_topic_index.py")
    else:
        write_index(DESTINATION, expected)
    print(f"Canonical public topics: {expected['count']}")


if __name__ == "__main__":
    main()
