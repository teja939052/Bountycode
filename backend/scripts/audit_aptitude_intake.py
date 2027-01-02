"""Chat 4 read-only workpack triage; run from backend: python -m scripts.audit_aptitude_intake.

Only three existing authoring packs are in scope. Their labeled-choice envelopes
are not canonical banks. Reuse the release normalizer, exact independent oracle,
and allocation family fingerprint. Emit counts and source-bound oracle evidence,
never question text, answer fields, repaired payloads, or approval.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from app.services.question_independent_verifier import placeholder_choices, verify_payload
from app.services.question_release import digest, normalize_question
from scripts.content_allocation import _choice_family

PACKS = {
    "BountyCode_QA_451_1000.json": ("aptitude", "correct_option_id", "correct_answer"),
    "BountyCode_LR_351_1200.json": ("reasoning", "answer_key", "answer"),
    "BountyCode_VA_201_700.json": ("verbal", "answer", "answer_text"),
}
LABELS = "ABCD"


def _source_projection(raw, pack):
    """Bind only explicitly stored choice fields; no grade or metadata inference."""
    kind, label_field, text_field = PACKS[pack]
    if not isinstance(raw, dict):
        return None, "invalid_row"
    options = raw.get("options")
    if (not isinstance(options, dict) or set(options) != set(LABELS)
            or any(not isinstance(x, str) or not x.strip() for x in options.values())
            or placeholder_choices(list(options.values()))
            or len({x.strip().casefold() for x in options.values()}) != len(LABELS)):
        return None, "invalid_choice_envelope"
    label, answer = raw.get(label_field), raw.get(text_field)
    if (not isinstance(label, str) or label not in tuple(LABELS)
            or not isinstance(answer, str) or options[label] != answer
            or (kind == "aptitude" and raw.get("answer") != label)):
        return None, "source_key_conflict_or_missing"
    index = LABELS.index(label)
    # Don't silently ignore extra contradictory key or format claims.
    if ("correct_index" in raw and
            (type(raw["correct_index"]) is not int or raw["correct_index"] != index)):
        return None, "source_key_conflict_or_missing"
    if (label_field != "answer_key" and "answer_key" in raw and raw["answer_key"] != label
            or text_field != "correct_answer" and "correct_answer" in raw
            and raw["correct_answer"] != answer
            or label_field != "correct_option_id" and "correct_option_id" in raw
            and raw["correct_option_id"] != label):
        return None, "source_key_conflict_or_missing"
    if raw.get("type") not in (None, kind, "mcq") or raw.get("question_type") not in (
            None, kind, "mcq", "single_choice"):
        return None, "unsupported_source_format"
    # This is an in-memory review projection, not a source rewrite or skill map.
    return {
        "id": raw.get("id"), "type": kind, "question": raw.get("question"),
        "topic": raw.get("topic"), "difficulty": raw.get("difficulty"),
        "options": [options[key] for key in LABELS],
        "correct_index": index, "correct_answer": answer,
    }, None


def audit_packs(packs):
    if set(packs) != set(PACKS) or any(not isinstance(rows, list) for rows in packs.values()):
        raise ValueError("expected all three original question envelopes")
    ids, families = Counter(), Counter()
    for rows in packs.values():
        for raw in rows:
            if isinstance(raw, dict):
                if isinstance(raw.get("id"), str):
                    ids[raw["id"]] += 1
                family = _choice_family(raw)
                if family is not None:
                    families[family] += 1
    reports = {}
    for pack in PACKS:
        counts, passes = Counter(), []
        for raw in packs[pack]:
            projection, error = _source_projection(raw, pack)
            if error:
                counts[error] += 1
                continue
            counts["source_key_fields_agree"] += 1
            qid, family = raw.get("id"), _choice_family(raw)
            if not isinstance(qid, str) or ids[qid] != 1 or family is None or families[family] != 1:
                counts["identity_or_family_blocked"] += 1
                continue
            try:
                normalized = normalize_question(projection)
            except (ValueError, TypeError, KeyError):
                counts["projection_schema_blocked"] += 1
                if not isinstance(raw.get("difficulty"), str) or not raw["difficulty"].strip():
                    counts["missing_source_difficulty"] += 1
                continue
            counts["projection_schema_valid"] += 1
            evidence = verify_payload(qid, normalized)
            if evidence["status"] == "passed":
                counts["exact_oracle_passed"] += 1
                passes.append({
                    "id": qid, "source_sha256": digest(raw),
                    "projection_sha256": evidence["payload_sha256"],
                    "oracle_kind": evidence["oracle_kind"],
                })
            else:
                counts["exact_oracle_blocked"] += 1
                counts["oracle:" + evidence["blocked_reason"]] += 1
        reports[pack] = {"source_count": len(packs[pack]), "counts": dict(sorted(counts.items())),
                         "exact_oracle_passes": passes}
    return {"packs": reports, "distinct_source_ids": len(ids),
            "duplicate_id_groups": sum(n > 1 for n in ids.values()),
            "distinct_exact_choice_families": len(families),
            "duplicate_exact_family_groups": sum(n > 1 for n in families.values()),
            "publication_authorized": False, "independent_reservation_authorized": False}


def audit_directory(directory):
    packs, hashes = {}, {}
    for pack in PACKS:
        data = (directory / pack).read_bytes()
        hashes[pack] = sha256(data).hexdigest()
        doc = json.loads(data.decode("utf-8-sig"))
        if not isinstance(doc, dict) or not isinstance(doc.get("questions"), list):
            raise ValueError("unsupported authoring pack envelope")
        packs[pack] = doc["questions"]
    report = audit_packs(packs)
    for pack, source_hash in hashes.items():
        report["packs"][pack]["file_sha256"] = source_hash
    return report


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    print(json.dumps(audit_directory(root / "app/data/intake/New folder"), indent=2))
