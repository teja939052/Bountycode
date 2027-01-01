-- Match the canonical audit and resume ORM without inventing legacy values.
-- Existing historical metadata and original timestamp columns are retained.
ALTER TABLE public.audit_logs
    ADD COLUMN IF NOT EXISTS resource varchar(100),
    ADD COLUMN IF NOT EXISTS resource_id varchar(255),
    ADD COLUMN IF NOT EXISTS details jsonb,
    ADD COLUMN IF NOT EXISTS created_at timestamptz;

-- Some installations may already have canonical columns from ORM bootstrap.
-- Only fill missing values from the original SQL fields, never overwrite.
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema='public'
               AND table_name='audit_logs' AND column_name='event_metadata') THEN
        EXECUTE 'UPDATE public.audit_logs SET details=event_metadata WHERE details IS NULL';
    END IF;
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema='public'
               AND table_name='audit_logs' AND column_name='timestamp') THEN
        EXECUTE 'UPDATE public.audit_logs SET created_at=timestamp WHERE created_at IS NULL';
    END IF;
END $$;
-- If history is missing both timestamps or metadata, fail rather than invent it.
ALTER TABLE public.audit_logs
    ALTER COLUMN details SET DEFAULT '{}'::jsonb,
    ALTER COLUMN details SET NOT NULL,
    ALTER COLUMN created_at SET DEFAULT now(),
    ALTER COLUMN created_at SET NOT NULL,
    ALTER COLUMN resource DROP NOT NULL;
CREATE INDEX IF NOT EXISTS ix_audit_logs_created_at ON public.audit_logs(created_at DESC);

ALTER TABLE public.resume_metadata
    ADD COLUMN IF NOT EXISTS original_text text,
    ADD COLUMN IF NOT EXISTS analysis jsonb NOT NULL DEFAULT '{}'::jsonb,
    ADD COLUMN IF NOT EXISTS optimized_text text,
    ADD COLUMN IF NOT EXISTS optimization_details jsonb NOT NULL DEFAULT '{}'::jsonb,
    ADD COLUMN IF NOT EXISTS source varchar(50);

-- Both tables are backend-owned; no direct student browsing of their rows.
ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.resume_metadata ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.audit_logs, public.resume_metadata FROM PUBLIC, anon, authenticated;
