-- BountyCode — question analytics owner/time access paths
--
-- The student projection repeatedly scopes persisted analytics by the owning
-- user and a bounded event timestamp.  The base schema has those columns as
-- separate indexes, but not the composite access path used by the canonical
-- SQL.  Founder-wide projections keep using the existing timestamp-leading
-- indexes because they intentionally have no user predicate.
--
-- Additive and idempotent: no data, columns, constraints, or query semantics
-- are changed.

CREATE INDEX IF NOT EXISTS ix_learning_attempts_user_id_created_at
    ON public.learning_attempts (user_id, created_at);

CREATE INDEX IF NOT EXISTS ix_coding_submissions_user_id_submitted_at
    ON public.coding_submissions (user_id, submitted_at);

CREATE INDEX IF NOT EXISTS ix_analytics_events_user_id_created_at
    ON public.analytics_events (user_id, created_at);
