import os
import re
from pathlib import Path
from uuid import uuid4
from urllib.parse import urlsplit

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.models.operations import AnalyticsEvent
from app.services import admin_analytics as analytics


@pytest.mark.asyncio
@pytest.mark.parametrize("layout", ["legacy", "canonical"])
async def test_admin_analytics(layout):
    url = os.environ["SUPABASE_DB_URL"]
    parsed = urlsplit(url)

    assert parsed.hostname == "127.0.0.1"
    assert parsed.path == "/bountycode_test"
    assert parsed.username == "bountyops_test"

    engine = create_async_engine(url)
    schema = "admin_analytics_test_" + uuid4().hex

    try:
        async with engine.connect() as conn:
            async with conn.begin() as tx:
                identity = (await conn.execute(text(
                    "SELECT current_database(), current_user, "
                    "host(inet_server_addr())"
                ))).one()

                assert tuple(identity) == (
                    "bountycode_test",
                    "bountyops_test",
                    "127.0.0.1"
                )

                await conn.execute(text("CREATE SCHEMA " + schema))
                await conn.execute(text("SET LOCAL search_path TO " + schema))
                await conn.execute(text("SET LOCAL TIME ZONE 'UTC'"))

                await conn.execute(text("""
                    CREATE TABLE users (
                        id UUID PRIMARY KEY,
                        name TEXT,
                        email TEXT,
                        plan TEXT,
                        created_at TIMESTAMPTZ DEFAULT now(),
                        last_active TIMESTAMPTZ DEFAULT now(),
                        supabase_auth_user_id UUID
                    )
                """))

                if layout == "canonical":
                    await conn.run_sync(
                        lambda sync: AnalyticsEvent.__table__.create(
                            sync, checkfirst=False
                        )
                    )
                else:
                    migration = Path(
                        "supabase/migrations/001_initial_schema.sql"
                    ).read_text()

                    ddl = re.search(
                        r"(?ms)^CREATE TABLE analytics_events \(.*?^\);",
                        migration
                    )

                    assert ddl
                    await conn.execute(text(ddl.group()))

                # Redirect explicit public-schema references into
                # the isolated test schema.
                class IsolatedSession:
                    async def execute(self, statement, params=None):
                        sql = str(statement).replace(
                            "public.", schema + "."
                        )
                        return await conn.execute(
                            text(sql), params or {}
                        )

                db = IsolatedSession()

                u1, u2 = uuid4(), uuid4()

                for uid in (u1, u2):
                    await db.execute(text("""
                        INSERT INTO users(id, name, plan)
                        VALUES (:uid, 'Synthetic', 'free')
                    """), {"uid": uid})

                async def event(uid, kind, path, hours):
                    stamp = "now() - (:hours * interval '1 hour')"

                    if layout == "legacy":
                        sql = f"""
                            INSERT INTO analytics_events
                            (user_id,event,path,meta,timestamp,date,hour)
                            VALUES (
                                :uid,:kind,:path,
                                '{{"country":"IN"}}'::jsonb,
                                {stamp},
                                ({stamp})::date::text,
                                extract(hour from {stamp})::int
                            )
                        """
                    else:
                        sql = f"""
                            INSERT INTO analytics_events
                            (user_id,event_type,properties,created_at)
                            VALUES (
                                :uid,:kind,
                                jsonb_build_object(
                                    'path',cast(:path as text),
                                    'country','IN'
                                ),
                                {stamp}
                            )
                        """

                    await db.execute(text(sql), {
                        "uid": uid, "kind": kind,
                        "path": path, "hours": hours
                    })

                await event(u1, "page_view", "/dashboard", 0)
                await event(u1, "page_view", "/prepare", 24)
                await event(None, "page_view", "/dashboard", 0)
                await event(u2, "lesson_started", "/prepare", 0)

                realtime = await analytics.realtime(db)
                assert realtime["total_users"] == 2
                assert realtime["active_last_hour"] == 2

                visitors = await analytics.visitors(db, 7)
                assert sum(r["views"] for r in visitors) == 3

                pages = await analytics.pages(db, 7)
                assert {r["path"]: r["views"] for r in pages} == {
                    "/dashboard": 2, "/prepare": 1
                }

                features = await analytics.features(db, 7)
                assert features[0]["feature"] == "lesson_started"
                assert features[0]["uses"] == 1

                hourly = await analytics.hourly(db, 7)
                assert sum(r["views"] for r in hourly) == 3

                geo = await analytics.geo(db, 7)
                assert geo == [{"country": "IN", "views": 4}]

                retention = await analytics.retention(db, 7)
                assert retention["returning_users"] == 1
                assert retention["retention_rate"] == 50.0

                users = await analytics.users(db, 7, 10)
                assert len(users) == 2
                assert sum(r["total_views"] for r in users) == 2

                summary = await analytics.summary(db)
                assert summary["total_users"] == 2

                await tx.rollback()

        async with engine.connect() as conn:
            result = await conn.execute(
                text("SELECT to_regnamespace(:schema) IS NULL"),
                {"schema": schema}
            )
            assert result.scalar_one() is True

    finally:
        await engine.dispose()
