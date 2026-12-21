"""Stage all parametric intake into the existing canonical review bank.

Run from backend: python -m scripts.stage_parametric_review
Add --write to populate the initially empty review bank. No database writes,
publication, human-review attestations or employer attribution are performed.
An existing populated bank is immutable; changes need an explicit migration.
"""
from __future__ import annotations

import argparse
import hashlib
from collections import Counter
import json
import os
from pathlib import Path
import re
import tempfile

from app.services.question_release import digest, normalize_question
from app.services.skill_taxonomy import is_canonical
from app.services.practice_visuals import frame
from app.services.cognitive_lab import validate_question_lab

ROOT = Path(__file__).resolve().parents[1]
INTAKE = ROOT / "app/data/intake/cresnel_v1/parametric"
OUTPUT = ROOT / "app/data/releases/parametric_review_candidates.json"
BATCH_NAME = re.compile(r"batch_(\d+)\.json$")


def stage_item(raw, family, source_name):
    if not isinstance(raw, dict):
        raise ValueError("Question must be an object")
    if (raw.get("trust_status"), raw.get("serving_status")) != ("UNVERIFIED", "UNPUBLISHED"):
        raise ValueError("Unexpected intake release state")
    if raw.get("assessment_only") is not False or any(k in raw for k in ("cognitive_check", "cognitive_protocol")):
        raise ValueError("Reserved items require a separate review workflow")
    if raw.get("family") != family or not isinstance(family, str) or not family.startswith("parametric:"):
        raise ValueError("Missing or conflicting parametric family")
    if raw.get("companies") != [] or raw.get("company_tags") or raw.get("company"):
        raise ValueError("Parametric intake must not claim employer attribution")
    binding = raw.get("candidate_binding")
    if not isinstance(binding, dict):
        raise ValueError("Explicit candidate binding required")
    skill, minutes, version = binding.get("skill_id"), binding.get("estimated_minutes"), binding.get("version")
    if not isinstance(skill, str) or not is_canonical(skill):
        raise ValueError("Noncanonical skill")
    if (type(minutes) is not int or not 1 <= minutes <= 120
            or not isinstance(version, str) or not version.strip()
            or binding != {"skill_id": skill, "estimated_minutes": minutes, "version": version}
            or raw.get("skill_id") != skill or raw.get("estimated_minutes") != minutes):
        raise ValueError("Invalid candidate binding")
    normalized = normalize_question(raw)
    if normalized["format"] != "single":
        raise ValueError("Only deterministic choice questions are supported")
    if not isinstance(raw.get("explanation"), str) or not raw["explanation"].strip():
        raise ValueError("Missing explanation")
    hints = raw.get("hints")
    if not isinstance(hints, list) or not hints or any(not isinstance(h, str) or not h.strip() for h in hints):
        raise ValueError("Missing progressive hint")
    # Source states belong to intake provenance. The staged source makes no
    # trust claim; live registration/review/publication remains mandatory.
    # Preserve all authored content, including visual walkthrough data.
    candidate = {k: v for k, v in raw.items() if k not in ("trust_status", "serving_status")}
    candidate["review_state"] = "unverified"
    candidate["origin"] = {
        "intake_file": source_name, "source_sha256": digest(raw),
        "source_trust": "UNVERIFIED", "source_publication": "UNPUBLISHED",
        "attribution": "original_practice_not_employer_verified",
    }
    return candidate


def load_walkthroughs(path, source_bytes, batch, questions):
    """Attach only exact-source-bound walkthrough drafts, not reviewed solutions."""
    if not path.exists():
        return {}
    document = json.loads(path.read_text(encoding="utf-8"))
    blob = hashlib.sha1(b"blob " + str(len(source_bytes)).encode() + b"\x00" + source_bytes).hexdigest()
    if (document.get("schema") != 1 or document.get("source_blob") != blob
            or document.get("source_batch") != batch["batch"]
            or document.get("family") != batch["family"]
            or document.get("release_status") != "UNVERIFIED_UNPUBLISHED"
            or not isinstance(document.get("items"), list)):
        raise ValueError("Walkthrough source binding mismatch")
    by_id = {q["id"]: q for q in questions}
    result = {}
    for item in document["items"]:
        qid = item["id"]
        walkthrough = item["proposed_practice_walkthrough"]
        if (qid not in by_id or qid in result or not isinstance(walkthrough, dict)
                or walkthrough.get("version") != "practice-walkthrough-v1"
                or walkthrough.get("review_status") != "UNVERIFIED"
                or walkthrough.get("answer") != by_id[qid].get("correct_answer")
                or not isinstance(walkthrough.get("frames"), list) or not walkthrough["frames"]):
            raise ValueError("Invalid walkthrough item: " + str(qid))
        result[qid] = walkthrough
    if set(result) != set(by_id):
        raise ValueError("Incomplete walkthrough batch")
    return result


