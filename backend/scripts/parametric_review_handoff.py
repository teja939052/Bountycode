"""Explicit source-bound parametric review handoff; no database or publishing I/O.

From backend:
  python -m scripts.parametric_review_handoff packet --output /private/review.json
  python -m scripts.parametric_review_handoff stage --decisions /private/review.json --output /private/staged.json

A human reviewer edits the packet's decisions and evidence after independently
checking the exact source and, optionally, its teaching model. The operator
reviews the staged file and commits it to app/data/releases/parametric_review_candidates.json.
The existing single-question registration, automated, human, trust and publish
transitions still apply to the exact staged record hash. Never overwrite a live
source bank or treat this packet as publication permission.
"""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import unicodedata

from app.services.question_release import digest, normalize_question
from app.services.skill_taxonomy import is_canonical

ROOT = Path(__file__).resolve().parents[1] / "app/data/intake/cresnel_v1"
RELEASE_BANK = "app/data/releases/parametric_review_candidates.json"


def prompt_key(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def source_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def read_sources(root=ROOT):
    sources = {}
    prompts = set()
    for path in sorted((root / "parametric").glob("batch_*.json")):
        if not re.fullmatch(r"batch_\d+\.json", path.name):
            raise ValueError("Unexpected intake filename")
        raw = path.read_bytes()
        pack = json.loads(raw)
        if (pack.get("release_status") != "UNVERIFIED_UNPUBLISHED"
                or type(pack.get("batch")) is not int
                or path.name != f"batch_{pack['batch']:02d}.json"
                or not isinstance(pack.get("questions"), list)
                or len(pack["questions"]) != 20):
            raise ValueError("Invalid intake batch")
        teaching = {}
        wpath = root / "walkthroughs" / path.name
        if wpath.exists():
            wpack = json.loads(wpath.read_bytes())
            if (wpack.get("source_blob") != source_blob(raw)
                    or wpack.get("source_batch") != pack["batch"]
                    or wpack.get("family") != pack.get("family")
                    or wpack.get("release_status") != "UNVERIFIED_UNPUBLISHED"):
                raise ValueError("Walkthrough source binding mismatch")
            items = wpack["items"]
            teaching = {i["id"]: i["proposed_practice_walkthrough"] for i in items}
            if len(items) != 20 or len(teaching) != 20 or set(teaching) != {q["id"] for q in pack["questions"]}:
                raise ValueError("Walkthrough identity mismatch")
        for q in pack["questions"]:
            normalized = normalize_question(q)
            identity = q["id"]
            key = prompt_key(normalized["question"])
            binding = q.get("candidate_binding")
            if identity in sources or key in prompts:
                raise ValueError("Duplicate question identity or normalized prompt")
            if (q.get("family") != pack.get("family")
                    or q.get("trust_status") != "UNVERIFIED"
                    or q.get("serving_status") != "UNPUBLISHED"
                    or q.get("assessment_only") is not False
                    or q.get("companies") != []
                    or normalized["format"] != "single"
                    or "cognitive_check" in q or "cognitive_protocol" in q
                    or "practice_visuals" in q or "practice_walkthrough" in q
                    or not isinstance(binding, dict)
                    or set(binding) != {"skill_id", "version", "estimated_minutes"}
                    or not is_canonical(binding["skill_id"])
                    or binding["skill_id"] != q.get("skill_id")
                    or binding["estimated_minutes"] != q.get("estimated_minutes")
                    or type(binding["estimated_minutes"]) is not int
                    or not 1 <= binding["estimated_minutes"] <= 120
                    or not isinstance(binding["version"], str)
                    or not binding["version"].strip()):
                raise ValueError("Ineligible formative draft: " + identity)
            walk = teaching.get(identity)
            if walk is not None and (walk.get("review_status") != "UNVERIFIED"
                                      or walk.get("answer") != q.get("correct_answer")):
                raise ValueError("Invalid walkthrough draft")
            sources[identity] = (q, walk, path.name)
            prompts.add(key)
    if not sources:
        raise ValueError("No intake sources")
    return sources


def packet(sources):
    rows = []
    for identity, (q, walk, name) in sorted(sources.items()):
        rows.append({"id": identity, "batch": name, "source_sha256": digest(q),
                     "walkthrough_sha256": digest(walk) if walk is not None else None,
                     "skill_id": q["skill_id"], "family": q["family"],
                     "decision": "PENDING", "walkthrough_decision": "PENDING",
                     "reviewer": None, "reviewed_at": None, "review_evidence": None,
                     "walkthrough_evidence": None})
    return {"schema_version": 1, "mode": "review_only",
            "publication_authorized": False, "items": rows}


def _evidence(row, key):
    return isinstance(row.get(key), str) and bool(row[key].strip())


def stage(sources, decisions):
    if (not isinstance(decisions, dict) or decisions.get("schema_version") != 1
            or decisions.get("publication_authorized") is not False
            or decisions.get("mode") != "review_only"
            or not isinstance(decisions.get("items"), list)):
        raise ValueError("Invalid review packet")
    expected = {r["id"]: r for r in packet(sources)["items"]}
    seen, output = set(), []
    for row in decisions["items"]:
        identity = row["id"]
        if identity in seen or identity not in expected:
            raise ValueError("Duplicate or unknown review identity")
        seen.add(identity)
        binding = expected[identity]
        for key in ("batch", "source_sha256", "walkthrough_sha256", "skill_id", "family"):
            if row.get(key) != binding[key]:
                raise ValueError("Stale review binding: " + identity)
        decision, wd = row.get("decision"), row.get("walkthrough_decision")
        if decision not in {"PENDING", "REJECTED", "APPROVED"} or wd not in {"PENDING", "REJECTED", "APPROVED"}:
            raise ValueError("Invalid review decision")
        if decision != "APPROVED":
            if wd == "APPROVED":
                raise ValueError("Walkthrough approval requires approved question")
            continue
        if not all(_evidence(row, k) for k in ("reviewer", "reviewed_at", "review_evidence")):
            raise ValueError("Independent review evidence required")
        q, walk, _ = sources[identity]
        # New immutable release-candidate record, not a mutation of raw intake.
        # Its DB registration still begins UNVERIFIED/UNPUBLISHED. The source
        # quarantine flags remain in origin, never overridden on raw intake.
        item = deepcopy(q)
        item.pop("trust_status")
        item.pop("serving_status")
        item.pop("proposed_practice_visuals", None)
        item["review_state"] = "unverified"
        item["origin"] = {"source_batch": binding["batch"],
                          "source_sha256": binding["source_sha256"],
                          "source_trust_status": "UNVERIFIED",
                          "source_serving_status": "UNPUBLISHED",
                          "reviewer": row["reviewer"],
                          "reviewed_at": row["reviewed_at"],
                          "review_evidence": row["review_evidence"]}
        if wd == "APPROVED":
            if walk is None or not _evidence(row, "walkthrough_evidence"):
                raise ValueError("Exact walkthrough and separate evidence required")
            from app.services.practice_walkthrough import validate_walkthrough
            reviewed = {**deepcopy(walk), "review_status": "HUMAN_REVIEWED"}
            if validate_walkthrough(reviewed, q["correct_answer"]) is None:
                raise ValueError("Reviewed walkthrough contract is invalid")
            item["practice_walkthrough"] = reviewed
            item["origin"]["walkthrough_sha256"] = binding["walkthrough_sha256"]
            item["origin"]["walkthrough_evidence"] = row["walkthrough_evidence"]
        normalize_question(item)
        output.append(item)
    return {"schema_version": 1, "release_status": "UNVERIFIED_UNPUBLISHED",
            "questions": sorted(output, key=lambda x: x["id"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["packet", "stage"])
    parser.add_argument("--decisions", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    sources = read_sources()
    if args.action == "packet":
        result = packet(sources)
    else:
        if args.decisions is None:
            parser.error("--decisions required for stage")
        result = stage(sources, json.loads(args.decisions.read_text(encoding="utf-8")))
        if not result["questions"]:
            raise SystemExit("No independently approved source decisions; nothing staged")
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps({"mode": args.action, "source_count": len(sources),
                      "records": len(result.get("questions", result.get("items", []))),
                      "publication_authorized": False}))


if __name__ == "__main__":
    main()
