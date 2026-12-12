import os
import json
import re
from pathlib import Path
from urllib.parse import urlsplit, unquote
from uuid import uuid4

import asyncpg
import pytest


@pytest.mark.asyncio
@pytest.mark.parametrize("layout", ["legacy", "canonical"])
async def test_analytics_migration(layout):
    url = urlsplit(os.environ["SUPABASE_DB_URL"])

    assert url.hostname == "127.0.0.1"
    assert url.port == 5432
    assert url.username == "bountyops_test"
    assert url.path == "/bountycode_test"
    assert not url.query and not url.fragment

    conn = await asyncpg.connect(
        host="127.0.0.1",
        port=5432,
        database="bountycode_test",
        user="bountyops_test",
        password=unquote(url.password or ""),
        statement_cache_size=0
    )

    root = Path(__file__).resolve().parents[2]
    schema = "migration_test_" + uuid4().hex

    migrations = list(
        (root / "backend/supabase/migrations").glob(
            "*_analytics_canonical_contract.sql"
        )
    )
    assert len(migrations) == 1
    migration = migrations[0].read_text()

    try:
        identity = await conn.fetchrow("""
            SELECT current_database(), current_user,
                   host(inet_server_addr())
        """)

        assert tuple(identity) == (
            "bountycode_test",
            "bountyops_test",
            "127.0.0.1"
        )

        tx = conn.transaction()
        await tx.start()

        try:
            await conn.execute("CREATE SCHEMA " + schema)
            await conn.execute("SET LOCAL search_path TO " + schema)
            await conn.execute("SET LOCAL TIME ZONE 'UTC'")

            await conn.execute(
                "CREATE TABLE users(id UUID PRIMARY KEY)"
            )

            if layout == "legacy":
                initial = (
                    root /
                    "backend/supabase/migrations/001_initial_schema.sql"
                ).read_text()

                for name in (
                    "analytics_events", "analytics_rollups"
                ):
                    ddl = re.search(
                        r"(?ms)^CREATE TABLE " + name + r" \(.*?^\);",
                        initial
                    )

                    assert ddl
                    await conn.execute(ddl.group())

            else:
                await conn.execute("""
                    CREATE TABLE analytics_events (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        user_id UUID REFERENCES users(id)
                            ON DELETE CASCADE,
                        event_type VARCHAR(50) NOT NULL,
                        properties JSONB NOT NULL DEFAULT '{}',
                        created_at TIMESTAMPTZ NOT NULL DEFAULT now()
                    );

                    CREATE TABLE analytics_rollups (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        metric_name VARCHAR(100) NOT NULL,
                        metric_value INTEGER NOT NULL,
                        period VARCHAR(50) NOT NULL,
                        period_start TIMESTAMPTZ NOT NULL,
                        period_end TIMESTAMPTZ NOT NULL,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT now()
                    );
                """)

            for table in (
                "analytics_events", "analytics_rollups"
            ):
                await conn.execute(
                    "ALTER TABLE " + table +
                    " ENABLE ROW LEVEL SECURITY"
                )

            uid, eid = uuid4(), uuid4()

            await conn.execute(
                "INSERT INTO users VALUES($1)", uid
            )

            if layout == "legacy":
                await conn.execute("""
                    INSERT INTO analytics_events
                    (id,event,path,user_id,meta,timestamp,date,hour)
                    VALUES (
                        $1,'page_view','/prepare',$2,
                        '{"country":"IN"}',
                        now(),now()::date::text,
                        extract(hour FROM now())::int
                    )
                """, eid, uid)

                for sql, expected in [
                    (
                        """INSERT INTO analytics_rollups(bucket,date)
                           VALUES('historical','2026-12-12')""",
                        "Historical rollups"
                    ),
                    (
                        """UPDATE analytics_events
                           SET meta='{"path":"/conflict"}'""",
                        "Historical event conversion"
                    )
                ]:
                    nested = conn.transaction()
                    await nested.start()

                    try:
                        await conn.execute(sql)

                        with pytest.raises(
                            asyncpg.PostgresError, match=expected
                        ):
                            await conn.execute(migration)
                    finally:
                        await nested.rollback()

            else:
                await conn.execute("""
                    INSERT INTO analytics_events
                        (id,user_id,event_type,properties)
                    VALUES (
                        $1,$2,'page_view',
                        '{"country":"IN","path":"/prepare"}'
                    )
                """, eid, uid)

            original_stamp = await conn.fetchval(
                (
                    "SELECT timestamp FROM analytics_events WHERE id=$1"
                    if layout == "legacy" else
                    "SELECT created_at FROM analytics_events WHERE id=$1"
                ),
                eid
            )

            async def snapshot():
                return await conn.fetchrow("""
                    SELECT id,user_id,event_type,
                           properties,created_at
                    FROM analytics_events
                    WHERE id=$1
                """, eid)

            await conn.execute(migration)


            from app.models.operations import (
                AnalyticsEvent, AnalyticsRollup
            )

            for model in (AnalyticsEvent, AnalyticsRollup):
                actual = await conn.fetch("""
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE table_schema = current_schema()
                      AND table_name = $1
                """, model.__tablename__)

                assert {r["column_name"] for r in actual} == set(
                    model.__table__.columns.keys()
                )

            first = await snapshot()

            assert first["id"] == eid
            assert first["user_id"] == uid
            assert first["event_type"] == "page_view"
            assert first["created_at"] == original_stamp
            assert json.loads(first["properties"]) == {
                "country": "IN",
                "path": "/prepare"
            }

            # Repeat execution must not alter existing data.
            await conn.execute(migration)
            assert await snapshot() == first

            assert await conn.fetchval("""
                SELECT character_maximum_length
                FROM information_schema.columns
                WHERE table_schema=current_schema()
                  AND table_name='analytics_events'
                  AND column_name='event_type'
            """) == 100

            assert await conn.fetchval("""
                SELECT bool_and(relrowsecurity)
                FROM pg_class
                WHERE oid IN (
                    'analytics_events'::regclass,
                    'analytics_rollups'::regclass
                )
            """) is True

            await conn.execute(
                "DELETE FROM users WHERE id=$1", uid
            )

            assert await conn.fetchval("""
                SELECT user_id IS NULL
                FROM analytics_events WHERE id=$1
            """, eid) is True

            assert await conn.fetchval(
                "SELECT count(*) FROM analytics_events"
            ) == 1

        finally:
            await tx.rollback()

        assert await conn.fetchval(
            "SELECT to_regnamespace($1) IS NULL", schema
        )

    finally:
        await conn.close()
