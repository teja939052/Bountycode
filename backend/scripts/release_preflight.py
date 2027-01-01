"""Read-only release review inventory. Run from backend: python -m scripts.release_preflight.

No database writes, review attestations, trust transitions or question publication.
Reports exact source hashes to support the existing question_release operator.
Use --output to save an item-level operator report (not a student API payload).
"""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import math
import os
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path

from app.services.question_governance import BANK_OWNERSHIP
from app.services.question_release import digest, normalize_question
from app.services.question_independent_verifier import placeholder_choices, propose_placeholder_patch, verify_payload
from app.services.skill_taxonomy import graph_skill_id
from app.services.cognitive_evidence import mapping_snapshot
from scripts.content_allocation import source_skill_review, source_feature_presence, source_company_topic_review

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
    if not isinstance(options, (list, dict)) or not options or placeholder_choices(options):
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
        row["feature_presence"] = source_feature_presence(raw)
        row["company_topic_review"] = source_company_topic_review(raw)
        explicit = [raw.get(name) for name in ("canonical_skill_id", "skill_id", "canonical_skill")
                    if raw.get(name) is not None]
        mapped = {graph_skill_id(value) for value in explicit}
        row["canonical_skill"] = next(iter(mapped)) if len(mapped) == 1 and None not in mapped else None
        row["skill_metadata_conflict"] = bool(explicit) and row["canonical_skill"] is None
        try:
            row["source_hash"] = digest(raw)
            if not isinstance(qid, str) or ids[qid] != 1:
                raise ValueError("missing or duplicate question ID")
            if placeholder_choices(raw.get("options")):
                raise ValueError("placeholder choices cannot be used as a grading contract")
            q = normalize_question(raw)
            row["hash"] = row["source_hash"]
            row["choice_fingerprint"] = _choice_fingerprint(q)
            if q["format"] == "single":
                choice_positions[q["correct_index"]] += 1
                v = verify_payload(qid, q)
                if v.get("oracle_kind") or v["status"] == "passed":
                    row["independent_verification"] = {**v, "source_hash": row["source_hash"]}
            row["format"] = q["format"]
            row["topic"] = q["topic"]
            minutes = raw.get("estimated_minutes")
            row["estimated_minutes"] = minutes if type(minutes) is int and 1 <= minutes <= 120 else None
            mapping = mapping_snapshot({**q, "skill_id": row["canonical_skill"]}) if row["canonical_skill"] else None
            row["family_metadata_status"] = ("source_review_label_and_shape_valid" if mapping else
                "invalid_claim" if "cognitive_mapping" in raw else "absent")
            if mapping:
                row["declared_family"] = mapping["family"]  # Source metadata, not approval.
            row["blockers"] = ["independent review and explicit release authorization required"]
            if not row["canonical_skill"]:
                row["blockers"].append("explicit canonical skill binding required")
            if row["estimated_minutes"] is None:
                row["blockers"].append("explicit estimated minutes required")
            if raw.get("assessment_only") is not True:
                row["blockers"].append("not a reserved independent check")
            elif mapping is None:
                row["blockers"].append("reviewed family mapping required for independent publication")
        except (ValueError, TypeError, KeyError) as error:
            row["error"] = str(error)
            if "source_hash" in row and isinstance(qid, str) and ids[qid] == 1:
                if placeholder_choices(raw.get("options")):
                    row["placeholder_choice_blocker"] = True
                    patch = propose_placeholder_patch(raw)
                    if patch is not None:
                        repaired_payload = {**raw, **patch}
                        evidence = verify_payload(qid, repaired_payload)
                        row["content_repair"] = {
                            "status": "PROPOSED_CONTENT_REPAIR_REVIEW_REQUIRED",
                            "source_hash": row["source_hash"],
                            "patch_sha256": digest(patch),
                            "proposed_payload_hash": digest(repaired_payload),
                            "changed_fields": sorted(k for k, v in patch.items() if raw.get(k) != v),
                            "oracle_kind": evidence.get("oracle_kind"),
                            "candidate_exact_oracle_pass": evidence["status"] == "passed",
                            "reconcile_existing_fields": [k for k in ("solution", "test_cases", "testcases",
                                "hidden_testcases", "hidden_test_cases", "reasoning_steps", "trick",
                                "dsa_guide", "trust_report", "verification_version") if k in raw],
                            "publication_authorized": False,
                        }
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
                    v = verify_payload(qid, repaired)
                    if v.get("oracle_kind") or v["status"] == "passed":
                        row["schema_repair"]["candidate_verification"] = v
        suggestion = source_skill_review(raw, row.get("content_repair", {}).get("oracle_kind")
                                         or row.get("independent_verification", {}).get("oracle_kind"))
        if suggestion:
            row["source_skill_review"] = suggestion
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
    family_roles = defaultdict(set)
    for bank in banks:
        for item in bank["items"]:
            if item.get("declared_family"):
                family_roles[item["declared_family"]].add(item["assessment_only"])
    family_conflicts = sorted(k for k, roles in family_roles.items() if len(roles) > 1)
    duplicate_choices = {key: rows for key, rows in choices.items() if len(rows) > 1}
    for bank in banks:
        for item in bank["items"]:
            if item.get("choice_fingerprint") in duplicate_choices:
                item.setdefault("blockers", []).append("exact choice family repeated; review separation and source ownership")
            if item.get("id") in duplicate_ids:
                item.setdefault("blockers", []).append("question ID shared across source records; choose a unique binding")
            if item.get("declared_family") in family_conflicts:
                item.setdefault("blockers", []).append("declared family spans reserved and formative sources; verify separation")
        valid = [r for r in bank["items"] if "hash" in r]
        bank["summary"] = {"source_count": bank.get("source_count", 0), "structurally_valid": len(valid),
                           "invalid": sum("error" in r for r in bank["items"]),
                           "schema_repair_proposals": sum("schema_repair" in r for r in bank["items"]),
                           "placeholder_choice_failures": sum(r.get("placeholder_choice_blocker", False) for r in bank["items"]),
                           "deterministic_content_repair_proposals": sum("content_repair" in r for r in bank["items"]),
                           "source_exact_oracle_passes": sum(r.get("independent_verification", {}).get("status") == "passed" for r in bank["items"]),
                           "source_exact_oracle_mismatches": sum(r.get("independent_verification", {}).get("blocked_reason") == "declared_answer_disagrees_with_oracle" for r in bank["items"]),
                           "missing_skill": sum(not r.get("canonical_skill") for r in valid),
                           "missing_minutes": sum(r.get("estimated_minutes") is None for r in valid),
                           "reserved_checks": sum(r.get("assessment_only", False) for r in valid),
                           "reserved_without_declared_reviewed_family": sum(
                               r.get("assessment_only") is True and not r.get("declared_family") for r in valid),
                           "formats": dict(Counter(r["format"] for r in valid)),
                           "validation_errors": dict(Counter(r["error"] for r in bank["items"] if "error" in r))}
    return {"mode": "read_only_review_preflight", "published_by_this_script": 0,
            "scope": "all_declared_banks" if include_unverified else "default_review_candidates",
            "complete_for_scope": all("error" not in bank for bank in banks),
            "banks": banks, "duplicate_question_ids": duplicate_ids,
            "source_family_role_conflicts": family_conflicts,
            "duplicate_choice_families": duplicate_choices}


