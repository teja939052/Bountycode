"""Daily traffic rollups supporting both known database layouts."""
from datetime import datetime, timedelta, timezone
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import text
from app.database import get_session_factory
from app.services.founder_analytics import event_layout

VIEWS = "traffic.page_views.v1"
ACTIVE = "traffic.active_registered.v1"
LOCK_ID = 724190381632


def validate_days(days):
    if type(days) is not int or not 1 <= days <= 31:
        raise ValueError("days must be an integer from 1 to 31")


async def refresh_daily(db, days=2, now=None):
    validate_days(days)

    locked = (await db.execute(
        text("SELECT pg_try_advisory_xact_lock(:key)"),
        {"key": LOCK_ID}
    )).scalar_one()

    if not locked:
        return {"refreshed": False, "reason": "busy"}

    layout = await event_layout(db)

    columns = set((await db.execute(text("""
        SELECT attname FROM pg_attribute
        WHERE attrelid = to_regclass('analytics_rollups')
        AND attnum > 0 AND NOT attisdropped
    """))).scalars())

    canonical = {
        "id", "metric_name", "metric_value", "period",
        "period_start", "period_end", "created_at"
    }

    legacy = {
        "id", "bucket", "date", "count",
        "unique_users", "created_at"
    }

    if canonical <= columns and not legacy <= columns:
        rollup_layout = "canonical"
    elif legacy <= columns and not canonical <= columns:
        rollup_layout = "legacy"
    else:
        raise RuntimeError("Unsupported analytics rollup schema")

    if layout != rollup_layout:
        raise RuntimeError("Mixed analytics schemas require migration review")

    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("Timezone-aware timestamp required")

    now = now.astimezone(timezone.utc)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)

    event, stamp = (
        ("event", "timestamp") if layout == "legacy"
        else ("event_type", "created_at")
    )

    written = 0

    for offset in range(days - 1, -1, -1):
        start = today - timedelta(days=offset)
        end = start + timedelta(days=1)

        counts = (await db.execute(text(f"""
            SELECT count(*) AS views,
                   count(DISTINCT user_id) AS active
            FROM analytics_events
            WHERE {event} = 'page_view'
              AND {stamp} >= :start
              AND {stamp} < :stop
        """), {
            "start": start,
            "stop": min(end, now)
        })).one()

        views, active = map(int, counts)

        if layout == "legacy":
            await db.execute(text("""
                INSERT INTO analytics_rollups
                    (bucket, date, count, unique_users)
                VALUES (:bucket, :day, :views, :active)
                ON CONFLICT (bucket, date) DO UPDATE SET
                    count = EXCLUDED.count,
                    unique_users = EXCLUDED.unique_users
            """), {
                "bucket": VIEWS,
                "day": start.date().isoformat(),
                "views": views,
                "active": active
            })
            written += 1

        else:
            for metric, value in ((VIEWS, views), (ACTIVE, active)):
                identity = uuid5(
                    NAMESPACE_URL,
                    "bountycode:daily:" + metric + ":" +
                    start.date().isoformat()
                )

                result = await db.execute(text("""
                    INSERT INTO analytics_rollups
                        (id, metric_name, metric_value, period,
                         period_start, period_end)
                    VALUES
                        (:id, :metric, :value, 'day', :start, :end)
                    ON CONFLICT (id) DO UPDATE SET
                        metric_value = EXCLUDED.metric_value
                    WHERE analytics_rollups.metric_name = EXCLUDED.metric_name
                      AND analytics_rollups.period = EXCLUDED.period
                      AND analytics_rollups.period_start = EXCLUDED.period_start
                      AND analytics_rollups.period_end = EXCLUDED.period_end
                    RETURNING id
                """), {
                    "id": identity,
                    "metric": metric,
                    "value": value,
                    "start": start,
                    "end": end
                })

                result.scalar_one()
                written += 1

    return {
        "refreshed": True,
        "days": days,
        "layout": layout,
        "rows_written": written,
        "timestamp": now.isoformat()
    }


async def refresh_page_rollups(days=2):
    validate_days(days)
    async with get_session_factory().begin() as db:
        result = await refresh_daily(db, days)
    return result
