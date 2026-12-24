"""Read-only release review inventory. Run from backend: python -m scripts.release_preflight.

No database writes, review attestations, trust transitions or question publication.
Reports exact source hashes to support the existing question_release operator.
Use --output to save an item-level operator report (not a student API payload).
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from app.services.question_governance import BANK_OWNERSHIP
from app.services.question_store import BACKEND_ROOT
from app.services.question_release import digest, normalize_question
from app.services.skill_taxonomy import graph_skill_id
from app.services.practice_visuals import validate_visual_bundle
from app.services.practice_walkthrough import validate_walkthrough


def scan_bank(bank, payload):
    if isinstance(payload, dict):
        payload = payload.get("questions")
    if not isinstance(payload, list):
        return {"bank": bank, "error": "unsupported bank envelope", "items": []}
    ids = Counter(q.get("id") for q in payload if isinstance(q, dict) and isinstance(q.get("id"), str))
    entries = []
    for raw in payload:
        if not isinstance(raw, dict):
            entries.append({"error": "not an object"})
            continue
        qid = raw.get("id")
        row = {"id": qid if isinstance(qid, str) else None,
               "legacy_trust": raw.get("trust_status"), "review_status": raw.get("review_status"),
               "assessment_only": raw.get("assessment_only") is True,
               "publication_authorized": False}
        try:
            if not isinstance(qid, str) or ids[qid] != 1:
                raise ValueError("missing or duplicate question ID")
            q = normalize_question(raw)
            row["hash"] = digest(raw)
            row["format"] = q["format"]
            row["topic"] = q["topic"]
            formative = (q["format"] == "single" and raw.get("assessment_only") is False
                         and "cognitive_protocol" not in raw and "cognitive_check" not in raw)
            row["explicit_formative_single"] = formative
            if formative:
                hints = q.get("hints")
                row["nonempty_hints"] = (isinstance(hints, list) and bool(hints)
                                         and all(isinstance(h, str) and h.strip() for h in hints))
                row["public_option_count_supported"] = 2 <= len(q["options"]) <= 6
                bundle = validate_visual_bundle(q)
                row["valid_neutral_visual_metadata"] = bundle is not None
                row["valid_guided_solution_metadata"] = bundle is not None and bundle["solution"] is not None
                row["valid_walkthrough_metadata"] = validate_walkthrough(
                    q.get("practice_walkthrough"), q["options"][q["correct_index"]]
                ) is not None
            row["canonical_skill"] = next((sid for name in ("canonical_skill_id", "skill_id", "canonical_skill")
                                            if (sid := graph_skill_id(raw.get(name))) is not None), None)
            minutes = raw.get("estimated_minutes")
            row["estimated_minutes"] = minutes if type(minutes) is int and 1 <= minutes <= 120 else None
            row["blockers"] = ["independent review and explicit release authorization required"]
            if not row["canonical_skill"]:
                row["blockers"].append("explicit canonical skill binding required")
            if row["estimated_minutes"] is None:
                row["blockers"].append("explicit estimated minutes required")
            if raw.get("assessment_only") is not True:
                row["blockers"].append("not a reserved independent check")
        except (ValueError, TypeError, KeyError) as error:
            row["error"] = str(error)
        entries.append(row)
    return {"bank": bank, "source_count": len(payload), "items": entries}


def build_report():
    banks = []
    owners = [r for r in BANK_OWNERSHIP if r["trust"] in {"TRUSTED", "HUMAN_REVIEWED"} or r.get("release_candidate") == "yes"]
    for owner in owners:
        name = owner["bank"]
        try:
            path = (BACKEND_ROOT / name).resolve()
            if not path.is_relative_to(BACKEND_ROOT.resolve()):
                raise ValueError("invalid source path")
            banks.append(scan_bank(name, json.loads(path.read_text(encoding="utf-8-sig"))))
        except (OSError, ValueError) as error:
            banks.append({"bank": name, "error": str(error), "items": []})
    locations = defaultdict(list)
    for bank in banks:
        for item in bank["items"]:
            if item.get("id"):
                locations[item["id"]].append(bank["bank"])
    duplicate_ids = {qid: sorted(set(loc)) for qid, loc in locations.items() if len(set(loc)) > 1}
    for bank in banks:
        for item in bank["items"]:
            if item.get("id") in duplicate_ids:
                item.setdefault("blockers", []).append("question ID shared across source records; choose a unique binding")
        valid = [r for r in bank["items"] if "hash" in r]
        bank["summary"] = {"source_count": bank.get("source_count", 0), "structurally_valid": len(valid),
                           "invalid": sum("error" in r for r in bank["items"]),
                           "missing_skill": sum(not r.get("canonical_skill") for r in valid),
                           "missing_minutes": sum(r.get("estimated_minutes") is None for r in valid),
                           "reserved_checks": sum(r.get("assessment_only", False) for r in valid),
                           "formats": dict(Counter(r["format"] for r in valid)),
                           "validation_errors": dict(Counter(r["error"] for r in bank["items"] if "error" in r))}
    return {"mode": "read_only_review_preflight", "published_by_this_script": 0,
            "banks": banks, "duplicate_question_ids": duplicate_ids}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = build_report()
    if args.output:
        args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({**report, "banks": [{k: v for k, v in b.items() if k != "items"} for b in report["banks"]],
                      "duplicate_question_ids": len(report["duplicate_question_ids"])}, indent=2))


if __name__ == "__main__":
    main()
