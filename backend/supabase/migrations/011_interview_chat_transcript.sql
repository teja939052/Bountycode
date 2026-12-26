-- BountyCode — durable conversational interview state
-- Reuses the canonical interview_sessions table; no parallel collection/table.

ALTER TABLE interview_sessions
    ADD COLUMN IF NOT EXISTS role VARCHAR(100);

ALTER TABLE interview_sessions
    ADD COLUMN IF NOT EXISTS attempt_metadata JSONB NOT NULL DEFAULT '{}'::jsonb;

CREATE INDEX IF NOT EXISTS ix_interview_sessions_role
    ON interview_sessions (role);
