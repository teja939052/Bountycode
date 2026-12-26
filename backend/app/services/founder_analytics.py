"""Founder analytics. Read and write the existing PostgreSQL event store.

The deployed historical event schema and fresh ORM schema are both supported.
Only coarse, allowlisted metadata is retained; traffic is not identity evidence.
"""
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

PAGES = frozenset({
    "", "login", "register", "dashboard", "home", "hub", "prepare", "journey",
    "practice", "question-bank", "compiler", "mock-oa", "interview", "pricing",
    "onboarding", "demo", "lessons", "study", "profile", "progress", "company-prep",
    "company-tracks", "aptitude", "leaderboard", "career", "resume", "analytics",
    "today", "blog", "blogs", "concepts", "learning", "settings", "sql", "compete",
})
AREAS = frozenset({"today", "journey", "practice", "companies", "assessments", "interview", "progress", "profile"})
DEVICES = frozenset({"desktop", "mobile", "tablet", "unknown"})
SOURCES = frozenset({"direct", "search", "social", "referral", "internal", "unknown"})


def clean_page(path: str, area: str = "") -> str | None:
    if not path.startswith("/") or path.startswith("//"):
        return None
    root = path.split("?", 1)[0].split("#", 1)[0].split("/")[1]
    if root not in PAGES:
        return None
    if root == "prepare" and area in AREAS:
        return "/prepare/" + area
    return "/" + root


async def event_layout(db: AsyncSession) -> str:
    cols = set((await db.execute(text("""
        select attname from pg_attribute
        where attrelid = to_regclass('analytics_events') and attnum > 0 and not attisdropped
    """))).scalars())
    if {"event", "path", "meta", "timestamp", "date", "hour", "user_id"} <= cols:
        return "legacy"
    if {"event_type", "properties", "created_at", "user_id"} <= cols:
        return "canonical"
    raise RuntimeError("Analytics event schema is not recognized")


async def record_page(db: AsyncSession, *, path: str, user_id: UUID | None,
                      device: str, source: str, country: str) -> None:
    import json
    now = datetime.now(timezone.utc)
    country = country.upper()
    country = country if len(country) == 2 and country.isascii() and country.isalpha() and country not in {"XX","ZZ","T1"} else "Unknown"
    meta = {"path": path, "device": device if device in DEVICES else "unknown",
            "source": source if source in SOURCES else "unknown", "country": country,
            "analytics_consent": "granted"}
    values = {"path": path, "uid": user_id, "meta": json.dumps(meta),
              "now": now, "date": now.date().isoformat(), "hour": now.hour}
    if await event_layout(db) == "legacy":
        sql = """insert into analytics_events (event,path,user_id,meta,timestamp,date,hour)
                 values ('page_view',:path,:uid,cast(:meta as jsonb),:now,:date,:hour)"""
    else:
        sql = """insert into analytics_events (event_type,user_id,properties,created_at)
                 values ('page_view',:uid,cast(:meta as jsonb),:now)"""
    await db.execute(text(sql), values)


async def record_event(db: AsyncSession, *, event: str, properties: dict,
                       user_id: UUID | None) -> None:
    """Persist a privacy-minimal allowlisted product event in either schema."""
    import json

    now = datetime.now(timezone.utc)
    safe_event = event.strip()[:100]
    safe_properties = {
        str(key)[:80]: value for key, value in (properties or {}).items()
        if isinstance(key, str) and isinstance(value, (str, int, float, bool, type(None)))
    }
    safe_properties["path"] = clean_page(str(safe_properties.get("path", "/"))) or ""
    safe_properties["analytics_consent"] = "granted"
    values = {"event": safe_event, "uid": user_id,
              "props": json.dumps(safe_properties), "now": now,
              "date": now.date().isoformat(), "hour": now.hour,
              "path": safe_properties["path"]}
    if await event_layout(db) == "legacy":
        sql = """insert into analytics_events (event,path,user_id,meta,timestamp,date,hour)
                 values (:event,:path,:uid,cast(:props as jsonb),:now,:date,:hour)"""
    else:
        sql = """insert into analytics_events (event_type,user_id,properties,created_at)
                 values (:event,:uid,cast(:props as jsonb),:now)"""
    await db.execute(text(sql), values)