def write_private_repair_patches(report, destination):
    """Materialize reproducible review patches outside the source checkout.

    Contains private answer material. Never writes a question bank, promotes
    trust, imports to a judge or overwrites an existing patch directory.
    """
    destination = Path(destination).resolve()
    if destination.is_relative_to(BACKEND_ROOT.resolve().parent):
        raise ValueError("Private answer patch directory must be outside the checkout")
    destination.mkdir(parents=True, exist_ok=False, mode=0o700)
    index = []
    for bank in report["banks"]:
        proposals = [row for row in bank["items"] if "content_repair" in row or "schema_repair" in row]
        if not proposals:
            continue
        source = (BACKEND_ROOT / bank["bank"]).resolve()
        if not source.is_relative_to(BACKEND_ROOT.resolve()):
            raise ValueError("Invalid patch source path")
        raw = json.loads(source.read_text(encoding="utf-8-sig"))
        rows = raw.get("questions") if isinstance(raw, dict) else raw
        materialized = []
        for row in proposals:
            original = rows[row["source_index"]]
            if original.get("id") != row["id"] or digest(original) != row["source_hash"]:
                raise ValueError("Source changed after preflight")
            if "content_repair" in row:
                metadata = row["content_repair"]
                patch = propose_placeholder_patch(original)
                if patch is None or digest(patch) != metadata["patch_sha256"] or digest({**original, **patch}) != metadata["proposed_payload_hash"]:
                    raise ValueError("Content repair changed after preflight")
                proposed_hash = metadata["proposed_payload_hash"]
                kind = "content_repair"
            else:
                metadata = row["schema_repair"]
                proposed = propose_schema_repair(original)
                if proposed is None or digest(proposed) != metadata["proposed_hash"]:
                    raise ValueError("Schema repair changed after preflight")
                patch = {k: v for k, v in proposed.items() if k not in original or original[k] != v}
                proposed_hash = metadata["proposed_hash"]
                kind = "schema_repair"
            materialized.append({"bank": bank["bank"], "source_index": row["source_index"], "id": row["id"],
                                 "source_hash": row["source_hash"], "proposed_hash": proposed_hash,
                                 "kind": kind, "set_fields": patch, "review_required": True,
                                 "publication_authorized": False,
                                 "reconcile_existing_fields": metadata.get("reconcile_existing_fields", [])})
        for offset in range(0, len(materialized), 500):
            filename = f"bank-{len(index)+1:03d}.jsonl"
            path = destination / filename
            packet = materialized[offset:offset+500]
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                for entry in packet:
                    f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            index.append({"file": filename, "bank": bank["bank"], "records": len(packet)})
    (destination / "index.json").write_text(json.dumps({"operator_only": True, "packets": index}, indent=2)+"\n",
                                              encoding="utf-8")
    return index


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--include-unverified", action="store_true",
                        help="Inventory every declared bank, including excluded draft sources; never publishes")
    parser.add_argument("--allocation", action="store_true",
                        help="Add the PRD allocation and one source-bound review task per question/lesson")
    parser.add_argument("--queue-dir", type=Path,
                        help="Write new operator-only owner/group JSONL work packets (requires --allocation)")
    parser.add_argument("--private-repair-dir", type=Path,
                        help="Operator-only answer patches outside checkout (requires --include-unverified and --output)")
    args = parser.parse_args()
    if args.private_repair_dir and (not args.include_unverified or not args.output):
        parser.error("--private-repair-dir requires --include-unverified and --output")
    if args.queue_dir and not args.allocation:
        parser.error("--queue-dir requires --allocation")
    if args.allocation and (not args.include_unverified or not args.output):
        parser.error("--allocation requires --include-unverified and --output")
    report = build_report(include_unverified=args.include_unverified)
    if args.allocation:
        from scripts.content_allocation import (build_allocation, load_lesson_sources, load_historical_sources,
                                                load_historical_lesson_fragments, load_private_check_pairs)
        report["allocation"] = build_allocation(report, load_lesson_sources(), load_historical_sources(),
                                                load_historical_lesson_fragments(), load_private_check_pairs())
        if args.queue_dir:
            from scripts.content_allocation import write_owner_queues
            write_owner_queues(report["allocation"], args.queue_dir)
    if args.private_repair_dir:
        write_private_repair_patches(report, args.private_repair_dir)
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
