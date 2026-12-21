"""Register exact release candidates in bounded atomic transactions.

From backend, with the restricted operator credential:
  python -m scripts.register_review_candidates plan BANK --output /private/registration.json
  python -m scripts.register_review_candidates plan BANK --eligible-only --output /private/registration.json
  python -m scripts.register_review_candidates apply BANK --plan /private/registration.json --actor NAME --reason 'Registration evidence reference'

Plan generation is read-only. Apply creates only UNVERIFIED/UNPUBLISHED metadata
and matching audit records. No review, trust or publish transition is available.
Never replace a live binding; exact existing nonterminal bindings are skipped.
Eligible-only is explicit, excludes invalid/duplicate IDs, and pins the entire
source bank including exclusions. It is not a review or approval operation.
Run on the exact checkout containing the reviewed immutable candidate bank.
"""
import argparse
import asyncio
from collections import Counter
import json
from pathlib import Path

from app.services.question_release import digest, normalize_question, terminal_source
from app.services.question_governance import BANK_OWNERSHIP
from app.services.skill_taxonomy import is_canonical

MAX_BATCH = 5000
CANDIDATE_BANKS = frozenset(r["bank"] for r in BANK_OWNERSHIP if r.get("release_candidate") == "yes")


def build_plan(bank, records):
    if bank not in CANDIDATE_BANKS or not isinstance(records, list) or not 1 <= len(records) <= MAX_BATCH:
        raise ValueError("Expected a nonempty explicit candidate bank within the batch limit")
    rows, seen = [], set()
    for raw in records:
        q = normalize_question(raw)
        identity = q["id"]
        binding = raw.get("candidate_binding")
        if identity in seen:
            raise ValueError("Duplicate candidate ID")
        seen.add(identity)
        if (not isinstance(binding, dict)
                or set(binding) != {"version", "skill_id", "estimated_minutes"}
                or not isinstance(binding["version"], str) or not binding["version"].strip()
                or len(binding["version"]) > 100
                or not isinstance(binding["skill_id"], str) or not is_canonical(binding["skill_id"])
                or type(binding["estimated_minutes"]) is not int
                or not 1 <= binding["estimated_minutes"] <= 120):
            raise ValueError("Explicit canonical candidate binding required")
        if raw.get("skill_id", binding["skill_id"]) != binding["skill_id"] or raw.get("estimated_minutes", binding["estimated_minutes"]) != binding["estimated_minutes"]:
            raise ValueError("Conflicting candidate binding")
        if (terminal_source(raw) or str(raw.get("trust_status", "")).strip().upper() in {"TRUSTED", "HUMAN_REVIEWED", "VERIFIED", "REVIEWED"}
                or str(raw.get("serving_status", "")).strip().upper() == "PUBLISHED"):
            raise ValueError("Only unreleased candidate sources may be registered")
        rows.append({"id": identity, "hash": digest(raw), **binding})
    body = {"schema_version": 1, "mode": "registration_only", "bank": bank,
            "publication_authorized": False, "items": sorted(rows, key=lambda x: x["id"])}
    return {**body, "plan_sha256": digest(body)}


def build_eligible_plan(bank, records):
    """Explicit partial registration; invalid records remain unregistered.

    Pin the full ordered source, not merely the selected subset. All aliases
    of repeated IDs are excluded even if one looks structurally valid.
    """
    if bank not in CANDIDATE_BANKS or not isinstance(records, list) or not 1 <= len(records) <= MAX_BATCH:
        raise ValueError("Expected a nonempty explicit candidate bank within the batch limit")
    ids = Counter(raw.get("id") for raw in records
                  if isinstance(raw, dict) and isinstance(raw.get("id"), str))
    rows, excluded = [], []
    for index, raw in enumerate(records):
        identity = raw.get("id") if isinstance(raw, dict) else None
        try:
            if isinstance(identity, str) and ids[identity] != 1:
                raise ValueError("Duplicate candidate ID")
            rows.extend(build_plan(bank, [raw])["items"])
        except (ValueError, TypeError, KeyError) as error:
            excluded.append({"source_index": index, "id": identity if isinstance(identity, str) else None,
                             "hash": digest(raw), "reason": str(error)})
    if not rows:
        raise ValueError("No structurally registrable candidates")
    body = {"schema_version": 2, "mode": "eligible_registration_only", "bank": bank,
            "publication_authorized": False, "source_sha256": digest(records),
            "source_count": len(records), "items": sorted(rows, key=lambda x: x["id"]),
            "excluded": excluded}
    return {**body, "plan_sha256": digest(body)}


def read_bank(bank):
    if bank not in CANDIDATE_BANKS:
        raise ValueError("Not an explicit review candidate bank")
    from app.services.question_store import BACKEND_ROOT
    path = (BACKEND_ROOT / bank).resolve()
    if not path.is_relative_to(BACKEND_ROOT.resolve()):
        raise ValueError("Source escapes repository")
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    records = payload.get("questions") if isinstance(payload, dict) else payload
    return records


