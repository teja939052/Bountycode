"""Verify the real migrated learning schema in an explicitly disposable local DB.

Run only after applying the actual Supabase SQL migrations to the empty
bountycode_migration_test database. This does NOT run schema migrations or
grant production approval. Writes are synthetic and rolled back.
"""
from __future__ import annotations

import asyncio
import os
from urllib.parse import urlsplit
from uuid import uuid4

import asyncpg
from app.models import Base
from app.services.skill_taxonomy import all_canonical_ids

CORE = ("users", "skills", "learning_attempts", "learning_evidence",
        "question_encounters", "bkt_observations", "learning_sessions",
        "diagnostic_sessions", "retest_attempts", "learner_skill_state",
        "audit_logs", "resume_metadata")
PRIVATE = ("question_encounters", "bkt_observations", "learning_sessions",
           "diagnostic_sessions", "retest_attempts", "audit_logs", "resume_metadata")


def local_dsn(url: str) -> str:
    parts = urlsplit(url)
    if (parts.scheme != "postgresql" or parts.hostname not in {"127.0.0.1", "localhost"}
            or parts.path != "/bountycode_migration_test" or not parts.username
            or parts.query or parts.fragment):
        raise ValueError("Use an explicit disposable local bountycode_migration_test PostgreSQL URL")
    return url


def missing_columns(actual: dict[str, set[str]]) -> dict[str, list[str]]:
    return {name: sorted(set(Base.metadata.tables[name].columns.keys()) - actual.get(name, set()))
            for name in CORE if set(Base.metadata.tables[name].columns.keys()) - actual.get(name, set())}


async def verify(url: str) -> dict:
    if not __debug__:
        raise RuntimeError("Schema verification must run with assertions enabled")
    db = await asyncpg.connect(local_dsn(url))
    try:
        assert await db.fetchval("SELECT current_database()") == "bountycode_migration_test"
        columns = {}
        for row in await db.fetch("SELECT table_name,column_name FROM information_schema.columns WHERE table_schema='public'"):
            columns.setdefault(row["table_name"], set()).add(row["column_name"])
        missing = missing_columns(columns)
        assert not missing, f"Missing canonical learning columns: {missing}"
        skills = set(await db.fetchval("SELECT array_agg(name) FROM public.skills") or [])
        assert set(all_canonical_ids()) <= skills, "Canonical skill seed incomplete"
        for table in PRIVATE:
            assert await db.fetchval("SELECT rowsecurity FROM pg_tables WHERE schemaname='public' AND tablename=$1", table)
            for role in ("anon", "authenticated"):
                assert not await db.fetchval(
                    "SELECT has_table_privilege($1,$2,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')",
                    role, "public." + table), f"Unexpected direct {role} grant to {table}"
        # Verify actual durable constraints, not just names. Use an outer
        # rollback and savepoints for each expected uniqueness rejection.
        tx = db.transaction()
        await tx.start()
        try:
            uid, subject, session_id = uuid4(), uuid4(), uuid4()
            await db.execute("""INSERT INTO public.users(id,email,password_hash,name,supabase_auth_user_id)
                VALUES($1,$2,'fixture','Migration test',$3)""", uid, f"{uid}@example.invalid", subject)
            # New records use canonical ORM columns; legacy unknowns remain null.
            audit = await db.fetchrow("""INSERT INTO public.audit_logs(user_id,action,resource,details)
                VALUES($1,'migration-fixture','test','{"synthetic":true}'::jsonb)
                RETURNING resource,created_at,details->>'synthetic' AS synthetic""", uid)
            assert audit["resource"] == "test" and audit["created_at"] and audit["synthetic"] == "true"
            resume = await db.fetchrow("""INSERT INTO public.resume_metadata(user_id,storage_path,file_name)
                VALUES($1,'fixture','fixture') RETURNING original_text,source,analysis::text,optimization_details::text""", uid)
            assert all(resume[key] is None for key in ("original_text", "source"))
            assert resume["analysis"] == resume["optimization_details"] == "{}"
            skill_id = await db.fetchval("SELECT id FROM public.skills WHERE name='coding.variables'")
            encounter = await db.fetchval("""INSERT INTO public.question_encounters(user_id,assessment_session_id,question_id)
                VALUES($1,$2,'migration-fixture') RETURNING id""", uid, session_id)
            await db.execute("""INSERT INTO public.bkt_observations(user_id,encounter_id,skill_id,score,mastery_level)
                VALUES($1,$2,$3,10,'fixture')""", uid, encounter, skill_id)
            await db.execute("""INSERT INTO public.learning_attempts(user_id,skill_id,question_id,activity_type,
                score,evidence_type,assessment_session_id,encounter_id,idempotency_key)
                VALUES($1,$2,'migration-fixture','assessment',10,'independent',$3,$4,'migration-fixture')""",
                uid, skill_id, session_id, encounter)
            duplicate_writes = (
                ("INSERT INTO public.users(email,password_hash,name,supabase_auth_user_id) VALUES($1,'fixture','Fixture',$2)",
                 (f"{uuid4()}@example.invalid", subject)),
                ("INSERT INTO public.question_encounters(user_id,assessment_session_id,question_id) VALUES($1,$2,'migration-fixture')",
                 (uid, session_id)),
                ("INSERT INTO public.bkt_observations(user_id,encounter_id,skill_id,score,mastery_level) VALUES($1,$2,$3,0,'fixture')",
                 (uid, encounter, skill_id)),
                ("INSERT INTO public.learning_attempts(user_id,skill_id,question_id,activity_type,score,evidence_type,idempotency_key) VALUES($1,$2,'migration-fixture','assessment',0,'independent','migration-fixture')",
                 (uid, skill_id)),
            )
            for statement, params in duplicate_writes:
                try:
                    async with db.transaction():
                        await db.execute(statement, *params)
                except asyncpg.UniqueViolationError:
                    pass
                else:
                    raise AssertionError("Expected duplicate write to be rejected")
            assert await db.fetchval("SELECT count(*) FROM public.learning_attempts WHERE user_id=$1", uid) == 1
        finally:
            await tx.rollback()
        assert await db.fetchval("SELECT count(*) FROM public.users WHERE id=$1", uid) == 0
        return {"core_tables": len(CORE), "canonical_skill_ids": len(set(all_canonical_ids())),
                "additional_legacy_skills": len(skills - set(all_canonical_ids())),
                "private_tables": len(PRIVATE), "duplicate_writes_rejected": len(duplicate_writes),
                "synthetic_writes_rolled_back": True, "production_approval": False}
    finally:
        await db.close()


if __name__ == "__main__":
    print(asyncio.run(verify(os.environ["BOUNTYCODE_MIGRATION_TEST_DATABASE_URL"])))
