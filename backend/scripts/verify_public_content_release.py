"""Verify the reviewed public content pack without publishing or changing it.

Run from backend with the normal read-only content database configuration:
    python -m scripts.verify_public_content_release
This checks CDN packaging, not the full private question bank or product approval.
"""
import argparse
import asyncio
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.export_public_content import APPROVALS, approved_rows, collect, pack, MAX_BYTES
from scripts.export_topic_index import build_index

DEFAULT_PACK = Path(__file__).resolve().parents[2] / "frontend/public/content"


def inventory(directory):
    """Compare exact file identities and bytes; reject links and foreign files."""
    if not directory.is_dir() or directory.is_symlink():
        raise ValueError("Missing or symlinked pack directory")
    files = {}
    import hashlib
    for p in directory.rglob("*"):
        if p.is_symlink():
            raise ValueError("Symlink in content pack")
        if p.is_file():
            name = p.relative_to(directory).as_posix()
            if name not in {"manifest.json", "topics.json"} and not (
                p.parent == directory / "objects"
                and p.suffix == ".json"
                and len(p.stem) == 64
                and all(c in "0123456789abcdef" for c in p.stem)
            ):
                raise ValueError("Unexpected public pack file: " + name)
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            if name not in {"manifest.json", "topics.json"} and p.stem != digest:
                raise ValueError("Invalid public object hash: " + name)
            files[name] = digest
    if "manifest.json" not in files:
        raise ValueError("Missing content manifest")
    return files


class InsufficientPublicContent(ValueError):
    """Safe aggregate diagnostics; never exposes question or approval details."""

    def __init__(self, counts, min_questions, min_lessons, stage):
        self.report = {
            "status": "NOT_VERIFIED",
            "error_type": type(self).__name__,
            "stage": stage,
            "questions": counts["question"],
            "lessons": counts["lesson"],
            "min_questions": min_questions,
            "min_lessons": min_lessons,
            "missing_questions": max(0, min_questions - counts["question"]),
            "missing_lessons": max(0, min_lessons - counts["lesson"]),
            "release_authorized": False,
        }
        super().__init__(
            f"Insufficient approved public content: {counts['question']} questions, "
            f"{counts['lesson']} lessons"
        )


def require_floors(counts, min_questions, min_lessons, stage):
    if type(min_questions) is not int or type(min_lessons) is not int or min_questions < 1 or min_lessons < 1:
        raise ValueError("Public release floors must be positive")
    if counts["question"] < min_questions or counts["lesson"] < min_lessons:
        raise InsufficientPublicContent(counts, min_questions, min_lessons, stage)


class InsufficientVisualCoverage(ValueError):
    def __init__(self, questions, visual_questions, required_percent):
        self.report = {
            "status": "NOT_VERIFIED", "error_type": type(self).__name__,
            "stage": "resolved_public_visual_inventory",
            "questions": questions, "questions_with_neutral_visual": visual_questions,
            "min_visual_percent": required_percent,
            "missing_visual_questions": max(0, (questions * required_percent + 99) // 100 - visual_questions),
            "release_authorized": False,
        }
        super().__init__("Insufficient reviewed public neutral visuals")


def verify_items(items, directory, min_questions=1, min_lessons=1, *, min_visual_percent=0,
                 require_topics=False):
    counts = Counter(item["kind"] for item in items)
    require_floors(counts, min_questions, min_lessons, "resolved_approved_inventory")
    if type(min_visual_percent) is not int or not 0 <= min_visual_percent <= 100:
        raise ValueError("Visual coverage floor must be an integer percentage")
    # Only resolved, reviewed projections reach here; validate every payload
    # at the sink before counting its neutral frame as coverage.
    from scripts.export_public_content import validate_projection
    for item in items:
        validate_projection(item)
    visual_questions = sum(item["kind"] == "question" and "neutral" in item for item in items)
    if visual_questions * 100 < counts["question"] * min_visual_percent:
        raise InsufficientVisualCoverage(counts["question"], visual_questions, min_visual_percent)
    with TemporaryDirectory() as tmp:
        expected = Path(tmp) / "content"
        manifest = pack(items, expected)
        actual_files = inventory(directory)
        expected_files = inventory(expected)
        # The standalone topic exporter uses pretty JSON, while the pack
        # exporter uses compact canonical JSON. Both must contain precisely
        # the authoritative taxonomy; do not compare their formatting.
        topic_file = directory / "topics.json"
        if require_topics or "topics.json" in actual_files:
            if "topics.json" not in actual_files or topic_file.stat().st_size > MAX_BYTES:
                raise ValueError("Missing or oversized canonical topic index")
            if json.loads(topic_file.read_bytes()) != build_index():
                raise ValueError("Canonical topic index differs from taxonomy")
            actual_files.pop("topics.json")
        if actual_files != expected_files:
            missing = sorted(expected_files.keys() - actual_files.keys())
            extra = sorted(actual_files.keys() - expected_files.keys())
            changed = sorted(k for k in expected_files.keys() & actual_files.keys()
                             if actual_files[k] != expected_files[k])
            raise ValueError(
                f"Public pack differs from approved sources: missing={len(missing)}, "
                f"extra={len(extra)}, changed={len(changed)}"
            )
    return {"status": "PASS", "questions": counts["question"],
            "lessons": counts["lesson"], "manifest_count": manifest["count"],
            "files": len(actual_files) + int(topic_file.is_file()),
            "questions_with_neutral_visual": visual_questions,
            "questions_without_neutral_visual": counts["question"] - visual_questions,
            "canonical_topic_index_verified": topic_file.is_file(),
            "release_authorized": False}


async def check(directory, min_questions, min_lessons, *, min_visual_percent=0):
    rows = approved_rows(json.loads(APPROVALS.read_text(encoding="utf-8")))
    # Fail before connecting to the database if the approval manifest cannot
    # possibly meet the requested public release floors. Manifest rows are not
    # proof of a current release; collect() and exact pack verification follow.
    require_floors(Counter(kind for kind, _ in rows), min_questions, min_lessons,
                   "approval_manifest")
    items = await collect(rows)
    return verify_items(items, directory, min_questions, min_lessons,
                        min_visual_percent=min_visual_percent, require_topics=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DEFAULT_PACK)
    parser.add_argument("--min-questions", type=int, default=1)
    parser.add_argument("--min-lessons", type=int, default=1)
    parser.add_argument("--min-visual-percent", type=int, choices=range(101), default=0,
                        metavar="0-100", help="Required reviewed neutral visual coverage")
    args = parser.parse_args()
    try:
        result = asyncio.run(check(args.directory, args.min_questions, args.min_lessons,
                                   min_visual_percent=args.min_visual_percent))
    except (InsufficientPublicContent, InsufficientVisualCoverage) as exc:
        print(json.dumps(exc.report, sort_keys=True))
        return 1
    except Exception as exc:
        # Avoid dumping database URLs, credentials or private question content.
        print(json.dumps({"status": "NOT_VERIFIED", "error_type": type(exc).__name__,
                          "release_authorized": False}))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
