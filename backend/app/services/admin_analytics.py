"""PostgreSQL-backed admin dashboard queries.

This module intentionally uses the live analytics_events schema: event, path,
meta, timestamp, date, hour. It does not use the obsolete AnalyticsEvent ORM
mapping (event_type/properties/created_at) which doesn't match that table.
All data is exposed only through routes guarded by require_admin.
"""
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def _rows(session: AsyncSession, query: str, **params) -> list[dict]:
    if "from public.analytics_events" in query:
        columns = set((await session.execute(text("""
            SELECT attname FROM pg_attribute
            WHERE attrelid = to_regclass('public.analytics_events')
              AND attnum > 0 AND NOT attisdropped
        """))).scalars())

        legacy = {"event", "path", "meta", "timestamp",
                  "date", "hour", "user_id"}
        canonical = {"event_type", "properties",
                     "created_at", "user_id"}

        if canonical <= columns and not legacy <= columns:
            query = query.replace(
                "from public.analytics_events",
                """from (
                    SELECT user_id,
                           event_type AS event,
                           properties->>'path' AS path,
                           properties AS meta,
                           created_at AS timestamp
                    FROM public.analytics_events
                ) AS analytics_events"""
            )
        elif not (legacy <= columns and not canonical <= columns):
            raise RuntimeError("Unsupported analytics schema")

    result = await session.execute(text(query), params)
    return [dict(r) for r in result.mappings().all()]


async def _one(session: AsyncSession, query: str, **params) -> dict:
    result = await _rows(session, query, **params)
    return result[0] if result else {}


def _days(days: int) -> int:
    return max(1, min(90, days))


async def compiler_visual(session: AsyncSession, days: int = 7) -> dict:
    """Aggregate metrics-only BountyForge evidence from the canonical schema.

    This intentionally fails closed when a deployment still has the retired
    analytics shape. Returning fabricated zeros would hide a migration problem
    from operators.
    """
    columns_result = await session.execute(text("""
        SELECT attname FROM pg_attribute
        WHERE attrelid = to_regclass('public.analytics_events')
          AND attnum > 0 AND NOT attisdropped
    """))
    columns = set(columns_result.scalars())
    required = {"event_type", "properties", "created_at"}
    if not required <= columns:
        raise RuntimeError("Canonical analytics schema is not deployed")
    rows = await _rows(session, """
        SELECT
          coalesce(properties->>'language', 'unknown') AS language,
          coalesce(properties->>'engine', 'unknown') AS engine,
          count(*)::int AS runs,
          count(*) FILTER (WHERE (properties->>'cache_hit') = 'true')::int AS cache_hits,
          count(*) FILTER (WHERE (properties->>'worker_failure') = 'true')::int AS worker_failures,
          count(*) FILTER (WHERE (properties->>'unsupported_construct') = 'true')::int AS unsupported_constructs,
          round(avg(nullif(properties->>'execution_ms', '')::double precision))::int AS avg_execution_ms,
          round(avg(nullif(properties->>'event_count', '')::double precision))::int AS avg_event_count
        FROM public.analytics_events
        WHERE event_type = 'compiler_visual_evidence'
          AND created_at >= now() - (:days * interval '1 day')
        GROUP BY 1, 2
        ORDER BY 1, 2
    """, days=_days(days))
    totals = {
        "runs": sum(int(row.get("runs") or 0) for row in rows),
        "cache_hits": sum(int(row.get("cache_hits") or 0) for row in rows),
        "worker_failures": sum(int(row.get("worker_failures") or 0) for row in rows),
        "unsupported_constructs": sum(int(row.get("unsupported_constructs") or 0) for row in rows),
    }
    return {
        "window_days": _days(days),
        "totals": totals,
        "cache_hit_rate": round(100 * totals["cache_hits"] / totals["runs"], 1) if totals["runs"] else 0.0,
        "worker_failure_rate": round(100 * totals["worker_failures"] / totals["runs"], 1) if totals["runs"] else 0.0,
        "unsupported_construct_rate": round(100 * totals["unsupported_constructs"] / totals["runs"], 1) if totals["runs"] else 0.0,
        "by_language_engine": rows,
    }


async def realtime(session: AsyncSession) -> dict:
    counts = await _one(session, """
        select
          count(*) filter (where event = 'page_view' and timestamp >= date_trunc('day', now()))::int as today_views,
          count(distinct user_id) filter (
            where event = 'page_view' and timestamp >= date_trunc('day', now()))::int as today_unique,
          count(distinct user_id) filter (
            where timestamp >= now() - interval '1 hour')::int as active_last_hour
        from public.analytics_events
    """)
    user_counts = await _one(session, """
        select count(*)::int as total_users,
          count(*) filter (where last_active >= date_trunc('day', now()))::int as active_today
        from public.users
    """)
    return {**counts, **user_counts}


