-- BountyCode — consented analytics event idempotency
--
-- Client retries carry an opaque idempotency_key in analytics event metadata.
-- The index is partial so legacy events and events from clients that predate
-- this contract remain untouched. Anonymous events use a fixed UUID sentinel
-- because PostgreSQL unique indexes otherwise treat NULL user_ids as distinct.

DO $migration$
DECLARE
    event_columns text[];
BEGIN
    SELECT array_agg(attname::text ORDER BY attname::text)
    INTO event_columns
    FROM pg_attribute
    WHERE attrelid = to_regclass('analytics_events')
      AND attnum > 0 AND NOT attisdropped;

    IF event_columns @> ARRAY['event', 'meta', 'user_id']::text[] THEN
        EXECUTE $sql$
            CREATE UNIQUE INDEX IF NOT EXISTS
                uq_analytics_events_legacy_event_user_idempotency
            ON analytics_events (
                COALESCE(user_id, '00000000-0000-0000-0000-000000000000'::uuid),
                event,
                NULLIF(meta->>'idempotency_key', '')
            )
            WHERE meta ? 'idempotency_key'
              AND NULLIF(meta->>'idempotency_key', '') IS NOT NULL
        $sql$;
    ELSIF event_columns @> ARRAY['event_type', 'properties', 'user_id']::text[] THEN
        EXECUTE $sql$
            CREATE UNIQUE INDEX IF NOT EXISTS
                uq_analytics_events_canonical_event_user_idempotency
            ON analytics_events (
                COALESCE(user_id, '00000000-0000-0000-0000-000000000000'::uuid),
                event_type,
                NULLIF(properties->>'idempotency_key', '')
            )
            WHERE properties ? 'idempotency_key'
              AND NULLIF(properties->>'idempotency_key', '') IS NOT NULL
        $sql$;
    ELSE
        RAISE EXCEPTION 'Analytics event schema is not recognized for idempotency';
    END IF;
END
$migration$;
