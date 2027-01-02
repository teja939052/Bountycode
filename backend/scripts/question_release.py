"""Explicit operator-only question release workflow.

Run from backend/ with a restricted database operator credential:
  python -m scripts.question_release inspect BANK QUESTION_ID
  python -m scripts.question_release register BANK QUESTION_ID --hash ... --version ... --skill ... --minutes ... --actor ... --reason ...
  python -m scripts.question_release automated_checked BANK QUESTION_ID --hash ... --actor ... --reason ...
  python -m scripts.question_release human_reviewed BANK QUESTION_ID --hash ... --actor ... --reason ...
  python -m scripts.question_release trust BANK QUESTION_ID --hash ... --actor ... --reason ...
  python -m scripts.question_release publish BANK QUESTION_ID --hash ... --actor ... --reason ...
  python -m scripts.question_release revoke BANK QUESTION_ID --hash ... --actor ... --reason ...

The operator attests to external evidence. This script does not perform
independent review or grant trust automatically. No bulk promotion.
"""
import argparse
import asyncio
import json
import hashlib
from sqlalchemy import select, func, cast, BigInteger
from app.database import get_session_factory
from app.models.content import QuestionMetadata, TrustRecord
from app.models.learning import Skill
from app.services.question_store import get_source_question, _resolve, _release_query
from app.services.question_release import digest, normalize_question, resolve_release, family_publication_blocker, exact_choice_family
from app.services.cognitive_evidence import mapping_snapshot
from app.services.skill_taxonomy import is_canonical
from app.services.lesson_choice_exposure import lesson_choice_exposure_blocker

STAGES = {
    "automated_checked": ("UNVERIFIED", "AUTOMATED_CHECKED"),
    "human_reviewed": ("AUTOMATED_CHECKED", "HUMAN_REVIEWED"),
    "trust": ("HUMAN_REVIEWED", "TRUSTED"),
}