async def visitors(session: AsyncSession, days: int) -> list[dict]:
    return await _rows(session, """
        select timestamp::date::text as date, count(*)::int as views,
          count(*)::int as total_views,
          count(distinct user_id)::int as unique_users
        from public.analytics_events
        where timestamp >= now() - (:days * interval '1 day')
          and event = 'page_view'
        group by timestamp::date
        order by timestamp::date asc
    """, days=_days(days))


async def pages(session: AsyncSession, days: int) -> list[dict]:
    return await _rows(session, """
        select path, count(*)::int as views
        from public.analytics_events
        where timestamp >= now() - (:days * interval '1 day')
          and event = 'page_view'
          and nullif(path, '') is not null
        group by path order by views desc limit 30
    """, days=_days(days))


async def features(session: AsyncSession, days: int) -> list[dict]:
    return await _rows(session, """
        select event as feature, count(*)::int as uses,
          count(*)::int as count
        from public.analytics_events
        where timestamp >= now() - (:days * interval '1 day')
          and event <> 'page_view'
        group by event order by count desc limit 30
    """, days=_days(days))


async def hourly(session: AsyncSession, days: int) -> list[dict]:
    return await _rows(session, """
        select extract(hour from timestamp)::int as hour,
          count(*)::int as views
        from public.analytics_events
        where timestamp >= now() - (:days * interval '1 day')
          and event = 'page_view'
        group by extract(hour from timestamp)
        order by hour
    """, days=_days(days))


async def geo(session: AsyncSession, days: int) -> list[dict]:
    return await _rows(session, """
        select meta->>'country' as country, count(*)::int as views
        from public.analytics_events
        where timestamp >= now() - (:days * interval '1 day')
          and nullif(meta->>'country', '') is not null
        group by country order by views desc
    """, days=_days(days))


async def retention(session: AsyncSession, days: int) -> dict:
    metrics = await _one(session, """
        with per_user as (
          select user_id, count(distinct timestamp::date) as active_days
          from public.analytics_events
          where timestamp >= now() - (:days * interval '1 day')
            and user_id is not null
          group by user_id
        )
        select count(*)::int as total_visitors,
          count(*) filter (where active_days = 1)::int as new_users,
          count(*) filter (where active_days > 1)::int as returning_users
        from per_user
    """, days=_days(days))
    total = metrics.get("total_visitors") or 0
    returning = metrics.get("returning_users") or 0
    return {**metrics, "retention_rate": round(100 * returning / total, 1) if total else 0,
            "definition": "Returning = user active on more than one distinct day in window; anonymous visitors excluded."}


async def users(session: AsyncSession, days: int, limit: int) -> list[dict]:
    return await _rows(session, """
        select u.id::text as user_id, u.name, u.email, u.plan,
          coalesce(e.total_views, 0)::int as total_views,
          coalesce(e.pages_count, 0)::int as pages_count,
          u.last_active
        from public.users u
        left join (
          select user_id,
            count(*) filter (where event = 'page_view')::int as total_views,
            count(distinct path) filter (where event = 'page_view')::int as pages_count
          from public.analytics_events
          where timestamp >= now() - (:days * interval '1 day')
            and user_id is not null
          group by user_id
        ) e on u.id = e.user_id
        order by u.created_at desc
        limit :limit
    """, days=_days(days), limit=max(1, min(100, limit)))


async def summary(session: AsyncSession) -> dict:
    counts = await _one(session, """
        select count(*)::int as total_users,
          count(*) filter (where plan='pro')::int as pro,
          count(*) filter (where plan='lifetime')::int as lifetime,
          count(*) filter (where plan='free')::int as free,
          count(*) filter (where created_at >= date_trunc('day', now()))::int as new_today,
          count(*) filter (where created_at >= now() - interval '7 days')::int as new_this_week,
          count(*) filter (where last_active >= date_trunc('day', now()))::int as active_today,
          count(*) filter (where supabase_auth_user_id is not null)::int as supabase_linked
        from public.users
    """)
    return {
        "total_users": counts.get("total_users", 0),
        "new_today": counts.get("new_today", 0),
        "new_this_week": counts.get("new_this_week", 0),
        "active_today": counts.get("active_today", 0),
        "supabase_linked": counts.get("supabase_linked", 0),
        "plan_counts": {k: counts.get(k, 0) for k in ("free", "pro", "lifetime")},
    }
