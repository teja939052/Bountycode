import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

from app.models.operations import AnalyticsEvent, AnalyticsRollup
from app.services.analytics_rollups import (
    refresh_daily, validate_days, VIEWS, ACTIVE
)


def test_invalid_refresh_windows():
    for value in (0, -1, 32, True, "2", 1.5, None):
        with pytest.raises(ValueError):
            validate_days(value)

    for value in (1, 2, 31):
        validate_days(value)


@pytest.mark.asyncio
@pytest.mark.parametrize("layout", ["canonical", "legacy"])
async def test_daily_rollup_integrity(layout):
    from urllib.parse import urlsplit

    url = os.environ["SUPABASE_DB_URL"]
    parsed = urlsplit(url)

    assert parsed.hostname == "127.0.0.1"
    assert parsed.path == "/bountycode_test"
    assert parsed.username == "bountyops_test"

    engine = create_async_engine(url)
    schema = "analytics_test_" + uuid4().hex

    now = datetime(2026, 12, 12, 12, tzinfo=timezone.utc)
    today = now.replace(hour=0)
    yesterday = today - timedelta(days=1)
    older = today - timedelta(days=2)

    u1, u2 = uuid4(), uuid4()

    try:
        async with engine.connect() as conn:
            async with conn.begin() as outer:
                identity = (await conn.execute(text(
                    "SELECT current_database(), current_user, host(inet_server_addr())"
                ))).one()

                assert tuple(identity) == (
                    "bountycode_test",
                    "bountyops_test",
                    "127.0.0.1"
                )

                await conn.execute(text("CREATE SCHEMA " + schema))
                await conn.execute(text("SET LOCAL search_path TO " + schema))

                assert (await conn.execute(text(
                    "SELECT current_schemas(false)"
                ))).scalar_one() == [schema]

                await conn.execute(text(
                    "CREATE TABLE users (id UUID PRIMARY KEY)"
                ))

                if layout == "canonical":
                    for table in (
                        AnalyticsEvent.__table__,
                        AnalyticsRollup.__table__
                    ):
                        await conn.run_sync(
                            lambda sync: table.create(sync, checkfirst=False)
                        )

                else:
                    migration = Path(
                        "supabase/migrations/001_initial_schema.sql"
                    ).read_text()

                    for name in ("analytics_events", "analytics_rollups"):
                        ddl = re.search(
                            r"(?ms)^CREATE TABLE " + name +
                            r" \(.*?^\);",
                            migration
                        )
                        assert ddl, name
                        await conn.execute(text(ddl.group()))

                async with AsyncSession(
                    bind=conn,
                    join_transaction_mode="create_savepoint"
                ) as db:

                    for uid in (u1, u2):
                        await db.execute(text(
                            "INSERT INTO users(id) VALUES (:id)"
                        ), {"id": uid})

                    async def event(uid, stamp, kind="page_view"):
                        params = {
                            "uid": uid,
                            "stamp": stamp,
                            "kind": kind,
                            "day": stamp.date().isoformat(),
                            "hour": stamp.hour
                        }

                        if layout == "canonical":
                            sql = """
                                INSERT INTO analytics_events
                                    (event_type, user_id, created_at)
                                VALUES (:kind, :uid, :stamp)
                            """
                        else:
                            sql = """
                                INSERT INTO analytics_events
                                    (event, user_id, timestamp, date, hour)
                                VALUES (:kind, :uid, :stamp, :day, :hour)
                            """

                        await db.execute(text(sql), params)

                    async def read_rollups():
                        if layout == "canonical":
                            rows = (await db.execute(text("""
                                SELECT id, metric_name,
                                       metric_value, period_start
                                FROM analytics_rollups
                            """))).all()

                            values = {
                                (stamp.astimezone(timezone.utc).date().isoformat(), metric): value
                                for _, metric, value, stamp in rows
                            }
                        else:
                            rows = (await db.execute(text("""
                                SELECT id, bucket, date, count, unique_users
                                FROM analytics_rollups
                            """))).all()

                            values = {}
                            for _, bucket, day, views, active in rows:
                                assert bucket == VIEWS
                                values[(day, VIEWS)] = views
                                values[(day, ACTIVE)] = active

                        return values, {row[0] for row in rows}

                    await event(u1, yesterday)
                    await event(u1, today)
                    await event(u1, today + timedelta(hours=1))
                    await event(None, today + timedelta(hours=2))

                    # These must not contribute to page-view counts.
                    await event(u2, today, "other_event")
                    await event(u2, now + timedelta(hours=1))
                    await event(u2, older - timedelta(seconds=1))

                    first = await refresh_daily(db, days=3, now=now)
                    assert first["refreshed"] is True
                    assert first["layout"] == layout

                    expected = {
                        (older.date().isoformat(), VIEWS): 0,
                        (older.date().isoformat(), ACTIVE): 0,
                        (yesterday.date().isoformat(), VIEWS): 1,
                        (yesterday.date().isoformat(), ACTIVE): 1,
                        (today.date().isoformat(), VIEWS): 3,
                        (today.date().isoformat(), ACTIVE): 1
                    }

                    values, ids = await read_rollups()
                    assert values == expected

                    assert len(ids) == (
                        6 if layout == "canonical" else 3
                    )

                    await db.commit()

                    # Repeat execution must preserve identities.
                    await refresh_daily(db, days=3, now=now)
                    assert await read_rollups() == (expected, ids)

                    # Late-arriving data must update the rollup.
                    await event(u2, today + timedelta(hours=3))
                    await refresh_daily(db, days=3, now=now)

                    expected[(today.date().isoformat(), VIEWS)] = 4
                    expected[(today.date().isoformat(), ACTIVE)] = 2

                    assert await read_rollups() == (expected, ids)

                    # A separate connection cannot acquire the held lock.
                    async with engine.connect() as other:
                        async with AsyncSession(bind=other) as competing:
                            busy = await refresh_daily(
                                competing, days=3, now=now
                            )
                            assert busy == {
                                "refreshed": False, "reason": "busy"
                            }

                    await db.commit()

                await outer.rollback()

        # Confirm the fixture schema was rolled back.
        async with engine.connect() as conn:
            result = await conn.execute(
                text("SELECT to_regnamespace(:schema) IS NULL"),
                {"schema": schema}
            )
            assert result.scalar_one() is True

    finally:
        await engine.dispose()