async def founder_overview(db: AsyncSession, days: int) -> dict:
    now = datetime.now(timezone.utc)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    start = today - timedelta(days=days - 1)
    params = {"start": start, "today": today, "now": now, "week": now-timedelta(days=7),
              "recent": now-timedelta(minutes=5)}
    layout = await event_layout(db)
    # Expressions are fixed code constants, never interpolated from request data.
    event, stamp, meta, path = (("event", "timestamp", "meta", "path") if layout == "legacy"
                               else ("event_type", "created_at", "properties", "properties->>'path'"))
    events = f"""select user_id, {stamp} as ts, {meta} as props, {path} as page
                from analytics_events where {event} = 'page_view' and {stamp} >= :start
                and {stamp} <= :now
                and {meta}->>'analytics_consent' = 'granted'"""
    async def rows(sql: str) -> list[dict]:
        return [dict(r) for r in (await db.execute(text(sql), params)).mappings()]
    users = (await rows("""select count(*) as registered_users,
        count(*) filter(where created_at >= :today and created_at <= :now) as today_signups,
        count(*) filter(where created_at >= :start and created_at <= :now) as period_signups,
        count(*) filter(where email_verified) as verified_accounts
        from users"""))[0]
    traffic = (await rows(f"""with e as ({events}) select count(*) as page_views,
        count(*) filter(where ts >= :today) as today_views,
        count(distinct user_id) as active_registered,
        count(distinct user_id) filter(where ts >= :recent) as recent_registered,
        count(*) filter(where ts >= :recent) as recent_views,
        count(*) filter(where user_id is null) as anonymous_views,
        min(ts) as first_view from e"""))[0]
    learning = (await rows("""select count(*) as learning_attempts,
        count(distinct user_id) as active_learners
        from learning_attempts where created_at >= :start and created_at <= :now"""))[0]
    daily = await rows(f"""with e as ({events}), d as (
      select generate_series(cast(:start as timestamptz),cast(:today as timestamptz),interval '1 day') as day
    ), v as (
      select date_trunc('day',ts at time zone 'UTC')::date as day,count(*) as views,
      count(distinct user_id) as active from e group by 1
    ), u as (
      select (created_at at time zone 'UTC')::date as day,count(*) as signups
      from users where created_at >= :start and created_at <= :now group by 1
    ) select to_char(d.day at time zone 'UTC','YYYY-MM-DD') as date,
      coalesce(v.views,0) as views,coalesce(v.active,0) as active,coalesce(u.signups,0) as signups
      from d left join v on v.day=(d.day at time zone 'UTC')::date
      left join u on u.day=(d.day at time zone 'UTC')::date order by d.day""")
    breakdowns = {}
    for key, expr in {"pages":"page", "countries":"props->>'country'",
                      "devices":"props->>'device'", "sources":"props->>'source'"}.items():
        # Historical paths may contain identifiers: only expose allowlisted normalized routes.
        data = await rows(f"""with e as ({events}) select coalesce(nullif({expr},''),'Unknown') as label,
                              count(*) as views from e group by 1 order by 2 desc,1 limit 100""")
        grouped = {}
        for item in data:
            label = item["label"]
            if key == "pages":
                if not (label.startswith("/prepare/") and label.removeprefix("/prepare/") in AREAS):
                    label = clean_page(label) or "Other"
            elif key == "countries":
                label = label if len(label)==2 and label.isascii() and label.isalpha() else "Unknown"
            elif key == "devices":
                label = label if label in DEVICES else "Unknown"
            elif key == "sources":
                label = label if label in SOURCES else "Unknown"
            grouped[label] = grouped.get(label,0) + item["views"]
        breakdowns[key] = [{"label": k, "views": v} for k,v in sorted(grouped.items(),key=lambda x:(-x[1],x[0]))[:12]]
    hourly = await rows(f"""with e as ({events}) select extract(hour from ts at time zone 'UTC')::int as hour,
        count(*) as views from e group by 1 order by 1""")
    plans = await rows("select plan as label,count(*) as count from users group by plan order by count desc")
    activities = await rows("""select activity_type as label,count(*) as count from learning_attempts
         where created_at >= :start and created_at <= :now group by 1 order by 2 desc limit 12""")
    return {"as_of":now.isoformat(),"days":days,"timezone":"UTC","metrics":{**users,**traffic,**learning},
            "daily":daily,**breakdowns,"hourly":hourly,"plans":plans,"activities":activities,
            "coverage":"Page views are best-effort events, not unique anonymous visitors. Country is approximate; historical coverage may be incomplete.",
            "privacy":{"analytics_consent_required":True,
                       "included_events":"analytics_consent=granted",
                       "excluded_events":"missing or denied analytics consent",
                       "historical_events_without_consent_not_backfilled":True}}
