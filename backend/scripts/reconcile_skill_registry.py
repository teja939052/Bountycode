"""Plan/install missing canonical skill identities; no changes unless --apply.

Run from backend/ with the application database operator credential. Existing
UUIDs, metadata, learner state, evidence and release records are not changed.
The checked-in canonical taxonomy is the source of identity; the code graph
remains the prerequisite authority for the daily scheduler.
"""
import argparse
import asyncio
import json
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from app.database import get_session_factory
from app.models.learning import Skill
from app.services.skill_taxonomy import all_canonical_ids
from app.services.prerequisite_graph import validate_prerequisite_graph


async def reconcile(apply=False):
    errors = validate_prerequisite_graph()
    if errors:
        raise ValueError("Invalid prerequisite graph: " + "; ".join(errors))
    expected = set(all_canonical_ids())
    async with get_session_factory()() as session:
        installed = set((await session.execute(select(Skill.name))).scalars().all())
        missing = sorted(expected - installed)
        if apply and missing:
            await session.execute(insert(Skill).values([
                {"name": sid, "topic": sid.split(".", 1)[0],
                 "sub_topic": sid.split(".", 1)[1], "difficulty": "medium", "is_active": True}
                for sid in missing
            ]).on_conflict_do_nothing(index_elements=["name"]))
            await session.commit()
        active = set((await session.execute(select(Skill.name).where(Skill.is_active.is_(True)))).scalars().all())
        return {"mode": "apply" if apply else "dry_run", "expected": len(expected),
                "active_canonical": len(expected & active),
                "missing_before": missing, "inactive_or_missing_after": sorted(expected - active),
                "preserved_noncanonical": len(installed - expected)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    print(json.dumps(asyncio.run(reconcile(args.apply)), indent=2))


if __name__ == "__main__":
    main()
