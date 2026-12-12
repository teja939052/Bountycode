-- Migration candidate: legacy analytics to canonical columns.
-- Execute inside a transaction. Not yet authorized for production.

DO $migration$
DECLARE
    event_columns text[];
    rollup_columns text[];
    event_type_definition text;
    fk_name text;
    delete_action text;
BEGIN
    PERFORM set_config('lock_timeout', '5s', true);

    LOCK TABLE analytics_events, analytics_rollups
        IN ACCESS EXCLUSIVE MODE;

    SELECT array_agg(attname::text ORDER BY attname::text)
    INTO event_columns
    FROM pg_attribute
    WHERE attrelid = 'analytics_events'::regclass
      AND attnum > 0 AND NOT attisdropped;

    SELECT array_agg(attname::text ORDER BY attname::text)
    INTO rollup_columns
    FROM pg_attribute
    WHERE attrelid = 'analytics_rollups'::regclass
      AND attnum > 0 AND NOT attisdropped;


    -- Existing canonical installations.
    IF event_columns =
        ARRAY['created_at','event_type','id',
              'properties','user_id']::text[]
    AND rollup_columns =
        ARRAY['created_at','id','metric_name',
              'metric_value','period',
              'period_end','period_start']::text[]
    THEN
        SELECT format_type(atttypid, atttypmod)
        INTO STRICT event_type_definition
        FROM pg_attribute
        WHERE attrelid = 'analytics_events'::regclass
          AND attname = 'event_type'
          AND NOT attisdropped;

        IF event_type_definition NOT IN (
            'character varying(50)',
            'character varying(100)'
        ) THEN
            RAISE EXCEPTION 'Unexpected event type definition';
        END IF;

        SELECT conname, confdeltype::text
        INTO STRICT fk_name, delete_action
        FROM pg_constraint
        WHERE conrelid = 'analytics_events'::regclass
          AND confrelid = 'users'::regclass
          AND contype = 'f'
          AND conkey = ARRAY[
              (SELECT attnum FROM pg_attribute
               WHERE attrelid = 'analytics_events'::regclass
                 AND attname = 'user_id')
          ]
          AND confkey = ARRAY[
              (SELECT attnum FROM pg_attribute
               WHERE attrelid = 'users'::regclass
                 AND attname = 'id')
          ]
          AND confupdtype = 'a'
          AND confmatchtype = 's'
          AND NOT condeferrable
          AND convalidated;

        IF delete_action NOT IN ('c', 'n') THEN
            RAISE EXCEPTION 'Unexpected user deletion policy';
        END IF;

        IF event_type_definition = 'character varying(50)' THEN
            ALTER TABLE analytics_events
                ALTER COLUMN event_type TYPE VARCHAR(100);
        END IF;

        IF delete_action = 'c' THEN
            EXECUTE format(
                'ALTER TABLE analytics_events DROP CONSTRAINT %I',
                fk_name
            );

            EXECUTE format(
                'ALTER TABLE analytics_events ADD CONSTRAINT %I
                 FOREIGN KEY (user_id)
                 REFERENCES users(id) ON DELETE SET NULL',
                fk_name
            );
        END IF;

        RETURN;
    END IF;

    IF event_columns IS DISTINCT FROM
        ARRAY['date','event','hour','id','meta',
              'path','timestamp','user_id']::text[]
    THEN
        RAISE EXCEPTION 'Unexpected event schema';
    END IF;

    IF rollup_columns IS DISTINCT FROM
        ARRAY['bucket','count','created_at','date',
              'id','unique_users']::text[]
    THEN
        RAISE EXCEPTION 'Unexpected rollup schema';
    END IF;

    IF EXISTS (SELECT 1 FROM analytics_rollups) THEN
        RAISE EXCEPTION 'Historical rollups require separate conversion';
    END IF;

    IF EXISTS (
        SELECT 1 FROM analytics_events
        WHERE jsonb_typeof(meta) IS DISTINCT FROM 'object'
           OR (
               meta ? 'path'
               AND (meta->>'path') IS DISTINCT FROM path
           )
           OR date IS DISTINCT FROM
               (timestamp AT TIME ZONE 'UTC')::date::text
           OR hour IS DISTINCT FROM
               extract(hour FROM timestamp AT TIME ZONE 'UTC')::int
    ) THEN
        RAISE EXCEPTION 'Historical event conversion requires review';
    END IF;

    UPDATE analytics_events
    SET meta = jsonb_set(meta, '{path}', to_jsonb(path), true)
    WHERE path IS NOT NULL AND NOT (meta ? 'path');

    ALTER TABLE analytics_events RENAME COLUMN event TO event_type;
    ALTER TABLE analytics_events RENAME COLUMN meta TO properties;
    ALTER TABLE analytics_events RENAME COLUMN timestamp TO created_at;

    ALTER TABLE analytics_events
        DROP COLUMN path,
        DROP COLUMN date,
        DROP COLUMN hour;

    ALTER TABLE analytics_rollups
        DROP COLUMN bucket,
        DROP COLUMN date,
        DROP COLUMN count,
        DROP COLUMN unique_users,
        ADD COLUMN metric_name VARCHAR(100) NOT NULL,
        ADD COLUMN metric_value INTEGER NOT NULL,
        ADD COLUMN period VARCHAR(50) NOT NULL,
        ADD COLUMN period_start TIMESTAMPTZ NOT NULL,
        ADD COLUMN period_end TIMESTAMPTZ NOT NULL;

    CREATE INDEX ix_analytics_rollups_metric_name
        ON analytics_rollups(metric_name);
END
$migration$;