def load_bank(bank, *, eligible_only=False):
    records = read_bank(bank)
    return records, (build_eligible_plan if eligible_only else build_plan)(bank, records)


def classify_existing(row, bank, item):
    if row is None:
        return "new"
    if (row.content_bank == bank and row.content_hash == item["hash"]
            and row.content_version == item["version"]
            and row.canonical_skill_id == item["skill_id"]
            and row.estimated_minutes == item["estimated_minutes"]
            and row.is_active is True
            and row.serving_status in {"UNPUBLISHED", "PUBLISHED"}
            and row.trust_status in {"UNVERIFIED", "AUTOMATED_CHECKED", "HUMAN_REVIEWED", "TRUSTED"}):
        return "existing"
    raise ValueError("Existing binding or terminal state conflicts with plan: " + item["id"])


async def apply_plan(bank, records, expected, actor, reason):
    if not isinstance(actor, str) or not actor.strip() or len(actor) > 255 or not isinstance(reason, str) or len(reason.strip()) < 20:
        raise ValueError("Named operator and registration evidence required")
    if not isinstance(expected, dict):
        raise ValueError("Registration plan does not match exact candidate sources")
    builder = build_eligible_plan if expected.get("mode") == "eligible_registration_only" else build_plan
    current = builder(bank, records)
    if expected != current:
        raise ValueError("Registration plan does not match exact candidate sources")
    # Import DB dependencies only for explicit apply. All checks precede writes.
    from sqlalchemy import select
    from app.database import get_session_factory
    from app.models.content import QuestionMetadata, TrustRecord
    from app.models.learning import Skill

    items = current["items"]
    selected = {item["id"] for item in items}
    by_id = {q["id"]: normalize_question(q) for q in records
             if isinstance(q, dict) and isinstance(q.get("id"), str) and q["id"] in selected}
    async with get_session_factory()() as session:
        ids = [x["id"] for x in items]
        skill_ids = sorted({x["skill_id"] for x in items})
        installed = set()
        for start in range(0, len(skill_ids), 250):
            result = await session.execute(select(Skill.name).where(
                Skill.name.in_(skill_ids[start:start + 250]), Skill.is_active.is_(True)))
            installed.update(result.scalars().all())
        if set(skill_ids) != installed:
            raise ValueError("Canonical skills are missing from the database")
        existing = {}
        for start in range(0, len(ids), 250):
            result = await session.execute(select(QuestionMetadata).where(
                QuestionMetadata.question_id.in_(ids[start:start + 250])
            ).order_by(QuestionMetadata.question_id).with_for_update())
            existing.update((row.question_id, row) for row in result.scalars().all())
        new = [item for item in items
               if classify_existing(existing.get(item["id"]), bank, item) == "new"]
        for item in new:
            q = by_id[item["id"]]
            session.add(QuestionMetadata(
                question_id=item["id"], topic=q["topic"], sub_topic=q.get("sub_topic"),
                difficulty=q["difficulty"], companies=q["companies"], trust_status="UNVERIFIED",
                serving_status="UNPUBLISHED", is_active=True, content_bank=bank,
                content_hash=item["hash"], content_version=item["version"],
                canonical_skill_id=item["skill_id"], estimated_minutes=item["estimated_minutes"]))
        await session.flush()
        for item in new:
            session.add(TrustRecord(question_id=item["id"], from_status="UNVERIFIED",
                to_status="UNVERIFIED", reviewed_by=actor,
                review_notes=f"register | {item['hash']} | {reason}"))
        # Unique question_id constraint protects concurrent inserts. Failure rolls
        # back the transaction; rerun the same pinned plan after reconciliation.
        await session.commit()
    return {"registered": len(new), "unchanged": len(items) - len(new),
            "plan_sha256": current["plan_sha256"], "publication_authorized": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["plan", "apply"])
    p.add_argument("bank")
    p.add_argument("--output", type=Path)
    p.add_argument("--plan", type=Path)
    p.add_argument("--actor")
    p.add_argument("--reason")
    p.add_argument("--eligible-only", action="store_true", help="Plan only structurally registrable items; include exact exclusions")
    args = p.parse_args()
    if args.action == "plan":
        records, current = load_bank(args.bank, eligible_only=args.eligible_only)
        if args.output is None:
            p.error("--output is required")
        with args.output.open("x", encoding="utf-8") as handle:
            json.dump(current, handle, indent=2)
            handle.write("\n")
        result = {"planned": len(current["items"]), "excluded": len(current.get("excluded", [])), "plan_sha256": current["plan_sha256"],
                  "publication_authorized": False}
    else:
        if args.eligible_only:
            p.error("--eligible-only is a planning option; apply uses the exact saved plan")
        if args.plan is None:
            p.error("--plan is required")
        expected = json.loads(args.plan.read_text(encoding="utf-8"))
        records = read_bank(args.bank)
        result = asyncio.run(apply_plan(args.bank, records, expected, args.actor, args.reason))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