def build_bank(directory=INTAKE):
    paths = [(int(m.group(1)), path) for path in Path(directory).glob("batch_*.json")
             if (m := BATCH_NAME.fullmatch(path.name))]
    paths.sort()
    if not paths:
        raise ValueError("No parametric intake batches found")
    seen_batches, seen_ids, seen_prompts = set(), set(), set()
    questions, rejected = [], []
    domain_counts, family_counts = Counter(), Counter()
    walkthrough_count = 0
    for number, path in paths:
        source_bytes = path.read_bytes()
        doc = json.loads(source_bytes)
        if (number in seen_batches or doc.get("schema_version") != 1
                or doc.get("batch") != number or doc.get("release_status") != "UNVERIFIED_UNPUBLISHED"
                or not isinstance(doc.get("questions"), list)):
            raise ValueError("Invalid or duplicate batch: " + path.name)
        seen_batches.add(number)
        walkthrough_path = Path(directory).parent / "walkthroughs" / path.name
        walkthroughs = load_walkthroughs(walkthrough_path, source_bytes, doc, doc["questions"])
        for raw in doc["questions"]:
            try:
                q = stage_item(raw, doc.get("family"), path.name)
                prompt_key = " ".join(q["question"].casefold().split())
                if q["id"] in seen_ids or prompt_key in seen_prompts:
                    raise ValueError("Duplicate question ID or exact prompt")
                seen_ids.add(q["id"])
                seen_prompts.add(prompt_key)
                if q["id"] in walkthroughs:
                    q["proposed_practice_walkthrough"] = walkthroughs[q["id"]]
                    q["origin"]["walkthrough_sha256"] = digest(walkthroughs[q["id"]])
                    walkthrough_count += 1
                questions.append(q)
                domain_counts[q["skill_id"].split(".", 1)[0]] += 1
                family_counts[q["family"]] += 1
            except (ValueError, TypeError, KeyError) as exc:
                rejected.append({"batch": path.name, "id": raw.get("id") if isinstance(raw, dict) else None,
                                 "reason": str(exc)})
    visual_review = Counter()
    for candidate in questions:
        draft = candidate.get("proposed_practice_visuals")
        walkthrough = candidate.get("proposed_practice_walkthrough")
        if isinstance(draft, dict):
            visual_review["visual_drafts"] += 1
            if frame(draft.get("neutral")) is not None:
                visual_review["valid_neutral_frames"] += 1
            hints = draft.get("hints")
            if (isinstance(hints, list) and len(hints) == len(candidate["hints"])
                    and all(h is None or frame(h) is not None for h in hints)):
                visual_review["valid_hint_frames"] += 1
            if "solution" in draft and draft["solution"] is None:
                visual_review["frame_only_drafts"] += 1
            elif validate_question_lab(draft.get("solution")) is not None:
                visual_review["valid_guided_labs"] += 1
            else:
                visual_review["guided_lab_needs_revision"] += 1
        if isinstance(walkthrough, dict):
            frames = walkthrough.get("frames")
            if isinstance(frames, list) and 2 <= len(frames) <= 80 and all(frame(f) is not None for f in frames):
                visual_review["valid_walkthrough_frames"] += 1
            else:
                visual_review["walkthrough_needs_revision"] += 1
    bank = {"schema_version": 1, "release_status": "UNVERIFIED_UNPUBLISHED", "questions": questions}
    report = {"batches": len(seen_batches), "candidates": len(questions), "rejected": rejected,
              "domains": dict(sorted(domain_counts.items())), "families": dict(sorted(family_counts.items())),
              "walkthroughs": walkthrough_count, "missing_walkthroughs": len(questions) - walkthrough_count,
              "visual_review": dict(sorted(visual_review.items())), "published": 0}
    return bank, report


def write_initial_bank(path, bank):
    path = Path(path)
    previous = json.loads(path.read_text(encoding="utf-8"))
    if previous == bank:
        return False
    if previous != {"schema_version": 1, "release_status": "UNVERIFIED_UNPUBLISHED", "questions": []}:
        raise ValueError("Refusing to replace an existing review bank")
    if not bank["questions"]:
        raise ValueError("Refusing to stage an empty bank")
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
            temp = Path(f.name)
            json.dump(bank, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write("\n")
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    bank, report = build_bank()
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.write:
        if report["rejected"]:
            raise SystemExit("Resolve rejected candidates first; inspect --report output")
        report["written"] = write_initial_bank(OUTPUT, bank)
    print(json.dumps({**report, "rejected": len(report["rejected"]), "families": len(report["families"])}, indent=2))


if __name__ == "__main__":
    main()
