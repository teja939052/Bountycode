"""Read-only release review inventory. Run from backend: python -m scripts.release_preflight.

No database writes, review attestations, trust transitions or question publication.
Reports exact source hashes to support the existing question_release operator.
Use --output to save an item-level operator report (not a student API payload).
"""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import math
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path

from app.services.question_governance import BANK_OWNERSHIP
from app.services.question_release import digest, normalize_question
from app.services.skill_taxonomy import graph_skill_id

BACKEND_ROOT = Path(__file__).resolve().parents[1]


def _choice_text(value):
    """Lossless display conversion for legacy numeric choice values."""
    if isinstance(value, str) and value.strip():
        return value.strip()
    if type(value) is int or (type(value) is float and math.isfinite(value)):
        return str(value)
    raise ValueError("unsupported legacy choice")


def propose_schema_repair(raw):
    """Return an operator-only candidate representation, or None.

    Never changes the source, generates content, resolves an ambiguous key,
    invents tests or grants publication. This is not a runtime normalization
    path. Operators must review the new payload and bind a new source hash.
    """
    if not isinstance(raw, dict):
        return None
    item = deepcopy(raw)
    kind = raw.get("type") or raw.get("question_type")
    if kind == "coding":
        return None
    options = raw.get("options")
    if not isinstance(options, (list, dict)) or not options:
        return None
    try:
        if isinstance(options, dict):
            labels = sorted(options)
            if labels != list("ABCDEFGHIJ"[:len(labels)]) or not 2 <= len(labels) <= 10:
                return None
            choices = [_choice_text(options[label]) for label in labels]
            item["options"] = choices
            answer = raw.get("correct_answer")
            if isinstance(answer, str) and answer in labels:
                label_index = labels.index(answer)
                # A literal option equal to the answer label must not imply
                # a different answer from the explicitly keyed choice.
                literal = [i for i, choice in enumerate(choices) if choice == answer]
                if literal and literal != [label_index]:
                    return None
                old_index = raw.get("correct_index")
                # A label-valued index is explicit only with labeled options.
                # Other strings (including numeric strings) stay ambiguous.
                if old_index is not None and not (
                    (type(old_index) is int and old_index == label_index)
                    or (isinstance(old_index, str) and old_index == answer)
                ):
                    return None
                item["correct_answer"] = choices[label_index]
                item["correct_index"] = label_index
        elif any(type(value) in (int, float) for value in options):
            item["options"] = [_choice_text(value) for value in options]
            # Reject visually different spellings of the same numeric choice.
            numeric = []
            for choice in item["options"]:
                try:
                    number = Decimal(choice)
                    if number.is_finite():
                        numeric.append(number)
                except InvalidOperation:
                    pass
            if len(numeric) != len(set(numeric)):
                return None
            answer = raw.get("correct_answer")
            if type(answer) in (int, float):
                item["correct_answer"] = _choice_text(answer)
            elif answer is not None and not isinstance(answer, str):
                return None
        # Explicit subject-labeled multiple choice is still multiple choice.
        # Preserve the original raw record/type and do not infer its skill.
        if kind in {"cs", "cs_fundamentals"}:
            item["type"] = "mcq"
        if item == raw:
            return None
        # Reject unsupported non-string answer keys; the legacy normalizer
        # otherwise ignores some scalar types when an index is supplied.
        answer = item.get("correct_answer")
        if answer is not None and (not isinstance(answer, str) or not answer.strip()):
            return None
        q = normalize_question(item)
        if q["format"] != "single":
            return None
        return item
    except (TypeError, ValueError, KeyError):
        return None


def _choice_fingerprint(question):
    """Exact prompt + unordered choices; a collision is review evidence only."""
    if question["format"] != "single":
        return None
    return digest({"prompt": question["question"], "options": sorted(question["options"])})


def scan_bank(bank, payload):
    if isinstance(payload, dict):
        payload = payload.get("questions")
    if not isinstance(payload, list):
        return {"bank": bank, "error": "unsupported bank envelope", "items": []}
    ids = Counter(q.get("id") for q in payload if isinstance(q, dict) and isinstance(q.get("id"), str))
    entries = []
    choice_positions = Counter()
    proposed_positions = Counter()
    for source_index, raw in enumerate(payload):
        if not isinstance(raw, dict):
            entries.append({"error": "not an object"})
            continue
        qid = raw.get("id")
        row = {"id": qid if isinstance(qid, str) else None, "source_index": source_index,
               "legacy_trust": raw.get("trust_status"), "review_status": raw.get("review_status"),
               "source_type": raw.get("type") or raw.get("question_type"),
               "declared_role": ("independent_candidate" if raw.get("assessment_only") is True
                                 else "formative_candidate" if raw.get("assessment_only") is False
                                 else "unassigned"),
               "assessment_only": raw.get("assessment_only") is True,
               "publication_authorized": False}
        explicit = [raw.get(name) for name in ("canonical_skill_id", "skill_id", "canonical_skill")
                    if raw.get(name) is not None]
        mapped = {graph_skill_id(value) for value in explicit}
        row["canonical_skill"] = next(iter(mapped)) if len(mapped) == 1 and None not in mapped else None
        row["skill_metadata_conflict"] = bool(explicit) and row["canonical_skill"] is None
        try:
            row["source_hash"] = digest(raw)
            if not isinstance(qid, str) or ids[qid] != 1:
                raise ValueError("missing or duplicate question ID")
            q = normalize_question(raw)
            row["hash"] = row["source_hash"]
            row["choice_fingerprint"] = _choice_fingerprint(q)
            if q["format"] == "single":
                choice_positions[q["correct_index"]] += 1
            row["format"] = q["format"]
            row["topic"] = q["topic"]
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
            if "source_hash" in row and isinstance(qid, str) and ids[qid] == 1:
                proposal = propose_schema_repair(raw)
                if proposal is not None:
                    row["schema_repair"] = {
                        "status": "PROPOSED_REVIEW_REQUIRED",
                        "source_hash": row["source_hash"],
                        "proposed_hash": digest(proposal),
                        "changed_fields": sorted(key for key, value in proposal.items()
                                                 if key not in raw or raw[key] != value),
                    }
                    repaired = normalize_question(proposal)
                    row["choice_fingerprint"] = _choice_fingerprint(repaired)
                    proposed_positions[repaired["correct_index"]] += 1
        entries.append(row)
    def position_summary(counts):
        total = sum(counts.values())
        largest = max(counts.values(), default=0)
        return {"total": total, "positions": dict(sorted(counts.items())),
                "concentration_review_required": total >= 20 and largest * 5 >= total * 4}

    return {"bank": bank, "source_count": len(payload), "items": entries,
            "choice_position_review": position_summary(choice_positions),
            "proposed_choice_position_review": position_summary(proposed_positions)}


