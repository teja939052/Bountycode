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

from scripts.export_public_content import APPROVALS, approved_rows, collect, pack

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
            if name != "manifest.json" and not (
                p.parent == directory / "objects"
                and p.suffix == ".json"
                and len(p.stem) == 64
                and all(c in "0123456789abcdef" for c in p.stem)
            ):
                raise ValueError("Unexpected public pack file: " + name)
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            if name != "manifest.json" and p.stem != digest:
                raise ValueError("Invalid public object hash: " + name)
            files[name] = digest
    if "manifest.json" not in files:
        raise ValueError("Missing content manifest")
    return files


def verify_items(items, directory, min_questions=1, min_lessons=1):
    if min_questions < 1 or min_lessons < 1:
        raise ValueError("Public release floors must be positive")
    counts = Counter(item["kind"] for item in items)
    if counts["question"] < min_questions or counts["lesson"] < min_lessons:
        raise ValueError(
            f"Insufficient approved public content: {counts['question']} questions, "
            f"{counts['lesson']} lessons"
        )
    with TemporaryDirectory() as tmp:
        expected = Path(tmp) / "content"
        manifest = pack(items, expected)
        actual_files = inventory(directory)
        expected_files = inventory(expected)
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
            "files": len(actual_files), "release_authorized": False}


async def check(directory, min_questions, min_lessons):
    rows = approved_rows(json.loads(APPROVALS.read_text(encoding="utf-8")))
    items = await collect(rows) if rows else []
    return verify_items(items, directory, min_questions, min_lessons)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DEFAULT_PACK)
    parser.add_argument("--min-questions", type=int, default=1)
    parser.add_argument("--min-lessons", type=int, default=1)
    args = parser.parse_args()
    try:
        result = asyncio.run(check(args.directory, args.min_questions, args.min_lessons))
    except Exception as exc:
        # Avoid dumping database URLs, credentials or private question content.
        print(json.dumps({"status": "NOT_VERIFIED", "error_type": type(exc).__name__,
                          "release_authorized": False}))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
