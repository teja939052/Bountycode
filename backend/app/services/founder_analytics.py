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
MAX_IDEMPOTENCY_KEY_LENGTH = 255

# Journey telemetry is deliberately narrower than the general product event
# endpoint. It is an observation, never grading evidence.
REPAIR_RETEST_COMPLETED = "repair_retest_completed"
JOURNEY_SIGNAL_VERSION = "v1"


def normalize_journey_signal(event: str, properties: dict) -> dict | None:
    """Validate the one persisted journey signal currently supported."""
    if event != REPAIR_RETEST_COMPLETED:
        return None
    values = properties or {}
    repair_id = values.get("repair_id")
    attempt_id = values.get("attempt_id")
    if not all(isinstance(value, str) and value.strip() for value in (repair_id, attempt_id)):
        return None
    if len(repair_id) > 100 or len(attempt_id) > 100:
        return None
    return {
        "repair_id": repair_id.strip(),
        "attempt_id": attempt_id.strip(),
        "journey_signal_version": JOURNEY_SIGNAL_VERSION,
    }


def reconcile_journey_signal_counts(server_authoritative_retests: int,
                                    observed_retest_completions: int) -> dict:
    """Compare telemetry with canonical retest rows without merging authority."""
    difference = server_authoritative_retests - observed_retest_completions
    return {
        "repair_retest_completed_observed": observed_retest_completions,
        "server_authoritative_retests": server_authoritative_retests,
        "difference": difference,
        "status": "matched" if difference == 0 else "needs_reconciliation",
        "definition": "consented client telemetry compared with server-owned retest_attempts; telemetry is observational and never grading evidence",
        "consent_required": True,
    }


def _ratio(numerator: int | None, denominator: int | None) -> float | None:
    """Return a bounded ratio only when both real counts support it."""
    if numerator is None or denominator is None or denominator == 0:
        return None
    return round(float(numerator) / float(denominator), 4)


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


