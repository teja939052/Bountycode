-- Persist the role and transcript/session state used by interview-chat routes.
ALTER TABLE interview_sessions
    ADD COLUMN IF NOT EXISTS role VARCHAR(100);

ALTER TABLE interview_sessions
    ADD COLUMN IF NOT EXISTS attempt_metadata JSONB NOT NULL DEFAULT '{}'::jsonb;