async def run(args):
    raw = get_source_question(args.bank, args.question_id)
    if args.action != "revoke":
        if raw is None:
            raise ValueError("No unique item in eligible source bank")
        q = normalize_question(raw)
        actual = digest(raw)
        if args.action == "inspect":
            print(json.dumps({"id": q["id"], "hash": actual, "format": q["format"],
                              "topic": q["topic"], "difficulty": q["difficulty"]}))
            return
        if actual != args.hash:
            raise ValueError("Reviewed source hash does not match deployed content")
    if not args.actor or not args.actor.strip() or not args.reason or len(args.reason.strip()) < 20:
        raise ValueError("Named operator and evidence reference/reason required")
    async with get_session_factory()() as session:
        row = (await session.execute(select(QuestionMetadata).where(
            QuestionMetadata.question_id == args.question_id).with_for_update())).scalar_one_or_none()
        async def reject_transition(message):
            # Rejections against a bound row are auditable but never mutate
            # its release status, active flag, or source binding.
            session.add(TrustRecord(question_id=row.question_id,
                                    from_status=row.trust_status, to_status=row.trust_status,
                                    reviewed_by=args.actor,
                                    review_notes=f"REJECTED {args.action} | {args.hash} | {message}"))
            await session.commit()
            raise ValueError(message)

        if args.action == "register":
            if row is not None and (row.content_hash or row.serving_status != "UNPUBLISHED"):
                raise ValueError("Existing release binding; replacement requires version migration")
            if not args.version or not args.skill or not is_canonical(args.skill) or not 1 <= (args.minutes or 0) <= 120:
                raise ValueError("Explicit version, canonical skill and minutes required")
            binding = raw.get("candidate_binding")
            if binding is not None and binding != {"version":args.version,"skill_id":args.skill,"estimated_minutes":args.minutes}:
                raise ValueError("Registration does not match reviewed candidate binding")
            skill = (await session.execute(select(Skill).where(
                Skill.name == args.skill, Skill.is_active.is_(True)))).scalar_one_or_none()
            if skill is None:
                raise ValueError("Canonical skill is not installed in PostgreSQL")
            if row is None:
                row = QuestionMetadata(question_id=args.question_id, topic=q["topic"], difficulty=q["difficulty"])
                session.add(row)
            before = row.trust_status or "UNVERIFIED"
            row.topic, row.difficulty = q["topic"], q["difficulty"]
            row.sub_topic = q.get("sub_topic")
            row.companies = q["companies"]
            row.trust_status, row.serving_status = "UNVERIFIED", "UNPUBLISHED"
            row.content_bank, row.content_hash = args.bank, args.hash
            row.content_version, row.canonical_skill_id = args.version, args.skill
            row.estimated_minutes, row.is_active = args.minutes, True
            after = "UNVERIFIED"
        else:
            if row is None or row.content_bank != args.bank or row.content_hash != args.hash:
                raise ValueError("Release binding not found or hash mismatch")
            if row.serving_status in {"REVOKED", "QUARANTINED", "DEPRECATED"}:
                await reject_transition("Terminal publication state")
            before = row.trust_status
            if args.action in STAGES:
                expected, after = STAGES[args.action]
                if before != expected or row.serving_status != "UNPUBLISHED":
                    await reject_transition("Invalid trust transition")
                row.trust_status = after
            elif args.action == "publish":
                if before != "TRUSTED" or row.serving_status != "UNPUBLISHED":
                    await reject_transition("Only independently reviewed TRUSTED content can publish")
                metadata = {key: getattr(row, key) for key in (
                    "question_id", "trust_status", "is_active", "content_hash",
                    "content_version", "canonical_skill_id", "estimated_minutes")}
                metadata["serving_status"] = "PUBLISHED"
                candidate = resolve_release(raw, metadata)
                if candidate is None:
                    await reject_transition("Source or release metadata is not eligible")
                blocker = family_publication_blocker(candidate) or lesson_choice_exposure_blocker(candidate)
                if blocker:
                    await reject_transition(blocker)
                mapping = mapping_snapshot(candidate)
                exact = exact_choice_family(candidate)
                keys = (["question-family:" + mapping["family"]] if mapping else [])
                if exact:
                    keys.append("question-exact-choice:" + exact)
                if keys:
                    # Acquire a deterministic order even when both family and exact
                    # choice locks are needed. Unmapped formative choices also lock.
                    for key in sorted(keys):
                        lock_key = int.from_bytes(hashlib.sha256(key.encode()).digest()[:8],
                                                  byteorder="big", signed=True)
                        await session.execute(select(func.pg_advisory_xact_lock(cast(lock_key, BigInteger))))
                    published = (await session.execute(_release_query())).scalars().all()
                    blocker = family_publication_blocker(candidate, (_resolve(item) for item in published))
                    if blocker:
                        await reject_transition(blocker)
                row.serving_status = "PUBLISHED"
                after = before
            elif args.action == "revoke":
                row.serving_status = "REVOKED"
                row.is_active = False
                after = before
            else:
                raise ValueError("Unsupported action")
        await session.flush()
        session.add(TrustRecord(question_id=row.question_id, from_status=before,
                                to_status=after, reviewed_by=args.actor,
                                review_notes=f"{args.action} | {args.hash} | {args.reason}"))
        await session.commit()
        print(json.dumps({"id": args.question_id, "action": args.action, "hash": args.hash}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["inspect", "register", *STAGES, "publish", "revoke"])
    parser.add_argument("bank")
    parser.add_argument("question_id")
    parser.add_argument("--hash")
    parser.add_argument("--version")
    parser.add_argument("--skill")
    parser.add_argument("--minutes", type=int)
    parser.add_argument("--actor")
    parser.add_argument("--reason")
    asyncio.run(run(parser.parse_args()))


if __name__ == "__main__":
    main()