def _normalize_idempotency_key(value: str | None) -> str | None:
    """Keep the client key opaque and bounded; blank keys are legacy writes."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not value:
        return None
    return value[:MAX_IDEMPOTENCY_KEY_LENGTH]


async def _insert_event(db: AsyncSession, *, sql: str, values: dict,
                        idempotency_key: str | None) -> bool:
    """Insert once when keyed, returning whether this request created a row.

    The unique index from the analytics idempotency migration is the authority.
    ``ON CONFLICT DO NOTHING`` makes retries safe under concurrent requests;
    checking first would still permit a race between two browser retries.
    """
    if idempotency_key is None:
        await db.execute(text(sql), values)
        return True
    result = await db.execute(text(sql + " ON CONFLICT DO NOTHING RETURNING id"), values)
    return result.scalar_one_or_none() is not None


async def record_page(db: AsyncSession, *, path: str, user_id: UUID | None,
                      device: str, source: str, country: str,
                      idempotency_key: str | None = None) -> bool:
    import json
    now = datetime.now(timezone.utc)
    country = country.upper()
    country = country if len(country) == 2 and country.isascii() and country.isalpha() and country not in {"XX","ZZ","T1"} else "Unknown"
    meta = {"path": path, "device": device if device in DEVICES else "unknown",
            "source": source if source in SOURCES else "unknown", "country": country,
            "analytics_consent": "granted"}
    idempotency_key = _normalize_idempotency_key(idempotency_key)
    if idempotency_key is not None:
        meta["idempotency_key"] = idempotency_key
    values = {"path": path, "uid": user_id, "meta": json.dumps(meta),
              "now": now, "date": now.date().isoformat(), "hour": now.hour}
    if await event_layout(db) == "legacy":
        sql = """insert into analytics_events (event,path,user_id,meta,timestamp,date,hour)
                 values ('page_view',:path,:uid,cast(:meta as jsonb),:now,:date,:hour)"""
    else:
        sql = """insert into analytics_events (event_type,user_id,properties,created_at)
                 values ('page_view',:uid,cast(:meta as jsonb),:now)"""
    return await _insert_event(db, sql=sql, values=values,
                               idempotency_key=idempotency_key)


async def record_event(db: AsyncSession, *, event: str, properties: dict,
                       user_id: UUID | None,
                       idempotency_key: str | None = None) -> bool:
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
    idempotency_key = _normalize_idempotency_key(idempotency_key)
    if idempotency_key is not None:
        safe_properties["idempotency_key"] = idempotency_key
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
    return await _insert_event(db, sql=sql, values=values,
                               idempotency_key=idempotency_key)


async def record_journey_signal(db: AsyncSession, *, event: str, properties: dict,
                                user_id: UUID | None,
                                analytics_consent: str | None,
                                idempotency_key: str | None = None) -> bool:
    """Persist one consented, non-authoritative journey observation."""
    if analytics_consent != "granted":
        return False
    normalized = normalize_journey_signal(event, properties)
    if normalized is None:
        return False
    return await record_event(db, event=event, properties=normalized,
                              user_id=user_id,
                              idempotency_key=idempotency_key)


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
    all_events = f"""select user_id, {stamp} as ts, {event} as event_type, {meta} as props
                    from analytics_events where {stamp} >= :start and {stamp} <= :now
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
    lesson_metrics = (await rows("""select count(*) as lesson_starts,
        count(*) filter(where completed is true) as lesson_completions,
        count(distinct user_id) as lesson_users
        from learning_sessions where created_at >= :start and created_at <= :now"""))[0]
    module_attempt_metrics = (await rows("""select
        count(*) filter(where item.submission->>'is_submission' = 'true')
            as module_attempts,
        count(*) filter(where item.submission->>'is_submission' = 'true'
            and item.submission #>> '{result,correct}' = 'true') as module_passes,
        count(distinct learning_session.user_id) filter(
            where item.submission->>'is_submission' = 'true') as module_attempt_users
        from learning_sessions as learning_session
        cross join lateral jsonb_array_elements(
            case when jsonb_typeof(learning_session.submissions) = 'array'
                 then learning_session.submissions else '[]'::jsonb end
        ) as item(submission)
        where learning_session.created_at >= :start
          and learning_session.created_at <= :now"""))[0]
    independent_metrics = (await rows("""select
        count(*) filter(where evidence_type = 'independent'
            and attempt_metadata->>'server_graded' = 'true') as independent_attempts,
        count(*) filter(where evidence_type = 'independent' and passed is true
            and attempt_metadata->>'server_graded' = 'true') as independent_passes
        from learning_attempts where created_at >= :start and created_at <= :now"""))[0]
    mastery_metrics = (await rows("""select count(*) as independent_mastery_pairs
        from (
          select distinct state.user_id, state.skill_id
          from learner_skill_state state
          join learning_attempts attempt on attempt.user_id = state.user_id
            and attempt.skill_id = state.skill_id
          where state.score >= 80
            and attempt.evidence_type = 'independent'
            and attempt.passed is true
            and attempt.attempt_metadata->>'server_graded' = 'true'
            and attempt.created_at >= :start and attempt.created_at <= :now
        ) mastered"""))[0]
    repair_metrics = (await rows("""select
        count(*) as retests,
        count(*) filter(where resolved is true) as resolved_retests
        from retest_attempts where created_at >= :start and created_at <= :now"""))[0]
    journey_signal_metrics = (await rows(f"""with e as ({all_events})
        select count(*) filter(where event_type = '{REPAIR_RETEST_COMPLETED}')
            as observed_retest_completions
        from e"""))[0]
    canonical_retests = int(repair_metrics["retests"] or 0)
    observed_retests = int(journey_signal_metrics["observed_retest_completions"] or 0)
    error_metrics = (await rows(f"""with e as ({all_events})
        select count(*) filter(where lower(coalesce(event_type, '')) in
            ('error','client_error','request_error')) as consented_errors
        from e"""))[0]
    payments = (await rows("""select status as label, count(*) as count
        from billing_records group by status order by status"""))
    content = (await rows("""select trust_status as label, serving_status,
        count(*) as count from question_metadata group by trust_status, serving_status
        order by trust_status, serving_status"""))
    cohort_retention = (await rows(f"""with signups as (
          select id, created_at::date as cohort_day from users
          where created_at >= :start and created_at <= :now
        ), activity as (
          select distinct user_id, (ts at time zone 'UTC')::date as active_day
          from ({events}) consented
          where user_id is not null
        ) select
          count(*) as signup_cohort,
          count(*) filter(where exists(select 1 from activity a
            where a.user_id = signups.id and a.active_day = signups.cohort_day + 1)) as d1,
          count(*) filter(where exists(select 1 from activity a
            where a.user_id = signups.id and a.active_day = signups.cohort_day + 7)) as d7
        from signups"""))[0]
    launch_metrics = {
        "activation": {
            "lesson_activated_users": int(lesson_metrics["lesson_users"] or 0),
            "definition": "unique users with a durable learning session started in the selected window",
        },
        "retention": {
            "signup_cohort": int(cohort_retention["signup_cohort"] or 0),
            "d1": int(cohort_retention["d1"] or 0),
            "d7": int(cohort_retention["d7"] or 0),
            "d1_rate": _ratio(cohort_retention["d1"], cohort_retention["signup_cohort"]),
            "d7_rate": _ratio(cohort_retention["d7"], cohort_retention["signup_cohort"]),
            "definition": "consented authenticated page-view activity on cohort day plus one/seven days",
        },
        "lessons": {
            "starts": int(lesson_metrics["lesson_starts"] or 0),
            "completions": int(lesson_metrics["lesson_completions"] or 0),
            "completion_rate": _ratio(lesson_metrics["lesson_completions"], lesson_metrics["lesson_starts"]),
            "module_attempts": int(module_attempt_metrics["module_attempts"] or 0),
            "module_passes": int(module_attempt_metrics["module_passes"] or 0),
            "module_attempt_users": int(module_attempt_metrics["module_attempt_users"] or 0),
            "definition": "durable learning_sessions created and completed in the selected window; module attempts are server-persisted scored submissions and remain formative, not independent evidence",
        },
        "independent_mastery": {
            "attempts": int(independent_metrics["independent_attempts"] or 0),
            "passes": int(independent_metrics["independent_passes"] or 0),
            "mastery_pairs": int(mastery_metrics["independent_mastery_pairs"] or 0),
            "definition": "server-graded independent attempts; mastery pair means learner_skill_state score >= 80 with a passed independent attempt",
        },
        "repair_effectiveness": {
            "retests": canonical_retests,
            "resolved_retests": int(repair_metrics["resolved_retests"] or 0),
            "resolved_rate": _ratio(repair_metrics["resolved_retests"], repair_metrics["retests"]),
            "definition": "resolved server-owned retest_attempts divided by retests in the selected window",
        },
        "journey_reconciliation": reconcile_journey_signal_counts(
            canonical_retests, observed_retests
        ),
        "errors": {
            "consented_client_errors": int(error_metrics["consented_errors"] or 0),
            "definition": "allowlisted error event types in consented page-view telemetry; not a complete server error count",
        },
        "payments": {
            "by_status": [{"status": row["label"], "count": int(row["count"] or 0)} for row in payments],
            "definition": "billing_records grouped by processor-backed status; no revenue inferred",
        },
        "content_approval": {
            "by_trust_and_serving_status": [
                {"trust_status": row["label"], "serving_status": row["serving_status"], "count": int(row["count"] or 0)}
                for row in content
            ],
            "definition": "question_metadata trust and serving states; content counts are not learner quality claims",
        },
        "latency": {"available": False, "value": None, "reason": "No persisted request-latency source is available in the canonical schema."},
    }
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
            "launch_metrics":launch_metrics,
            "daily":daily,**breakdowns,"hourly":hourly,"plans":plans,"activities":activities,
            "coverage":"Page views are best-effort events, not unique anonymous visitors. Country is approximate; historical coverage may be incomplete.",
            "privacy":{"analytics_consent_required":True,
                       "included_events":"analytics_consent=granted",
                       "excluded_events":"missing or denied analytics consent",
                       "historical_events_without_consent_not_backfilled":True}}
