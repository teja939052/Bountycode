"""Read-only audit of private visual packets. Never publishes or changes source data.

Run from backend with python -m scripts.audit_visual_intake.
Use --packets-only to check packet shape without reading the source bank.
"""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path

from app.services.practice_visuals import frame, sequence, validate_visual_bundle
from app.services.question_release import digest

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = Path("app/data/intake/cresnel_v1/question_visual_drafts")
DSA_WORKBOOK = Path("app/data/intake/questions _json_files/BountyCode_DSA_500_Complete_Code_Draft.json")
DSA_TRACE = DIRECTORY / "dsa_workbook_trace_v1.json.gz"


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


def audit_dsa_workbook(root=ROOT):
    """Reconcile the existing DSA workbook and draft trace packet by exact bytes.

    This does not execute the authored programs, trust claims, approve walkthroughs,
    assign skills, or emit private source/answer/fixture bodies. The same existing
    source-skill review resolver provides non-authoritative mapping suggestions.
    """
    from app.services.practice_walkthrough import validate_walkthrough
    from app.services.skill_taxonomy import graph_skill_id
    from scripts.content_allocation import source_skill_review

    root = Path(root).resolve()
    raw = (root / DSA_WORKBOOK).read_bytes()
    source_blob = blob_hash(raw)
    document = json.loads(raw.decode("utf-8-sig"))
    if document.get("status") != "DRAFT_UNVERIFIED_UNPUBLISHED":
        raise ValueError("Unexpected DSA workbook status")
    rows = records(document)
    by_id = {q["id"]: q for q in rows}
    if len(by_id) != len(rows) or document.get("question_count") != len(rows):
        raise ValueError("Duplicate DSA workbook ID or count mismatch")
    if any(q.get("trust_state") != "UNVERIFIED" or q.get("serving_state") != "UNPUBLISHED"
           for q in rows):
        raise ValueError("Unexpected DSA workbook authorization")
    trace_raw = (root / DSA_TRACE).read_bytes()
    packet = json.loads(gzip.decompress(trace_raw))
    if packet.get("publication_authorized") is not False:
        raise ValueError("Unexpected DSA trace authorization")
    if not isinstance(packet.get("items"), list) or not isinstance(packet.get("blocked"), list):
        raise ValueError("Invalid DSA trace manifest")
    seen, shapes, blocked = set(), Counter(), Counter()
    mapping = Counter()
    for q in rows:
        mapping["exact_graph_skill"] += bool(graph_skill_id(q.get("skill_id")))
        review = source_skill_review(q, source_subject="dsa")
        candidates = review.get("candidate_skills", []) if review else []
        mapping["single_candidate" if len(candidates) == 1 else
                "ambiguous_candidates" if candidates else "no_candidate"] += 1
    for group in ("items", "blocked"):
        for trace in packet[group]:
            identity = trace.get("id")
            if identity in seen or identity not in by_id:
                raise ValueError("Duplicate or unknown DSA trace identity")
            seen.add(identity)
            q = by_id[identity]
            if (trace.get("source") != DSA_WORKBOOK.as_posix() or trace.get("source_blob") != source_blob
                    or trace.get("source_sha256") != digest(q)):
                raise ValueError("DSA trace source identity mismatch")
            if group == "blocked":
                if not isinstance(trace.get("reason"), str) or not trace["reason"].strip():
                    raise ValueError("Missing DSA blocked reason")
                blocked[trace["reason"]] += 1
                continue
            if trace.get("execution_verified") is not False:
                raise ValueError("DSA trace claims observed execution")
            proposal = trace.get("proposed_practice_walkthrough")
            # The proposal's own answer validates only structure. Never equate
            # it to a reference implementation or a verified grading key.
            usable_shape = isinstance(proposal, dict) and validate_walkthrough(
                proposal, proposal.get("answer"), expected_status="UNVERIFIED") is not None
            shapes["valid_shape" if usable_shape else "invalid_shape"] += 1
            shapes["literal_source_answer_match"] += bool(isinstance(proposal, dict)
                                                            and proposal.get("answer") == q.get("correct_answer"))
    if seen != set(by_id):
        raise ValueError("Missing DSA trace disposition")
    return {"source_blob": source_blob, "trace_blob": blob_hash(trace_raw), "source_items": len(rows),
            "source_digest_matches": len(seen), "draft_trace_items": len(packet["items"]),
            "blocked_items": len(packet["blocked"]), "blocked_reasons": dict(blocked),
            "walkthrough_shape_only": dict(shapes), "skill_review_only": dict(mapping),
            "execution_verified": 0, "publication_authorized": False}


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


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--packets-only", action="store_true")
    modes.add_argument("--dsa-workbook-only", action="store_true", help="Reconcile exact DSA workbook/trace digests, shapes and existing skill review hints without reading other banks")
    args = parser.parse_args()
    report = audit_dsa_workbook() if args.dsa_workbook_only else audit(packets_only=args.packets_only)
    print(json.dumps(report, indent=2))
    raise SystemExit(1 if report.get("issues") or report.get("walkthrough_shape_only", {}).get("invalid_shape") else 0)


if __name__ == "__main__":
    main()
