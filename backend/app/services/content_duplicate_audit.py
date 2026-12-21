"""Read-only, source-bound duplicate inventory; no canonical source mutation."""
from collections import defaultdict
from pathlib import Path
import json

from app.services.question_governance import BANK_OWNERSHIP
from app.services.question_identity import choice_identity
from app.services.question_release import digest, normalize_question


def _groups(index):
    return [rows for rows in index.values() if len(rows) > 1]


def _report(index):
    groups = _groups(index)
    return {"groups": len(groups), "excess_occurrences": sum(len(g)-1 for g in groups),
            "review_groups": groups}


def audit_duplicates(records, ids, backend_root):
    titles, choices, authored_ids = defaultdict(list), defaultdict(list), defaultdict(list)
    for slug in ids:
        lesson = records[slug]
        lesson_hash = digest(lesson)
        titles[lesson["title"].strip()].append(slug)
        for field in ("interactive_practice", "assessment"):
            items = lesson.get(field, [])
            if isinstance(items, dict):
                items = items.get("questions", [])
            for index, item in enumerate(items):
                ref = {"lesson_id": slug, "field": field, "index": index, "item_id": item.get("id"),
                       "lesson_sha256": lesson_hash, "item_sha256": digest(item)}
                identity = choice_identity(item)
                if identity:
                    choices[identity[0]].append((ref, identity[1]))
                if item.get("id"):
                    authored_ids[(slug, item["id"])].append(ref)
    ids_index, exact, prompts, choice_index = (defaultdict(list) for _ in range(4))
    missing, invalid = [], []
    reserved_collisions = defaultdict(list)
    for row in BANK_OWNERSHIP:
        if row["trust"] not in {"TRUSTED", "HUMAN_REVIEWED"} and row.get("release_candidate") != "yes":
            continue
        bank = row["bank"]
        try:
            raw = json.loads((Path(backend_root) / bank).read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            missing.append(bank)
            continue
        items = raw.get("questions", []) if isinstance(raw, dict) else raw
        if not isinstance(items, list):
            missing.append(bank)
            continue
        for index, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            ref = {"bank": bank, "id": item.get("id"), "index": index, "source_sha256": digest(item)}
            if isinstance(item.get("id"), str):
                ids_index[item["id"]].append(ref)
            exact[ref["source_sha256"]].append(ref)
            prompt = item.get("question") or item.get("prompt") or item.get("text")
            if isinstance(prompt, str) and prompt.strip():
                prompts[prompt.strip()].append(ref)
            try:
                normalized = normalize_question(item)
            except (TypeError, ValueError) as exc:
                invalid.append({**ref, "reason": str(exc)})
                continue
            identity = choice_identity(normalized)
            if identity:
                choice_index[identity[0]].append((ref, identity[1]))
                if normalized.get("assessment_only") is True and identity[0] in choices:
                    reserved_collisions[identity[0]].append(ref)

    def choice_report(index):
        refs = {k: [ref for ref, _ in rows] for k, rows in index.items()}
        report = _report(refs)
        report["conflicting_answer_groups"] = [
            [ref for ref, _ in rows] for rows in index.values()
            if len({answer for _, answer in rows}) > 1]
        return report

    return {"status": "OPERATOR_REVIEW_ONLY",
            "reserved_formative_choice_collisions": [
                {"reserved": refs, "formative": [ref for ref, _ in choices[key]]}
                for key, refs in reserved_collisions.items()], "lesson_title_matches": _report(titles),
            "lesson_duplicate_item_ids_within_lesson": _report(authored_ids),
            "lesson_choice_matches": choice_report(choices),
            "source_id_matches": _report(ids_index), "source_exact_payload_matches": _report(exact),
            "source_prompt_matches": _report(prompts), "source_choice_matches": choice_report(choice_index),
            "missing_or_unsupported_banks": missing, "invalid_source_items": invalid,
            "limitations": ["Title or prompt matches alone do not establish duplicates.",
                            "Source references retain provenance and immutable hashes; no approval or deletion.",
                            "Exact single-choice identity ignores option order but preserves case and punctuation.",
                            "No semantic paraphrase, independent family, or code/SQL equivalence certification."]}