def build_report(*, include_unverified=False):
    banks = []
    eligible = [r for r in BANK_OWNERSHIP if r["trust"] in {"TRUSTED", "HUMAN_REVIEWED"} or r.get("release_candidate") == "yes"]
    owners = BANK_OWNERSHIP if include_unverified else eligible
    for owner in owners:
        name = owner["bank"]
        try:
            path = (BACKEND_ROOT / name).resolve()
            if not path.is_relative_to(BACKEND_ROOT.resolve()):
                raise ValueError("invalid source path")
            bank = scan_bank(name, json.loads(path.read_text(encoding="utf-8-sig")))
            banks.append(bank)
        except (OSError, ValueError) as error:
            banks.append({"bank": name, "error": str(error), "items": []})
        banks[-1]["legacy_bank_trust"] = owner["trust"]
        banks[-1]["in_default_review_scope"] = owner in eligible
        if owner not in eligible:
            for item in banks[-1]["items"]:
                item.setdefault("blockers", []).append("source outside default review scope; explicit operator intake required")
    locations = defaultdict(list)
    choices = defaultdict(list)
    for bank in banks:
        for item in bank["items"]:
            if item.get("id"):
                locations[item["id"]].append(bank["bank"])
            if item.get("choice_fingerprint"):
                choices[item["choice_fingerprint"]].append(
                    {"bank": bank["bank"], "id": item.get("id"), "source_index": item["source_index"]})
    duplicate_ids = {qid: sorted(set(loc)) for qid, loc in locations.items() if len(loc) > 1}
    duplicate_choices = {key: rows for key, rows in choices.items() if len(rows) > 1}
    for bank in banks:
        for item in bank["items"]:
            if item.get("choice_fingerprint") in duplicate_choices:
                item.setdefault("blockers", []).append("exact choice family repeated; review separation and source ownership")
            if item.get("id") in duplicate_ids:
                item.setdefault("blockers", []).append("question ID shared across source records; choose a unique binding")
        valid = [r for r in bank["items"] if "hash" in r]
        bank["summary"] = {"source_count": bank.get("source_count", 0), "structurally_valid": len(valid),
                           "invalid": sum("error" in r for r in bank["items"]),
                           "schema_repair_proposals": sum("schema_repair" in r for r in bank["items"]),
                           "missing_skill": sum(not r.get("canonical_skill") for r in valid),
                           "missing_minutes": sum(r.get("estimated_minutes") is None for r in valid),
                           "reserved_checks": sum(r.get("assessment_only", False) for r in valid),
                           "formats": dict(Counter(r["format"] for r in valid)),
                           "validation_errors": dict(Counter(r["error"] for r in bank["items"] if "error" in r))}
    return {"mode": "read_only_review_preflight", "published_by_this_script": 0,
            "scope": "all_declared_banks" if include_unverified else "default_review_candidates",
            "complete_for_scope": all("error" not in bank for bank in banks),
            "banks": banks, "duplicate_question_ids": duplicate_ids,
            "duplicate_choice_families": duplicate_choices}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--include-unverified", action="store_true",
                        help="Inventory every declared bank, including excluded draft sources; never publishes")
    parser.add_argument("--allocation", action="store_true",
                        help="Add the PRD allocation and one source-bound review task per question/lesson")
    parser.add_argument("--queue-dir", type=Path,
                        help="Write new operator-only owner/group JSONL work packets (requires --allocation)")
    args = parser.parse_args()
    if args.queue_dir and not args.allocation:
        parser.error("--queue-dir requires --allocation")
    if args.allocation and (not args.include_unverified or not args.output):
        parser.error("--allocation requires --include-unverified and --output")
    report = build_report(include_unverified=args.include_unverified)
    if args.allocation:
        from scripts.content_allocation import build_allocation, load_lesson_sources, load_historical_sources
        report["allocation"] = build_allocation(report, load_lesson_sources(), load_historical_sources())
        if args.queue_dir:
            from scripts.content_allocation import write_owner_queues
            write_owner_queues(report["allocation"], args.queue_dir)
    if args.output:
        args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    summary = {k: v for k, v in report.items() if k != "allocation"}
    if "allocation" in report:
        summary["allocation"] = report["allocation"]["summary"]
    print(json.dumps({**summary, "banks": [{k: v for k, v in b.items() if k != "items"} for b in report["banks"]],
                      "duplicate_question_ids": len(report["duplicate_question_ids"]),
                      "duplicate_choice_families": len(report["duplicate_choice_families"])}, indent=2))
    if not report["complete_for_scope"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
