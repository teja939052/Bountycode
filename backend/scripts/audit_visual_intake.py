"""Read-only audit of private visual packets. Never publishes or changes source data.

Run from backend with python -m scripts.audit_visual_intake.
Use --packets-only to check packet shape without reading the source bank.
Use --walkthroughs-only for recovered, source-bound parametric walkthroughs.
"""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re

from app.services.practice_visuals import frame, sequence, validate_visual_bundle
from app.services.practice_walkthrough import validate_walkthrough
from app.services.question_release import digest

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = Path("app/data/intake/cresnel_v1/question_visual_drafts")


def read_gzip(path):
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        return json.load(handle)


def records(document):
    if isinstance(document, list):
        return document
    if isinstance(document, dict) and isinstance(document.get("questions"), list):
        return document["questions"]
    if isinstance(document, dict) and isinstance(document.get("sections"), dict):
        return [q for section in document["sections"].values() for q in records(section)]
    raise ValueError("Unsupported question source")


def blob_hash(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def audit(root=ROOT, *, packets_only=False):
    root = Path(root).resolve()
    directory = root / DIRECTORY
    manifest = json.loads((directory / "v2/manifest.json").read_text(encoding="utf-8"))
    if manifest.get("schema") != 2 or manifest.get("publication_authorized") is not False:
        raise ValueError("Invalid private manifest")
    expected_batches = manifest.get("batches")
    if not isinstance(expected_batches, list) or len(expected_batches) != 5:
        raise ValueError("Invalid batch manifest")
    traces = {}
    for name in ("dsa_workbook_trace_v1.json.gz", "pseudocode_trace_v1.json.gz"):
        trace_pack = read_gzip(directory / name)
        if trace_pack.get("publication_authorized") is not False:
            raise ValueError("Invalid private trace packet")
        for trace in trace_pack["items"]:
            key = (name, trace["id"])
            if key in traces:
                raise ValueError("Duplicate trace identity")
            traces[key] = trace
    prior = read_gzip(directory / "rollout_v1.json.gz")
    if prior.get("publication_authorized") is not False:
        raise ValueError("Invalid private v1 packet")
    sources, seen, counts, issues = {}, set(), Counter(), []
    for batch in range(1, 6):
        packet = read_gzip(directory / f"v2/batch_{batch:02}.json.gz")
        if packet.get("schema") != 2 or packet.get("batch") != batch or packet.get("publication_authorized") is not False:
            raise ValueError("Invalid private batch")
        expected = expected_batches[batch - 1]
        if expected.get("batch") != batch or expected.get("count") != 2000 or digest(packet) != expected.get("sha256"):
            raise ValueError("Batch digest mismatch")
        if len(packet["items"]) != 2000:
            raise ValueError("Unexpected batch size")
        for item in packet["items"]:
            identity = item["id"]
            if identity in seen or item.get("review_status") != "UNVERIFIED" or item.get("publication_authorized") is not False or item.get("execution_verified") is not False:
                raise ValueError("Duplicate or incorrectly authorized packet item: " + identity)
            seen.add(identity)
            ref = item.get("private_trace_reference")
            if ref is not None:
                trace = traces.get((ref.get("archive"), ref.get("id")))
                if (not trace or any(trace.get(k) != item.get(k) for k in ("id", "source", "source_blob", "source_sha256"))
                        or ref.get("source_sha256") != item.get("source_sha256") or trace.get("execution_verified") is not False):
                    raise ValueError("Invalid private trace binding: " + identity)
                counts["private_trace_references"] += 1
            binding = item["visual_binding"]
            counts[binding] += 1
            if binding not in ("existing_v1", "draft_v2"):
                raise ValueError("Unknown visual binding: " + identity)
            if binding == "draft_v2":
                visual = item.get("proposed_practice_visuals")
                hints = visual.get("hints") if isinstance(visual, dict) else None
                # Shape validation only. Proposed hints are not authored or approved here.
                if not isinstance(hints, list) or validate_visual_bundle(visual, ["proposed"] * len(hints), expected_status="UNVERIFIED") is None:
                    issues.append({"id": identity, "reason": "invalid_visual_shape"})
            elif packets_only:
                counts["existing_v1_requires_source"] += 1
            if not packets_only:
                name = item["source"]
                if name not in sources:
                    path = (root / name).resolve()
                    if not path.is_relative_to(root / "app/data"):
                        raise ValueError("Source outside intake")
                    raw = path.read_bytes()
                    sources[name] = (blob_hash(raw), records(json.loads(raw.decode("utf-8-sig"))))
                blob, rows = sources[name]
                index = item["source_index"]
                if blob != item["source_blob"] or type(index) is not int or not 0 <= index < len(rows):
                    raise ValueError("Source blob or index mismatch: " + identity)
                row = rows[index]
                if row.get("id") != identity or digest(row) != item["source_sha256"]:
                    raise ValueError("Source item mismatch: " + identity)
                if binding == "existing_v1":
                    visual = row.get("proposed_practice_visuals")
                    hints = row.get("hints") or item.get("proposed_hints") or []
                    if validate_visual_bundle(visual, hints, expected_status="UNVERIFIED") is None:
                        issues.append({"id": identity, "reason": "invalid_existing_visual_shape"})
    return {"items": len(seen), "bindings": dict(counts), "source_files_checked": len(sources),
            "packets_only": packets_only, "issues": issues, "publication_authorized": False}


def audit_walkthroughs(root=ROOT):
    """Verify private historical walkthroughs against exact current sources.

    No grading, registration, content normalization or publication. Recheck
    the actual source blob, identity, family, answer and current bounded display
    contract; never accept a draft as a HUMAN_REVIEWED walkthrough.
    """
    directory = Path(root).resolve() / DIRECTORY.parent
    seen = set()
    counts = Counter()
    issues = []
    for path in sorted((directory / "walkthroughs").glob("batch_*.json")):
        packet = json.loads(path.read_bytes())
        source = directory / "parametric" / path.name
        if not re.fullmatch(r"batch_\d+\.json", path.name) or not source.is_file():
            raise ValueError("Invalid or missing walkthrough source: " + path.name)
        raw = source.read_bytes()
        questions = json.loads(raw)
        if (packet.get("schema") != 1
                or packet.get("release_status") != "UNVERIFIED_UNPUBLISHED"
                or questions.get("release_status") != "UNVERIFIED_UNPUBLISHED"
                or packet.get("source_blob") != blob_hash(raw)
                or type(questions.get("batch")) is not int
                or path.name != f"batch_{questions['batch']:02d}.json"
                or packet.get("source_batch") != questions["batch"]
                or packet.get("family") != questions.get("family")):
            raise ValueError("Walkthrough source binding mismatch: " + path.name)
        rows = questions.get("questions")
        items = packet.get("items")
        if (not isinstance(rows, list) or not isinstance(items, list)
                or not 1 <= len(rows) <= 100 or len(rows) != len(items)):
            raise ValueError("Walkthrough/source count mismatch: " + path.name)
        by_id = {row["id"]: row for row in rows}
        if (len(by_id) != len(rows) or len({row["id"] for row in items}) != len(items)
                or set(by_id) != {row["id"] for row in items}):
            raise ValueError("Walkthrough/source identity mismatch: " + path.name)
        counts["packets"] += 1
        for item in items:
            identity = item["id"]
            q = by_id[identity]
            walk = item.get("proposed_practice_walkthrough")
            if (identity in seen or not isinstance(identity, str) or not identity
                    or q.get("trust_status") != "UNVERIFIED"
                    or q.get("serving_status") != "UNPUBLISHED"
                    or q.get("assessment_only") is not False
                    or q.get("family") != questions.get("family")
                    or q.get("companies") != []
                    or not isinstance(walk, dict)
                    or walk.get("review_status") != "UNVERIFIED"
                    or walk.get("answer") != q.get("correct_answer")):
                raise ValueError("Invalid private walkthrough identity or status: " + str(identity))
            seen.add(identity)
            counts["items"] += 1
            counts["frames"] += len(walk["frames"]) if isinstance(walk.get("frames"), list) else 0
            projection = validate_walkthrough(walk, q["correct_answer"], expected_status="UNVERIFIED")
            if (projection is None or projection.get("execution_verified") is not False
                    or validate_walkthrough(walk, q["correct_answer"]) is not None):
                issues.append({"id": identity, "reason": "invalid_or_authorized_walkthrough"})
            else:
                counts["valid_draft_walkthroughs"] += 1
    if not seen:
        raise ValueError("No recovered walkthroughs found")
    return {**dict(counts), "issues": issues, "publication_authorized": False}


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--packets-only", action="store_true")
    modes.add_argument("--walkthroughs-only", action="store_true")
    args = parser.parse_args()
    report = audit_walkthroughs() if args.walkthroughs_only else audit(packets_only=args.packets_only)
    print(json.dumps(report, indent=2))
    raise SystemExit(1 if report["issues"] else 0)


if __name__ == "__main__":
    main()
